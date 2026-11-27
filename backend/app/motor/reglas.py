"""Mesa de Guerra rules (docs/reglas-mesa-de-guerra.md). Pure functions over a JSON-ready state.

The server owns the state: clients send actions, `aplicar` validates them, rolls the dice and
returns the new state plus the events to persist. Nothing here touches FastAPI or the database.

Rules version 2 adds advancing, 2D6 charges, fighting back, weapon abilities, battle-shock, command
points and stratagems; version 3, ruins and big models blocking line of sight. Battles keep playing
(and replaying) by the version they started with.

The player's throw: an action may carry `lanzamiento`, entropy from the dice gesture. It is mixed
with the battle seed (kept from the players while the battle is on), so the roll depends on the
throw yet nobody can work it out in advance. Events keep it, so replays roll the same dice.
"""

import copy
import random

from app.motor import hexes
from app.motor.perfiles import ARMA_BASICA, tirar

VERSION_REGLAS = 3
RONDAS = 5
PUNTOS_POR_OBJETIVO = 5
MAX_PUNTOS_TURNO = 15
EN_JUEGO = "en_juego"
FINALIZADA = "finalizada"
# 12" and 8" in hexes of 3"
ALCANCE_CARGA = 4
ALCANCE_GRANADA = 3
# Stratagems: one command point each, each one at most once per turn
FUEGO_DEFENSIVO = "fuego_defensivo"
CUERPO_A_TIERRA = "cuerpo_a_tierra"
GRANADA = "granada"
REPETICION = "repeticion"
ESTRATAGEMAS = (FUEGO_DEFENSIVO, CUERPO_A_TIERRA)
# Models tall enough to see (and be seen) over ruins and other big models
ALTAS = {"towering", "aircraft", "titanic"}
# Models big enough to block the line of sight of others
TAPAN = {"vehicle", "monster"}

# Per-turn flags of a unit, cleared when a turn ends
_TURNO = {
    "ha_movido": False,
    "ha_atacado": False,
    "ha_disparado": False,
    "ha_cargado": False,
    "ha_combatido": False,
    "ha_respondido": False,
    "avance": 0,
    "retirada": False,
    "cargo": False,
}


class AccionInvalida(ValueError):
    """The action breaks a rule; the message is shown to the player."""


def crear_batalla(semilla: int, ejercito1: list[dict], ejercito2: list[dict]) -> dict:
    """New battle with both armies deployed in their zones (profiles from `perfiles`)."""
    if not ejercito1 or not ejercito2:
        raise ValueError("Cada bando necesita al menos una unidad")
    terreno = hexes.generar_terreno(semilla)
    unidades = []
    for bando, ejercito in ((1, ejercito1), (2, ejercito2)):
        casillas = _casillas_despliegue(bando, terreno)
        if len(ejercito) > len(casillas):
            raise ValueError(f"El bando {bando} tiene más unidades que casillas de despliegue")
        for i, (perfil, casilla) in enumerate(zip(ejercito, casillas), start=1):
            unidades.append(
                {
                    **copy.deepcopy(perfil),
                    "id": f"{bando}-{i}",
                    "bando": bando,
                    "posicion": casilla,
                    "miniaturas_vivas": perfil["miniaturas"],
                    "herida_actual": perfil["heridas"],
                    **_TURNO,
                    "acobardada": False,
                    "en_guardia": False,
                    "cuerpo_a_tierra": False,
                }
            )
    return {
        "version_reglas": VERSION_REGLAS,
        "semilla": semilla,
        "secuencia": 0,
        "estado": EN_JUEGO,
        "ronda": 1,
        "bando_activo": 1,
        "puntos": [0, 0],
        # Side 1 has just had its first command phase
        "puntos_mando": [1, 0],
        "estratagemas_turno": [],
        "ganador": None,
        "motivo_fin": None,
        "tablero": {
            "ancho": hexes.ANCHO,
            "alto": hexes.ALTO,
            "terreno": terreno,
            "objetivos": [list(o) for o in hexes.OBJETIVOS],
        },
        "unidades": unidades,
    }


def acciones_disponibles(estado: dict, unidad_id: str) -> dict:
    """What a unit of the active side can still do this turn (empty lists when nothing)."""
    unidad = _unidad(estado, unidad_id)
    vacias = {
        "mover": [],
        "disparar": [],
        "combatir": [],
        "cargar": [],
        "granada": [],
        "sin_disparo": {},
        "avanzar": False,
        "estratagemas": [],
        "repetir": False,
    }
    if estado["estado"] != EN_JUEGO or unidad["bando"] != estado["bando_activo"]:
        return vacias
    enemigas = _vivas(estado, 3 - unidad["bando"])
    adyacentes = [e["id"] for e in enemigas if hexes.distancia(unidad["posicion"], e["posicion"]) == 1]
    if not _v2(estado):
        if unidad["ha_atacado"]:
            return vacias
        return {
            **vacias,
            "mover": [] if unidad["ha_movido"] else _destinos(estado, unidad),
            "disparar": [] if adyacentes else [e["id"] for e in enemigas if _armas_disparo(estado, unidad, e)],
            "combatir": adyacentes,
        }
    trabada = bool(adyacentes)
    mando = estado["puntos_mando"][unidad["bando"] - 1]
    usadas = estado["estratagemas_turno"]
    acobardada = unidad.get("acobardada", False)
    puede_usar = lambda nombre: mando >= 1 and nombre not in usadas and not acobardada  # noqa: E731
    no_dispara = unidad["ha_disparado"] or unidad["retirada"] or not any(a["tipo"] == "distancia" for a in unidad["armas"])
    return {
        "mover": _destinos(estado, unidad) if _puede_mover(unidad) else [],
        "avanzar": _puede_mover(unidad) and not trabada and not unidad["avance"],
        "disparar": [] if no_dispara else [e["id"] for e in enemigas if _armas_disparo(estado, unidad, e)],
        # Why each other enemy cannot be shot, for the board to tell the player
        "sin_disparo": (
            {}
            if no_dispara
            else {e["id"]: m for e in enemigas if (m := _disparo(estado, unidad, e)[1])}
        ),
        "cargar": (
            []
            if trabada or not _puede_cargar(unidad)
            else [e["id"] for e in enemigas if hexes.distancia(unidad["posicion"], e["posicion"]) <= ALCANCE_CARGA]
        ),
        "combatir": [] if unidad["ha_combatido"] else adyacentes,
        "granada": (
            [
                e["id"]
                for e in enemigas
                if hexes.distancia(unidad["posicion"], e["posicion"]) <= ALCANCE_GRANADA
                and _ve(estado, unidad, e)
            ]
            if puede_usar(GRANADA)
            and "grenades" in unidad.get("palabras_clave", [])
            and not (unidad["ha_disparado"] or unidad["retirada"] or trabada)
            else []
        ),
        "estratagemas": [
            nombre
            for nombre, permitida in (
                (
                    FUEGO_DEFENSIVO,
                    not trabada
                    and not unidad["en_guardia"]
                    and any(a["tipo"] == "distancia" for a in unidad["armas"]),
                ),
                (CUERPO_A_TIERRA, not unidad["cuerpo_a_tierra"] and "infantry" in unidad.get("palabras_clave", [])),
            )
            if permitida and puede_usar(nombre)
        ],
        "repetir": mando >= 1 and REPETICION not in usadas,
    }


def aplicar(estado: dict, bando: int, accion: dict) -> tuple[dict, list[dict]]:
    """Validate and resolve one action of `bando`; returns (new state, events)."""
    if estado["estado"] != EN_JUEGO:
        raise AccionInvalida("La batalla ha terminado")
    if bando not in (1, 2):
        raise AccionInvalida("Bando desconocido")
    tipo = accion.get("tipo")
    nuevo = copy.deepcopy(estado)
    eventos: list[dict] = []
    if tipo == "rendirse":
        _finalizar(nuevo, eventos, 3 - bando, "abandono")
        return nuevo, eventos
    if bando != nuevo["bando_activo"]:
        raise AccionInvalida("No es tu turno")
    acciones = {
        "mover": _mover,
        "disparar": _disparar,
        "combatir": _combatir,
        "terminar_turno": lambda e, ev, b, a: _terminar_turno(e, ev),
    }
    if _v2(nuevo):
        acciones.update(avanzar=_avanzar, cargar=_cargar, granada=_granada, estratagema=_estratagema)
    if tipo not in acciones:
        raise AccionInvalida("Acción desconocida")
    lanzamiento = accion.get("lanzamiento")
    if lanzamiento:
        nuevo["_lanzamiento"] = str(lanzamiento)
    try:
        acciones[tipo](nuevo, eventos, bando, accion)
    finally:
        nuevo.pop("_lanzamiento", None)
    if lanzamiento:
        for e in eventos:
            e["lanzamiento"] = str(lanzamiento)
    return nuevo, eventos


def finalizar_por_desconexion(estado: dict, bando_desconectado: int) -> tuple[dict, list[dict]]:
    """The server decided a player is gone for good (timeout): the rival wins."""
    if estado["estado"] != EN_JUEGO:
        raise AccionInvalida("La batalla ha terminado")
    nuevo = copy.deepcopy(estado)
    eventos: list[dict] = []
    _finalizar(nuevo, eventos, 3 - bando_desconectado, "desconexion")
    return nuevo, eventos


def repetir(estado: dict, eventos: list[dict]) -> list[dict]:
    """Replay a battle from its event log: one frame for the deployment and one per event.

    The dice are seeded by the battle seed and sequence, so re-applying the actions behind each
    event gives back exactly the same rolls and the same final state. Events an action produces
    on top of its own (a reaction, the command phase) are skipped by their sequence.
    """
    actual = _estado_inicial(estado)
    fotogramas = [_fotograma(actual)]
    for evento in eventos:
        if evento["secuencia"] <= actual["secuencia"]:
            continue
        accion = _accion_de(evento)
        if accion is None:
            # Battle ended by rounds or annihilation: the previous event already produced it
            continue
        bando, datos = accion
        if datos["tipo"] == "desconexion":
            actual, nuevos = finalizar_por_desconexion(actual, bando)
        else:
            actual, nuevos = aplicar(actual, bando, datos)
        # One action can emit several events (an attack that ends the battle): one frame each
        fotogramas += [_fotograma(actual, e["secuencia"]) for e in nuevos]
    return fotogramas


def objetivos_controlados(estado: dict, bando: int) -> list[list[int]]:
    """Objectives where the side has more control (OC x models) within 1 hex than the enemy.
    Battle-shocked units control nothing."""
    controlados = []
    for objetivo in estado["tablero"]["objetivos"]:
        control = [0, 0]
        for u in _vivas(estado):
            if hexes.distancia(u["posicion"], objetivo) <= 1 and not u.get("acobardada"):
                control[u["bando"] - 1] += u["control"] * u["miniaturas_vivas"]
        if control[bando - 1] > control[2 - bando]:
            controlados.append(objetivo)
    return controlados


def desempate(estado: dict) -> int:
    """Winning side of a drawn battle when a winner is required (knockout): first the side that kept
    the larger share of its wounds, then the one controlling more objectives, then a seeded draw."""
    def aguante(bando: int) -> float:
        propias = [u for u in estado["unidades"] if u["bando"] == bando]
        restantes = sum(max(0, u["miniaturas_vivas"] - 1) * u["heridas"] + u["herida_actual"] for u in propias)
        return restantes / sum(u["miniaturas"] * u["heridas"] for u in propias)

    for criterio in (aguante, lambda b: len(objetivos_controlados(estado, b))):
        uno, dos = criterio(1), criterio(2)
        if uno != dos:
            return 1 if uno > dos else 2
    return random.Random(f"desempate:{estado['semilla']}").choice((1, 2))


def linea_de_vision(estado: dict, desde, hasta, alto: bool = False) -> bool:
    """Nothing blocks the line between both hexes (see `_obstaculo`)."""
    return _obstaculo(estado, desde, hasta, alto) is None


def _obstaculo(estado: dict, desde, hasta, alto: bool = False) -> str | None:
    """What blocks the line between the centres of two hexes, or None.

    Walls always block. Rules 3: ruins and big models (vehicles, monsters) in between block too,
    unless the shooter or the target is tall enough to see over them (`alto`). The hexes at both
    ends never block: a unit in ruins sees out and can be seen, with cover.
    """
    terreno = estado["tablero"]["terreno"]
    v3 = estado.get("version_reglas", 1) >= 3
    grandes = {} if not v3 or alto else {hexes.clave(u["posicion"]): u for u in _vivas(estado) if TAPAN & set(u.get("palabras_clave", []))}
    for h in hexes.linea(desde, hasta)[1:-1]:
        k = hexes.clave(h)
        if terreno.get(k) == hexes.MURO:
            return "un muro"
        if v3 and not alto and terreno.get(k) == hexes.RUINAS:
            return "unas ruinas"
        if k in grandes:
            return grandes[k]["nombre"]
    return None


def _alta(unidad: dict) -> bool:
    return bool(ALTAS & set(unidad.get("palabras_clave", [])))


def _ve(estado: dict, unidad: dict, objetivo: dict) -> bool:
    """Line of sight between two units, tall ones seeing over ruins and big models."""
    return linea_de_vision(estado, unidad["posicion"], objetivo["posicion"], _alta(unidad) or _alta(objetivo))


def tirada_herir(fuerza: int, resistencia: int) -> int:
    """Minimum D6 roll to wound."""
    if fuerza >= 2 * resistencia:
        return 2
    if fuerza > resistencia:
        return 3
    if fuerza == resistencia:
        return 4
    if 2 * fuerza <= resistencia:
        return 6
    return 5


def tirada_salvacion(objetivo: dict, fp: int, cobertura: bool) -> int:
    """Minimum D6 roll to save; 7 = no save. Cover improves armour, never the invulnerable."""
    armadura = objetivo["salvacion"] + fp - (1 if cobertura else 0)
    # Cover never brings a 3+ or better armour save up against AP 0
    if cobertura and fp == 0 and objetivo["salvacion"] <= 3:
        armadura = objetivo["salvacion"]
    invulnerable = objetivo["invulnerable"] or 7
    # Going to ground gives a 6+ invulnerable save to those who have none
    if objetivo.get("cuerpo_a_tierra"):
        invulnerable = min(invulnerable, 6)
    mejor = min(armadura, invulnerable)
    return min(7, max(2, mejor))


# --- actions ---------------------------------------------------------------------------------


def _mover(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    unidad = _propia(estado, bando, accion.get("unidad"))
    if (unidad["ha_movido"] or unidad["ha_atacado"]) if not _v2(estado) else not _puede_mover(unidad):
        raise AccionInvalida("Esta unidad ya no puede moverse en este turno")
    destino = accion.get("destino")
    if not isinstance(destino, list) or destino not in _destinos(estado, unidad):
        raise AccionInvalida("La unidad no puede llegar a esa casilla")
    trabada = any(hexes.distancia(unidad["posicion"], e["posicion"]) == 1 for e in _vivas(estado, 3 - bando))
    desde = unidad["posicion"]
    unidad["posicion"] = destino
    unidad["ha_movido"] = True
    if _v2(estado):
        # Falling back from melee: no shooting and no charging this turn
        unidad["retirada"] = trabada
    else:
        # Falling back from melee spends the attack of the turn
        unidad["ha_atacado"] = trabada
    _evento(estado, eventos, "movimiento", bando, unidad=unidad["id"], desde=desde, hasta=destino, retirada=trabada)


def _avanzar(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    """Roll D6 for extra inches before moving: 1-3 is one more hex, 4-6 two. Only Assault weapons
    shoot after advancing, and the unit cannot charge."""
    unidad = _propia(estado, bando, accion.get("unidad"))
    if not acciones_disponibles(estado, unidad["id"])["avanzar"]:
        raise AccionInvalida("Esta unidad no puede avanzar ahora")
    rng = _dados(estado)
    dados = [rng.randint(1, 6)]
    repetida = bool(accion.get("repetir")) and dados[0] <= 3 and _gastar(estado, bando, REPETICION, False)
    if repetida:
        dados.append(rng.randint(1, 6))
    unidad["avance"] = (dados[-1] + 2) // 3
    _evento(estado, eventos, "avance", bando, unidad=unidad["id"], dados=dados, hexes=unidad["avance"], repetida=repetida)


def _disparar(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    unidad = _propia(estado, bando, accion.get("unidad"))
    objetivo = _unidad(estado, accion.get("objetivo"))
    if objetivo["id"] not in acciones_disponibles(estado, unidad["id"])["disparar"]:
        raise AccionInvalida("No hay objetivo válido para disparar")
    armas = _armas_disparo(estado, unidad, objetivo)
    _ataque(estado, eventos, bando, unidad, objetivo, armas, cuerpo_a_cuerpo=False)
    unidad["ha_atacado"] = True
    unidad["ha_disparado"] = True
    _comprobar_aniquilacion(estado, eventos, bando)


def _combatir(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    """Fight an adjacent enemy; under rules 2 it strikes back at once with its own melee weapons
    (once per turn), as both sides fight in the fight phase."""
    unidad = _propia(estado, bando, accion.get("unidad"))
    objetivo = _unidad(estado, accion.get("objetivo"))
    if objetivo["id"] not in acciones_disponibles(estado, unidad["id"])["combatir"]:
        raise AccionInvalida("El objetivo no está en combate cuerpo a cuerpo")
    _ataque(estado, eventos, bando, unidad, objetivo, _armas_cuerpo(unidad), cuerpo_a_cuerpo=True)
    unidad["ha_atacado"] = True
    unidad["ha_combatido"] = True
    if _v2(estado) and objetivo["miniaturas_vivas"] and unidad["miniaturas_vivas"] and not objetivo["ha_respondido"]:
        objetivo["ha_respondido"] = True
        _ataque(
            estado, eventos, objetivo["bando"], objetivo, unidad, _armas_cuerpo(objetivo), cuerpo_a_cuerpo=True, respuesta=True
        )
    _comprobar_aniquilacion(estado, eventos, bando)


def _cargar(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    """Declare a charge on an enemy within 12": it may answer with defensive fire, then roll 2D6.
    Every 3" of the roll is one hex; on a success the unit ends next to its target."""
    unidad = _propia(estado, bando, accion.get("unidad"))
    objetivo = _unidad(estado, accion.get("objetivo"))
    if objetivo["id"] not in acciones_disponibles(estado, unidad["id"])["cargar"]:
        raise AccionInvalida("Esa unidad no puede cargar contra ese objetivo")
    unidad["ha_cargado"] = True
    unidad["ha_movido"] = True
    rng = _dados(estado)
    if objetivo["en_guardia"]:
        objetivo["en_guardia"] = False
        distancia = hexes.distancia(objetivo["posicion"], unidad["posicion"])
        armas = [
            a
            for a in objetivo["armas"]
            if a["tipo"] == "distancia"
            and a["alcance"] >= distancia
            and (_ve(estado, objetivo, unidad) or a.get("claves", {}).get("fuego_indirecto"))
        ]
        if armas:
            _ataque(
                estado,
                eventos,
                objetivo["bando"],
                objetivo,
                unidad,
                armas,
                cuerpo_a_cuerpo=False,
                rng=rng,
                fuego_defensivo=True,
                por={"bando": bando, "accion": {k: accion.get(k) for k in ("tipo", "unidad", "objetivo", "repetir")}},
            )
    desde = unidad["posicion"]
    camino = _camino_carga(estado, unidad, objetivo) if unidad["miniaturas_vivas"] else None
    necesaria = max(2, 3 * camino[0] - 2) if camino else 13
    dados = [rng.randint(1, 6), rng.randint(1, 6)]
    repetida = False
    if (
        unidad["miniaturas_vivas"]
        and sum(dados) < necesaria
        and bool(accion.get("repetir"))
        and _gastar(estado, bando, REPETICION, False)
    ):
        repetida = True
        dados = [rng.randint(1, 6), rng.randint(1, 6)]
    exito = bool(camino) and sum(dados) >= necesaria
    if exito:
        unidad["posicion"] = camino[1]
        unidad["cargo"] = True
    _evento(
        estado,
        eventos,
        "carga",
        bando,
        unidad=unidad["id"],
        objetivo=objetivo["id"],
        dados=dados,
        necesaria=necesaria,
        exito=exito,
        repetida=repetida,
        desde=desde,
        hasta=unidad["posicion"],
    )
    _comprobar_aniquilacion(estado, eventos, bando)


def _granada(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    """Grenade stratagem: a unit with Grenades rolls six D6 at an enemy within 8"; every 4+ is a
    mortal wound. It counts as the unit's shooting."""
    unidad = _propia(estado, bando, accion.get("unidad"))
    objetivo = _unidad(estado, accion.get("objetivo"))
    if objetivo["id"] not in acciones_disponibles(estado, unidad["id"])["granada"]:
        raise AccionInvalida("Esa unidad no puede lanzar granadas a ese objetivo")
    _gastar(estado, bando, GRANADA)
    rng = _dados(estado)
    dados = [rng.randint(1, 6) for _ in range(6)]
    antes = objetivo["miniaturas_vivas"]
    mortales = _herir_mortales(objetivo, sum(1 for d in dados if d >= 4))
    unidad["ha_atacado"] = True
    unidad["ha_disparado"] = True
    _evento(
        estado,
        eventos,
        "granada",
        bando,
        unidad=unidad["id"],
        objetivo=objetivo["id"],
        dados=dados,
        mortales=mortales,
        bajas=antes - objetivo["miniaturas_vivas"],
        destruida=objetivo["miniaturas_vivas"] == 0,
        puntos_mando=estado["puntos_mando"][bando - 1],
    )
    _comprobar_aniquilacion(estado, eventos, bando)


def _estratagema(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    """Stratagems played on one's own unit for the enemy turn: defensive fire (shoots at whoever
    charges it, hitting on 6s) or going to ground (cover and a 6+ invulnerable save)."""
    unidad = _propia(estado, bando, accion.get("unidad"))
    nombre = accion.get("nombre")
    if nombre not in acciones_disponibles(estado, unidad["id"])["estratagemas"]:
        raise AccionInvalida("No se puede usar esa estratagema con esta unidad")
    _gastar(estado, bando, nombre)
    unidad["en_guardia" if nombre == FUEGO_DEFENSIVO else "cuerpo_a_tierra"] = True
    _evento(
        estado, eventos, "estratagema", bando, nombre=nombre, unidad=unidad["id"], puntos_mando=estado["puntos_mando"][bando - 1]
    )


def _terminar_turno(estado: dict, eventos: list[dict]) -> None:
    bando = estado["bando_activo"]
    controlados = objetivos_controlados(estado, bando)
    # No objective scores in the first battle round
    obtenidos = 0 if estado["ronda"] == 1 else min(MAX_PUNTOS_TURNO, PUNTOS_POR_OBJETIVO * len(controlados))
    estado["puntos"][bando - 1] += obtenidos
    _evento(estado, eventos, "fin_turno", bando, ronda=estado["ronda"], objetivos=controlados, puntos_obtenidos=obtenidos)
    for u in estado["unidades"]:
        if _v2(estado):
            u.update(_TURNO)
        else:
            u["ha_movido"] = u["ha_atacado"] = False
    if bando == 2:
        if estado["ronda"] == RONDAS:
            p1, p2 = estado["puntos"]
            _finalizar(estado, eventos, None if p1 == p2 else (1 if p1 > p2 else 2), "rondas")
            return
        estado["ronda"] += 1
    estado["bando_activo"] = 3 - bando
    if _v2(estado):
        _fase_de_mando(estado, eventos, 3 - bando)


def _fase_de_mando(estado: dict, eventos: list[dict], bando: int) -> None:
    """Start of a side's turn: one command point, its stratagems from last turn wear off and every
    unit below half strength tests its Leadership on 2D6 or is battle-shocked until its next turn."""
    estado["puntos_mando"][bando - 1] += 1
    estado["estratagemas_turno"] = []
    rng = _dados(estado)
    pruebas = []
    for u in _vivas(estado, bando):
        u["en_guardia"] = u["cuerpo_a_tierra"] = False
        u["acobardada"] = False
        if _bajo_minimos(u):
            dados = [rng.randint(1, 6), rng.randint(1, 6)]
            superada = sum(dados) >= u.get("liderazgo", 7)
            u["acobardada"] = not superada
            pruebas.append({"unidad": u["id"], "dados": dados, "necesaria": u.get("liderazgo", 7), "superada": superada})
    _evento(
        estado, eventos, "mando", bando, ronda=estado["ronda"], puntos_mando=estado["puntos_mando"][bando - 1], pruebas=pruebas
    )


def _finalizar(estado: dict, eventos: list[dict], ganador: int | None, motivo: str) -> None:
    estado["estado"] = FINALIZADA
    estado["ganador"] = ganador
    estado["motivo_fin"] = motivo
    _evento(estado, eventos, "fin_batalla", None, ganador=ganador, motivo=motivo, puntos=list(estado["puntos"]))


def _comprobar_aniquilacion(estado: dict, eventos: list[dict], bando: int) -> None:
    """A side left without units loses (the active side's own units can fall to hazards and replies)."""
    if estado["estado"] != EN_JUEGO:
        return
    for perdedor in (3 - bando, bando):
        if not _vivas(estado, perdedor):
            _finalizar(estado, eventos, 3 - perdedor, "aniquilacion")
            return


# --- attacks -----------------------------------------------------------------------------------


def _ataque(
    estado: dict,
    eventos: list[dict],
    bando: int,
    unidad: dict,
    objetivo: dict,
    armas: list[dict],
    *,
    cuerpo_a_cuerpo: bool,
    rng: random.Random | None = None,
    **extra,
) -> None:
    """Resolve every weapon of an attack and record it as one event."""
    rng = rng or _dados(estado)
    cobertura = (
        not cuerpo_a_cuerpo
        and estado["tablero"]["terreno"].get(hexes.clave(objetivo["posicion"])) == hexes.RUINAS
        or (_v2(estado) and not cuerpo_a_cuerpo and objetivo.get("cuerpo_a_tierra", False))
    )
    miniaturas_antes = objetivo["miniaturas_vivas"]
    resumen = []
    for arma in armas:
        if _v2(estado):
            resumen.append(
                _resolver_v2(rng, estado, unidad, objetivo, arma, cobertura, solo_seis=extra.get("fuego_defensivo", False))
            )
        else:
            resumen.append(_resolver_arma(rng, unidad, objetivo, arma, cobertura))
        if objetivo["miniaturas_vivas"] == 0 or unidad["miniaturas_vivas"] == 0:
            break
    _evento(
        estado,
        eventos,
        "ataque",
        bando,
        unidad=unidad["id"],
        objetivo=objetivo["id"],
        cuerpo_a_cuerpo=cuerpo_a_cuerpo,
        cobertura=cobertura,
        armas=resumen,
        bajas=miniaturas_antes - objetivo["miniaturas_vivas"],
        destruida=objetivo["miniaturas_vivas"] == 0,
        **extra,
    )


def _resolver_arma(rng: random.Random, atacante: dict, objetivo: dict, arma: dict, cobertura: bool) -> dict:
    """Rules 1: plain hit, wound, save and damage counts."""
    ataques = sum(tirar(arma["ataques"], rng) for _ in range(atacante["miniaturas_vivas"]))
    impactos = ataques if arma["habilidad"] is None else sum(1 for _ in range(ataques) if _exito(rng, arma["habilidad"]))
    necesaria_herir = tirada_herir(arma["fuerza"], objetivo["resistencia"])
    heridas = sum(1 for _ in range(impactos) if _exito(rng, necesaria_herir))
    necesaria_salvar = tirada_salvacion(objetivo, arma["fp"], cobertura)
    dano_total = 0
    fallidas = 0
    for _ in range(heridas):
        if objetivo["miniaturas_vivas"] == 0:
            break
        if _exito(rng, necesaria_salvar):
            continue
        fallidas += 1
        dano_total += _herir(objetivo, tirar(arma["dano"], rng))
    return {
        "arma": arma["nombre"],
        "ataques": ataques,
        "impactos": impactos,
        "heridas": heridas,
        "salvaciones_falladas": fallidas,
        "dano": dano_total,
    }


def _resolver_v2(
    rng: random.Random, estado: dict, atacante: dict, objetivo: dict, arma: dict, cobertura: bool, solo_seis: bool = False
) -> dict:
    """Rules 2: every die is kept for the dice tray, and the weapon's abilities apply."""
    claves = arma.get("claves") or {}
    distancia = hexes.distancia(atacante["posicion"], objetivo["posicion"])
    media = arma["tipo"] == "distancia" and distancia * 2 <= arma["alcance"]
    n = atacante["miniaturas_vivas"]
    efectos = []

    ataques = sum(tirar(arma["ataques"], rng) for _ in range(n))
    if media and "fuego_rapido" in claves:
        extra = sum(tirar(claves["fuego_rapido"], rng) for _ in range(n))
        ataques += extra
        efectos.append(f"Fuego rápido: +{extra} ataques")
    if claves.get("area") and objetivo["miniaturas_vivas"] >= 5:
        extra = n * (objetivo["miniaturas_vivas"] // 5)
        ataques += extra
        efectos.append(f"Área: +{extra} ataques")

    # Hit: a 6 is a critical hit, a 1 always misses; modifiers never go beyond ±1
    automatico = (arma["habilidad"] is None or claves.get("torrente")) and not solo_seis
    sin_vision = arma["tipo"] == "distancia" and not _ve(estado, atacante, objetivo)
    modificador = 0
    if arma["tipo"] == "distancia" and not solo_seis:
        if claves.get("pesada") and not atacante["ha_movido"]:
            modificador += 1
        if sin_vision:
            modificador -= 1
        # Big guns never tire: vehicles and monsters shoot in melee at -1
        if distancia == 1 and not claves.get("pistola"):
            modificador -= 1
    modificador = max(-1, min(1, modificador))
    necesaria_impactar = 6 if solo_seis else (arma["habilidad"] or 2)
    dados_impactar = []
    impactos = letales = sostenidos = 0
    if automatico:
        impactos = ataques
    else:
        for _ in range(ataques):
            d = rng.randint(1, 6)
            dados_impactar.append(d)
            if d == 6 or (not solo_seis and d != 1 and d + modificador >= necesaria_impactar):
                if d == 6 and claves.get("impactos_letales"):
                    letales += 1
                else:
                    impactos += 1
                if d == 6 and "impactos_sostenidos" in claves:
                    extra = tirar(claves["impactos_sostenidos"], rng)
                    impactos += extra
                    sostenidos += extra
    if letales:
        efectos.append(f"Impactos letales: {letales} hieren solos")
    if sostenidos:
        efectos.append(f"Impactos sostenidos: +{sostenidos}")

    # Wound: Anti-X lowers the critical wound roll against units with that keyword
    necesaria_herir = tirada_herir(arma["fuerza"], objetivo["resistencia"])
    mod_herir = 1 if claves.get("lanza") and atacante.get("cargo") else 0
    if mod_herir:
        efectos.append("Lanza: +1 para herir tras cargar")
    critico_herir = min(
        [x for clave, x in claves.get("anti", []) if clave in objetivo.get("palabras_clave", [])] or [6]
    )
    if critico_herir < 6:
        efectos.append(f"Anti: hiere en crítico con {critico_herir}+")
    dados_herir = []
    heridas = letales
    devastadoras = repetidas = 0
    for _ in range(impactos):
        d = rng.randint(1, 6)
        hiere = lambda x: x >= critico_herir or (x != 1 and x + mod_herir >= necesaria_herir)  # noqa: E731
        if not hiere(d) and claves.get("acoplada"):
            repetidas += 1
            d = rng.randint(1, 6)
        dados_herir.append(d)
        if hiere(d):
            if d >= critico_herir and claves.get("heridas_devastadoras"):
                devastadoras += 1
            else:
                heridas += 1
    if repetidas:
        efectos.append(f"Acoplada: {repetidas} tiradas para herir repetidas")

    # Save, then damage: Melta adds damage at half range; the excess on a model is lost
    if cobertura and claves.get("ignora_cobertura"):
        cobertura = False
    if sin_vision:
        cobertura = True
    necesaria_salvar = tirada_salvacion(objetivo, arma["fp"], cobertura)
    fusion = media and "fusion" in claves
    dano_extra = lambda: tirar(claves["fusion"], rng) if fusion else 0  # noqa: E731
    dados_salvar = []
    fallidas = dano = 0
    for _ in range(heridas):
        if objetivo["miniaturas_vivas"] == 0:
            break
        d = rng.randint(1, 6)
        dados_salvar.append(d)
        if necesaria_salvar < 7 and d != 1 and d >= necesaria_salvar:
            continue
        fallidas += 1
        dano += _herir(objetivo, tirar(arma["dano"], rng) + dano_extra())
    if fusion and fallidas:
        efectos.append("Fusión: más daño a media distancia")
    # Devastating wounds: no save, the damage goes through as mortal wounds
    mortales = 0
    for _ in range(devastadoras):
        mortales += _herir_mortales(objetivo, tirar(arma["dano"], rng) + dano_extra())
    if devastadoras:
        efectos.append(f"Heridas devastadoras: {mortales} heridas mortales")

    resultado = {
        "arma": arma["nombre"],
        "ataques": ataques,
        "impactos": impactos + letales,
        "heridas": heridas + devastadoras,
        "salvaciones_falladas": fallidas,
        "dano": dano + mortales,
        "dados": {
            "impactar": dados_impactar,
            "necesaria_impactar": None if automatico else necesaria_impactar,
            "modificador_impactar": modificador,
            "herir": dados_herir,
            "necesaria_herir": necesaria_herir,
            "modificador_herir": mod_herir,
            "critico_herir": critico_herir,
            "salvar": dados_salvar,
            "necesaria_salvar": necesaria_salvar,
        },
        "efectos": efectos,
    }
    # Hazardous: a 1 costs the shooter three mortal wounds (one model of a squad of small ones)
    if claves.get("peligrosa"):
        d = rng.randint(1, 6)
        resultado["peligrosa"] = d
        if d == 1:
            resultado["autoinfligidas"] = _herir_mortales(atacante, 3 if atacante["heridas"] >= 3 else atacante["herida_actual"])
            efectos.append(f"Peligrosa: sale un 1, {resultado['autoinfligidas']} heridas mortales propias")
    return resultado


def _herir(objetivo: dict, dano: int) -> int:
    """Damage of one attack on the current model; what exceeds its wounds is lost."""
    aplicado = min(dano, objetivo["herida_actual"])
    objetivo["herida_actual"] -= aplicado
    if objetivo["herida_actual"] == 0:
        objetivo["miniaturas_vivas"] -= 1
        objetivo["herida_actual"] = objetivo["heridas"] if objetivo["miniaturas_vivas"] else 0
    return aplicado


def _herir_mortales(objetivo: dict, cantidad: int) -> int:
    """Mortal wounds carry over from model to model."""
    total = 0
    while cantidad > 0 and objetivo["miniaturas_vivas"]:
        aplicado = _herir(objetivo, cantidad)
        cantidad -= aplicado
        total += aplicado
    return total


# --- helpers ---------------------------------------------------------------------------------


def _v2(estado: dict) -> bool:
    return estado.get("version_reglas", 1) >= 2


def _dados(estado: dict) -> random.Random:
    """The dice of the next roll: seeded by the battle, its sequence and the player's throw, so
    replays match."""
    lanzamiento = estado.get("_lanzamiento")
    semilla = f"{estado['semilla']}:{estado['secuencia'] + 1}"
    return random.Random(f"{semilla}:{lanzamiento}" if lanzamiento else semilla)


def _gastar(estado: dict, bando: int, nombre: str, obligatorio: bool = True) -> bool:
    """Spend a command point on a stratagem not used yet this turn."""
    if estado["puntos_mando"][bando - 1] < 1 or nombre in estado["estratagemas_turno"]:
        if obligatorio:
            raise AccionInvalida("No te quedan puntos de mando para esa estratagema en este turno")
        return False
    estado["puntos_mando"][bando - 1] -= 1
    estado["estratagemas_turno"].append(nombre)
    return True


def _puede_mover(unidad: dict) -> bool:
    return not (unidad["ha_movido"] or unidad["ha_disparado"] or unidad["ha_cargado"] or unidad["ha_combatido"])


def _puede_cargar(unidad: dict) -> bool:
    return not (unidad["ha_cargado"] or unidad["avance"] or unidad["retirada"] or unidad["ha_combatido"])


def _bajo_minimos(u: dict) -> bool:
    if u["miniaturas"] > 1:
        return u["miniaturas_vivas"] * 2 < u["miniaturas"]
    return u["herida_actual"] * 2 < u["heridas"]


def _armas_cuerpo(unidad: dict) -> list[dict]:
    return [a for a in unidad["armas"] if a["tipo"] == "cuerpo"] or [ARMA_BASICA]


def _accion_de(evento: dict) -> tuple[int, dict] | None:
    """The action that produced an event, to replay it: (side, action)."""
    accion = _accion_sin_lanzamiento(evento)
    if accion and evento.get("lanzamiento"):
        accion[1]["lanzamiento"] = evento["lanzamiento"]
    return accion


def _accion_sin_lanzamiento(evento: dict) -> tuple[int, dict] | None:
    tipo, bando = evento["tipo"], evento["bando"]
    if "por" in evento:
        # Defensive fire comes before the charge that triggered it
        return evento["por"]["bando"], dict(evento["por"]["accion"])
    if tipo == "movimiento":
        return bando, {"tipo": "mover", "unidad": evento["unidad"], "destino": evento["hasta"]}
    if tipo == "ataque":
        tipo_ataque = "combatir" if evento["cuerpo_a_cuerpo"] else "disparar"
        return bando, {"tipo": tipo_ataque, "unidad": evento["unidad"], "objetivo": evento["objetivo"]}
    if tipo == "avance":
        return bando, {"tipo": "avanzar", "unidad": evento["unidad"], "repetir": evento["repetida"]}
    if tipo == "carga":
        return bando, {"tipo": "cargar", "unidad": evento["unidad"], "objetivo": evento["objetivo"], "repetir": evento["repetida"]}
    if tipo == "granada":
        return bando, {"tipo": "granada", "unidad": evento["unidad"], "objetivo": evento["objetivo"]}
    if tipo == "estratagema":
        return bando, {"tipo": "estratagema", "nombre": evento["nombre"], "unidad": evento["unidad"]}
    if tipo == "fin_turno":
        return bando, {"tipo": "terminar_turno"}
    if tipo == "fin_batalla" and evento["motivo"] == "abandono":
        return 3 - evento["ganador"], {"tipo": "rendirse"}
    if tipo == "fin_batalla" and evento["motivo"] == "desconexion":
        return 3 - evento["ganador"], {"tipo": "desconexion"}
    return None


def _estado_inicial(estado: dict) -> dict:
    """The state right after deployment: same board and profiles, units back in their zones."""
    inicial = copy.deepcopy(estado)
    inicial.update(secuencia=0, estado=EN_JUEGO, ronda=1, bando_activo=1, puntos=[0, 0], ganador=None, motivo_fin=None)
    if _v2(inicial):
        inicial.update(puntos_mando=[1, 0], estratagemas_turno=[])
    for bando in (1, 2):
        casillas = _casillas_despliegue(bando, inicial["tablero"]["terreno"])
        for u in inicial["unidades"]:
            if u["bando"] == bando:
                i = int(u["id"].split("-")[1])
                u.update(posicion=casillas[i - 1], miniaturas_vivas=u["miniaturas"], herida_actual=u["heridas"])
                u.update(ha_movido=False, ha_atacado=False)
                if _v2(inicial):
                    u.update(_TURNO, acobardada=False, en_guardia=False, cuerpo_a_tierra=False)
    return inicial


def _fotograma(estado: dict, secuencia: int = 0) -> dict:
    return {
        "secuencia": secuencia,
        "ronda": estado["ronda"],
        "bando_activo": estado["bando_activo"],
        "puntos": list(estado["puntos"]),
        "unidades": [
            {k: u[k] for k in ("id", "posicion", "miniaturas_vivas", "herida_actual")} for u in estado["unidades"]
        ],
    }


def _evento(estado: dict, eventos: list[dict], tipo: str, bando: int | None, **datos) -> None:
    estado["secuencia"] += 1
    eventos.append({"secuencia": estado["secuencia"], "tipo": tipo, "bando": bando, **datos})


def _exito(rng: random.Random, necesaria: int) -> bool:
    """A 1 always fails and a 6 always succeeds (except when no roll can succeed)."""
    if necesaria >= 7:
        return False
    tirada = rng.randint(1, 6)
    return tirada != 1 and (tirada == 6 or tirada >= necesaria)


def _unidad(estado: dict, unidad_id) -> dict:
    for u in estado["unidades"]:
        if u["id"] == unidad_id and u["miniaturas_vivas"] > 0:
            return u
    raise AccionInvalida("Esa unidad no está en la batalla")


def _propia(estado: dict, bando: int, unidad_id) -> dict:
    unidad = _unidad(estado, unidad_id)
    if unidad["bando"] != bando:
        raise AccionInvalida("Esa unidad no es tuya")
    return unidad


def _vivas(estado: dict, bando: int | None = None) -> list[dict]:
    return [u for u in estado["unidades"] if u["miniaturas_vivas"] > 0 and bando in (None, u["bando"])]


def _armas_disparo(estado: dict, unidad: dict, objetivo: dict) -> list[dict]:
    """Ranged weapons that can shoot at `objetivo` now."""
    return _disparo(estado, unidad, objetivo)[0]


def _disparo(estado: dict, unidad: dict, objetivo: dict) -> tuple[list[dict], str | None]:
    """(weapons that can shoot at `objetivo` now, why none can).

    Each weapon checks its own range. Rules 2: after advancing only Assault weapons fire; in melee
    only Pistols do, at the unit in contact (vehicles and monsters fire everything at it); Indirect
    Fire needs no line of sight.
    """
    distancia = hexes.distancia(unidad["posicion"], objetivo["posicion"])
    obstaculo = _obstaculo(estado, unidad["posicion"], objetivo["posicion"], _alta(unidad) or _alta(objetivo))
    distancia_armas = [a for a in unidad["armas"] if a["tipo"] == "distancia"]
    if not distancia_armas:
        return [], "Sin armas a distancia"
    armas = [a for a in distancia_armas if a["alcance"] >= distancia]
    if not armas:
        alcance = max(a["alcance"] for a in distancia_armas)
        return [], f"Fuera de alcance: está a {distancia} casillas y sus armas llegan a {alcance}"
    if not _v2(estado):
        return (armas, None) if obstaculo is None else ([], f"Sin línea de visión: lo tapa {obstaculo}")
    trabada = any(hexes.distancia(unidad["posicion"], e["posicion"]) == 1 for e in _vivas(estado, 3 - unidad["bando"]))
    claves = lambda a: a.get("claves") or {}  # noqa: E731
    if trabada:
        if distancia != 1:
            return [], "Trabada en combate: solo puede disparar a la unidad pegada a ella"
        grande = TAPAN & set(unidad.get("palabras_clave", []))
        armas = armas if grande else [a for a in armas if claves(a).get("pistola")]
        if not armas:
            return [], "Trabada en combate: solo disparan las pistolas"
    elif distancia == 1:
        return [], "Demasiado cerca: carga o combate"
    if unidad["avance"]:
        armas = [a for a in armas if claves(a).get("asalto")]
        if not armas:
            return [], "Ha avanzado: solo disparan las armas de Asalto"
    if obstaculo is not None:
        armas = [a for a in armas if claves(a).get("fuego_indirecto")]
        if not armas:
            return [], f"Sin línea de visión: lo tapa {obstaculo}"
    return armas, None


def _destinos(estado: dict, unidad: dict) -> list[list[int]]:
    """Hexes reachable this move: walls and enemies block, friends can be crossed but not shared.

    Rules 1: stepping next to an enemy ends the move (zone of control). Rules 2: a normal move can
    never end or pass next to an enemy (only a charge gets there), and advancing adds its hexes.
    """
    terreno = estado["tablero"]["terreno"]
    enemigas = [e["posicion"] for e in _vivas(estado, 3 - unidad["bando"])]
    ocupadas = {hexes.clave(u["posicion"]) for u in _vivas(estado)}
    v2 = _v2(estado)
    inicio = unidad["posicion"]
    vistos = {hexes.clave(inicio)}
    frontera = [inicio]
    destinos = []
    for _ in range(unidad["movimiento"] + (unidad.get("avance", 0) if v2 else 0)):
        siguiente = []
        for actual in frontera:
            if not v2 and actual != inicio and any(hexes.distancia(actual, e) == 1 for e in enemigas):
                continue
            for v in hexes.vecinos(actual):
                k = hexes.clave(v)
                if k in vistos or terreno.get(k) == hexes.MURO or v in enemigas:
                    continue
                if v2 and any(hexes.distancia(v, e) == 1 for e in enemigas):
                    continue
                vistos.add(k)
                siguiente.append(v)
                if k not in ocupadas:
                    destinos.append(v)
        frontera = siguiente
    return sorted(destinos)


def _camino_carga(estado: dict, unidad: dict, objetivo: dict) -> tuple[int, list[int]] | None:
    """Shortest charge path: (hexes to move, free hex next to the target), or None if there is none."""
    terreno = estado["tablero"]["terreno"]
    enemigas = {hexes.clave(e["posicion"]) for e in _vivas(estado, 3 - unidad["bando"])}
    ocupadas = {hexes.clave(u["posicion"]) for u in _vivas(estado)}
    inicio = unidad["posicion"]
    vistos = {hexes.clave(inicio)}
    frontera = [inicio]
    for pasos in range(1, ALCANCE_CARGA + 1):
        siguiente = []
        llegadas = []
        for actual in frontera:
            for v in hexes.vecinos(actual):
                k = hexes.clave(v)
                if k in vistos or terreno.get(k) == hexes.MURO or k in enemigas:
                    continue
                vistos.add(k)
                siguiente.append(v)
                if k not in ocupadas and hexes.distancia(v, objetivo["posicion"]) == 1:
                    llegadas.append(v)
        if llegadas:
            return pasos, min(llegadas)
        frontera = siguiente
    return None


def _casillas_despliegue(bando: int, terreno: dict[str, str]) -> list[list[int]]:
    """Deployment hexes, front row first and from the centre out."""
    centro = hexes.ANCHO // 2
    frente = hexes.FILAS_DESPLIEGUE - 1 if bando == 1 else hexes.ALTO - hexes.FILAS_DESPLIEGUE
    casillas = [h for h in hexes.zona_despliegue(bando) if terreno.get(hexes.clave(h)) != hexes.MURO]
    return sorted(casillas, key=lambda h: (abs(h[1] - frente), abs(h[0] - centro), h[0]))
