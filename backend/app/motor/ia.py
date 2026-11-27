"""Training AI: plays a whole turn with legal actions only, objectives first. Deterministic."""

from app.motor import hexes
from app.motor.reglas import CUERPO_A_TIERRA, EN_JUEGO, FUEGO_DEFENSIVO, acciones_disponibles, aplicar


def jugar_turno(estado: dict) -> tuple[dict, list[dict]]:
    """Each unit fights if engaged; otherwise it holds or heads for an objective, shoots (or throws
    grenades) at the weakest target and charges when its melee hits harder than its guns. Spare
    command points go to defensive fire and going to ground."""
    bando = estado["bando_activo"]
    eventos: list[dict] = []
    reclamados: list[list[int]] = []

    def hacer(accion: dict) -> None:
        nonlocal estado
        estado, nuevos = aplicar(estado, bando, accion)
        eventos.extend(nuevos)

    for unidad_id in [u["id"] for u in estado["unidades"] if u["bando"] == bando and u["miniaturas_vivas"]]:
        if estado["estado"] != EN_JUEGO:
            return estado, eventos
        unidad = _unidad(estado, unidad_id)
        if unidad is None:
            continue
        acciones = acciones_disponibles(estado, unidad_id)
        destino = _destino(estado, unidad, acciones["mover"], reclamados)
        if destino and not acciones["combatir"]:
            hacer({"tipo": "mover", "unidad": unidad_id, "destino": destino})
            acciones = acciones_disponibles(estado, unidad_id)
        for tipo in ("combatir", "disparar", "granada"):
            if acciones.get(tipo) and estado["estado"] == EN_JUEGO:
                hacer({"tipo": tipo, "unidad": unidad_id, "objetivo": _mas_debil(estado, acciones[tipo])})
                break
        if estado["estado"] != EN_JUEGO or _unidad(estado, unidad_id) is None:
            continue
        acciones = acciones_disponibles(estado, unidad_id)
        if acciones.get("cargar") and _prefiere_cuerpo(_unidad(estado, unidad_id)):
            hacer({"tipo": "cargar", "unidad": unidad_id, "objetivo": _mas_debil(estado, acciones["cargar"]), "repetir": True})
            if estado["estado"] == EN_JUEGO and _unidad(estado, unidad_id):
                acciones = acciones_disponibles(estado, unidad_id)
                if acciones["combatir"]:
                    hacer({"tipo": "combatir", "unidad": unidad_id, "objetivo": _mas_debil(estado, acciones["combatir"])})
    if estado["estado"] == EN_JUEGO and "puntos_mando" in estado:
        _estratagemas(estado, bando, hacer, lambda: estado)
    if estado["estado"] == EN_JUEGO:
        hacer({"tipo": "terminar_turno"})
    return estado, eventos


def _estratagemas(estado: dict, bando: int, hacer, actual) -> None:
    """Keep one command point for re-rolls; spend the rest on the units closest to the enemy."""
    for nombre in (FUEGO_DEFENSIVO, CUERPO_A_TIERRA):
        estado = actual()
        if estado["puntos_mando"][bando - 1] < 2:
            return
        enemigas = [e["posicion"] for e in estado["unidades"] if e["bando"] != bando and e["miniaturas_vivas"]]
        candidatas = [
            u
            for u in estado["unidades"]
            if u["bando"] == bando and u["miniaturas_vivas"] and nombre in acciones_disponibles(estado, u["id"])["estratagemas"]
        ]
        if candidatas and enemigas:
            elegida = min(candidatas, key=lambda u: (min(hexes.distancia(u["posicion"], e) for e in enemigas), u["id"]))
            hacer({"tipo": "estratagema", "nombre": nombre, "unidad": elegida["id"]})


def _prefiere_cuerpo(unidad: dict) -> bool:
    """Charge when the melee weapons promise more damage than the ranged ones."""
    def potencia(tipo: str) -> float:
        return max(
            (_media(a["ataques"]) * _media(a["dano"]) * (a["fuerza"] + a["fp"]) for a in unidad["armas"] if a["tipo"] == tipo),
            default=0,
        )

    return potencia("cuerpo") >= potencia("distancia")


def _media(expresion: str) -> float:
    if expresion.isdigit():
        return int(expresion)
    numero, _, resto = expresion.partition("D")
    caras, _, extra = resto.replace("-", "+-").partition("+")
    return int(numero or 1) * (int(caras) + 1) / 2 + int(extra or 0)


def _destino(estado: dict, unidad: dict, opciones: list[list[int]], reclamados: list[list[int]]) -> list[int] | None:
    """Closest free objective (one per unit); with all taken, the nearest enemy. None = stay put."""
    libres = [o for o in estado["tablero"]["objetivos"] if o not in reclamados]
    if libres:
        meta = min(libres, key=lambda o: (hexes.distancia(unidad["posicion"], o), o))
        reclamados.append(meta)
    else:
        enemigas = [e["posicion"] for e in estado["unidades"] if e["bando"] != unidad["bando"] and e["miniaturas_vivas"]]
        meta = min(enemigas, key=lambda e: (hexes.distancia(unidad["posicion"], e), e))
    if hexes.distancia(unidad["posicion"], meta) <= (1 if libres else 0) or not opciones:
        return None
    mejor = min(opciones, key=lambda d: (hexes.distancia(d, meta), _sin_cobertura(estado, d), d))
    return mejor if hexes.distancia(mejor, meta) < hexes.distancia(unidad["posicion"], meta) else None


def _mas_debil(estado: dict, ids: list[str]) -> str:
    return min(ids, key=lambda i: (_aguante(_unidad(estado, i)), i))


def _sin_cobertura(estado: dict, casilla: list[int]) -> bool:
    return estado["tablero"]["terreno"].get(hexes.clave(casilla)) != hexes.RUINAS


def _aguante(unidad: dict) -> int:
    return (unidad["miniaturas_vivas"] - 1) * unidad["heridas"] + unidad["herida_actual"]


def _unidad(estado: dict, unidad_id: str) -> dict | None:
    return next((u for u in estado["unidades"] if u["id"] == unidad_id and u["miniaturas_vivas"]), None)
