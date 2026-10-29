"""Mesa de Guerra rules (docs/reglas-mesa-de-guerra.md). Pure functions over a JSON-ready state.

The server owns the state: clients send actions, `aplicar` validates them, rolls the dice and
returns the new state plus the events to persist. Nothing here touches FastAPI or the database.
"""

import copy
import random

from app.motor import hexes
from app.motor.perfiles import ARMA_BASICA, tirar

VERSION_REGLAS = 1
RONDAS = 5
PUNTOS_POR_OBJETIVO = 5
MAX_PUNTOS_TURNO = 15
EN_JUEGO = "en_juego"
FINALIZADA = "finalizada"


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
                    "ha_movido": False,
                    "ha_atacado": False,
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
    vacias = {"mover": [], "disparar": [], "combatir": []}
    if estado["estado"] != EN_JUEGO or unidad["bando"] != estado["bando_activo"] or unidad["ha_atacado"]:
        return vacias
    enemigas = _vivas(estado, 3 - unidad["bando"])
    trabada = any(hexes.distancia(unidad["posicion"], e["posicion"]) == 1 for e in enemigas)
    return {
        "mover": [] if unidad["ha_movido"] else _destinos(estado, unidad),
        "disparar": [] if trabada else [e["id"] for e in enemigas if _armas_disparo(estado, unidad, e)],
        "combatir": [e["id"] for e in enemigas if hexes.distancia(unidad["posicion"], e["posicion"]) == 1],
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
    if tipo == "mover":
        _mover(nuevo, eventos, bando, accion)
    elif tipo in ("disparar", "combatir"):
        _atacar(nuevo, eventos, bando, accion, tipo)
    elif tipo == "terminar_turno":
        _terminar_turno(nuevo, eventos)
    else:
        raise AccionInvalida("Acción desconocida")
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
    event gives back exactly the same rolls and the same final state.
    """
    actual = _estado_inicial(estado)
    fotogramas = [_fotograma(actual)]
    for evento in eventos:
        if evento["secuencia"] <= actual["secuencia"]:
            continue
        tipo = evento["tipo"]
        if tipo == "movimiento":
            actual, nuevos = aplicar(actual, evento["bando"], {"tipo": "mover", "unidad": evento["unidad"], "destino": evento["hasta"]})
        elif tipo == "ataque":
            accion = "combatir" if evento["cuerpo_a_cuerpo"] else "disparar"
            actual, nuevos = aplicar(actual, evento["bando"], {"tipo": accion, "unidad": evento["unidad"], "objetivo": evento["objetivo"]})
        elif tipo == "fin_turno":
            actual, nuevos = aplicar(actual, evento["bando"], {"tipo": "terminar_turno"})
        elif evento["motivo"] == "abandono":
            actual, nuevos = aplicar(actual, 3 - evento["ganador"], {"tipo": "rendirse"})
        elif evento["motivo"] == "desconexion":
            actual, nuevos = finalizar_por_desconexion(actual, 3 - evento["ganador"])
        else:
            # Battle ended by rounds or annihilation: the previous event already produced it
            continue
        # One action can emit several events (an attack that ends the battle): one frame each
        fotogramas += [_fotograma(actual, e["secuencia"]) for e in nuevos]
    return fotogramas


def objetivos_controlados(estado: dict, bando: int) -> list[list[int]]:
    """Objectives where the side has more control (OC x models) within 1 hex than the enemy."""
    controlados = []
    for objetivo in estado["tablero"]["objetivos"]:
        control = [0, 0]
        for u in _vivas(estado):
            if hexes.distancia(u["posicion"], objetivo) <= 1:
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


def linea_de_vision(estado: dict, desde, hasta) -> bool:
    """No wall between both hexes (units and ruins do not block it)."""
    terreno = estado["tablero"]["terreno"]
    return all(terreno.get(hexes.clave(h)) != hexes.MURO for h in hexes.linea(desde, hasta)[1:-1])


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
    mejor = min(armadura, objetivo["invulnerable"] or 7)
    return min(7, max(2, mejor))


# --- actions ---------------------------------------------------------------------------------


def _mover(estado: dict, eventos: list[dict], bando: int, accion: dict) -> None:
    unidad = _propia(estado, bando, accion.get("unidad"))
    if unidad["ha_movido"] or unidad["ha_atacado"]:
        raise AccionInvalida("Esta unidad ya no puede moverse en este turno")
    destino = accion.get("destino")
    if not isinstance(destino, list) or destino not in _destinos(estado, unidad):
        raise AccionInvalida("La unidad no puede llegar a esa casilla")
    trabada = any(hexes.distancia(unidad["posicion"], e["posicion"]) == 1 for e in _vivas(estado, 3 - bando))
    desde = unidad["posicion"]
    unidad["posicion"] = destino
    unidad["ha_movido"] = True
    # Falling back from melee spends the attack of the turn
    unidad["ha_atacado"] = trabada
    _evento(estado, eventos, "movimiento", bando, unidad=unidad["id"], desde=desde, hasta=destino, retirada=trabada)


def _atacar(estado: dict, eventos: list[dict], bando: int, accion: dict, tipo: str) -> None:
    unidad = _propia(estado, bando, accion.get("unidad"))
    objetivo = _unidad(estado, accion.get("objetivo"))
    disponibles = acciones_disponibles(estado, unidad["id"])
    if objetivo["id"] not in disponibles[tipo]:
        raise AccionInvalida(
            "No hay objetivo válido para disparar" if tipo == "disparar" else "El objetivo no está en combate cuerpo a cuerpo"
        )
    if tipo == "disparar":
        armas = _armas_disparo(estado, unidad, objetivo)
        cobertura = estado["tablero"]["terreno"].get(hexes.clave(objetivo["posicion"])) == hexes.RUINAS
    else:
        armas = [a for a in unidad["armas"] if a["tipo"] == "cuerpo"] or [ARMA_BASICA]
        cobertura = False
    rng = random.Random(f"{estado['semilla']}:{estado['secuencia'] + 1}")
    miniaturas_antes = objetivo["miniaturas_vivas"]
    resumen = []
    for arma in armas:
        resumen.append(_resolver_arma(rng, unidad, objetivo, arma, cobertura))
        if objetivo["miniaturas_vivas"] == 0:
            break
    unidad["ha_atacado"] = True
    _evento(
        estado,
        eventos,
        "ataque",
        bando,
        unidad=unidad["id"],
        objetivo=objetivo["id"],
        cuerpo_a_cuerpo=tipo == "combatir",
        cobertura=cobertura,
        armas=resumen,
        bajas=miniaturas_antes - objetivo["miniaturas_vivas"],
        destruida=objetivo["miniaturas_vivas"] == 0,
    )
    if not _vivas(estado, objetivo["bando"]):
        _finalizar(estado, eventos, bando, "aniquilacion")


def _resolver_arma(rng: random.Random, atacante: dict, objetivo: dict, arma: dict, cobertura: bool) -> dict:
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
        dano = tirar(arma["dano"], rng)
        # Damage beyond the current model's wounds is lost, as in the tabletop game
        aplicado = min(dano, objetivo["herida_actual"])
        dano_total += aplicado
        objetivo["herida_actual"] -= aplicado
        if objetivo["herida_actual"] == 0:
            objetivo["miniaturas_vivas"] -= 1
            objetivo["herida_actual"] = objetivo["heridas"] if objetivo["miniaturas_vivas"] else 0
    return {
        "arma": arma["nombre"],
        "ataques": ataques,
        "impactos": impactos,
        "heridas": heridas,
        "salvaciones_falladas": fallidas,
        "dano": dano_total,
    }


def _terminar_turno(estado: dict, eventos: list[dict]) -> None:
    bando = estado["bando_activo"]
    controlados = objetivos_controlados(estado, bando)
    # No objective scores in the first battle round
    obtenidos = 0 if estado["ronda"] == 1 else min(MAX_PUNTOS_TURNO, PUNTOS_POR_OBJETIVO * len(controlados))
    estado["puntos"][bando - 1] += obtenidos
    _evento(estado, eventos, "fin_turno", bando, ronda=estado["ronda"], objetivos=controlados, puntos_obtenidos=obtenidos)
    for u in estado["unidades"]:
        u["ha_movido"] = u["ha_atacado"] = False
    if bando == 2:
        if estado["ronda"] == RONDAS:
            p1, p2 = estado["puntos"]
            _finalizar(estado, eventos, None if p1 == p2 else (1 if p1 > p2 else 2), "rondas")
            return
        estado["ronda"] += 1
    estado["bando_activo"] = 3 - bando


def _finalizar(estado: dict, eventos: list[dict], ganador: int | None, motivo: str) -> None:
    estado["estado"] = FINALIZADA
    estado["ganador"] = ganador
    estado["motivo_fin"] = motivo
    _evento(estado, eventos, "fin_batalla", None, ganador=ganador, motivo=motivo, puntos=list(estado["puntos"]))


# --- helpers ---------------------------------------------------------------------------------


def _estado_inicial(estado: dict) -> dict:
    """The state right after deployment: same board and profiles, units back in their zones."""
    inicial = copy.deepcopy(estado)
    inicial.update(secuencia=0, estado=EN_JUEGO, ronda=1, bando_activo=1, puntos=[0, 0], ganador=None, motivo_fin=None)
    for bando in (1, 2):
        casillas = _casillas_despliegue(bando, inicial["tablero"]["terreno"])
        for u in inicial["unidades"]:
            if u["bando"] == bando:
                i = int(u["id"].split("-")[1])
                u.update(posicion=casillas[i - 1], miniaturas_vivas=u["miniaturas"], herida_actual=u["heridas"])
                u.update(ha_movido=False, ha_atacado=False)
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
    distancia = hexes.distancia(unidad["posicion"], objetivo["posicion"])
    if not linea_de_vision(estado, unidad["posicion"], objetivo["posicion"]):
        return []
    return [a for a in unidad["armas"] if a["tipo"] == "distancia" and a["alcance"] >= distancia]


def _destinos(estado: dict, unidad: dict) -> list[list[int]]:
    """Hexes reachable this move: walls and enemies block, friends can be crossed but not
    shared, and stepping next to an enemy ends the move (zone of control)."""
    terreno = estado["tablero"]["terreno"]
    enemigas = [e["posicion"] for e in _vivas(estado, 3 - unidad["bando"])]
    ocupadas = {hexes.clave(u["posicion"]) for u in _vivas(estado)}
    inicio = unidad["posicion"]
    vistos = {hexes.clave(inicio)}
    frontera = [inicio]
    destinos = []
    for _ in range(unidad["movimiento"]):
        siguiente = []
        for actual in frontera:
            if actual != inicio and any(hexes.distancia(actual, e) == 1 for e in enemigas):
                continue
            for v in hexes.vecinos(actual):
                k = hexes.clave(v)
                if k in vistos or terreno.get(k) == hexes.MURO or v in enemigas:
                    continue
                vistos.add(k)
                siguiente.append(v)
                if k not in ocupadas:
                    destinos.append(v)
        frontera = siguiente
    return sorted(destinos)


def _casillas_despliegue(bando: int, terreno: dict[str, str]) -> list[list[int]]:
    """Deployment hexes, front row first and from the centre out."""
    centro = hexes.ANCHO // 2
    frente = hexes.FILAS_DESPLIEGUE - 1 if bando == 1 else hexes.ALTO - hexes.FILAS_DESPLIEGUE
    casillas = [h for h in hexes.zona_despliegue(bando) if terreno.get(hexes.clave(h)) != hexes.MURO]
    return sorted(casillas, key=lambda h: (abs(h[1] - frente), abs(h[0] - centro), h[0]))
