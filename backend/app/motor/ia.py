"""Training AI: plays a whole turn with legal actions only, objectives first. Deterministic."""

from app.motor import hexes
from app.motor.reglas import EN_JUEGO, acciones_disponibles, aplicar


def jugar_turno(estado: dict) -> tuple[dict, list[dict]]:
    """Each unit holds or heads for an objective, then fights the weakest adjacent enemy or shoots."""
    bando = estado["bando_activo"]
    eventos: list[dict] = []
    reclamados: list[list[int]] = []
    for unidad_id in [u["id"] for u in estado["unidades"] if u["bando"] == bando and u["miniaturas_vivas"]]:
        if estado["estado"] != EN_JUEGO:
            return estado, eventos
        unidad = _unidad(estado, unidad_id)
        if unidad is None:
            continue
        acciones = acciones_disponibles(estado, unidad_id)
        destino = _destino(estado, unidad, acciones["mover"], reclamados)
        if destino and not acciones["combatir"]:
            estado, nuevos = aplicar(estado, bando, {"tipo": "mover", "unidad": unidad_id, "destino": destino})
            eventos += nuevos
            acciones = acciones_disponibles(estado, unidad_id)
        for tipo in ("combatir", "disparar"):
            if acciones[tipo]:
                objetivo = min(acciones[tipo], key=lambda i: (_aguante(_unidad(estado, i)), i))
                estado, nuevos = aplicar(estado, bando, {"tipo": tipo, "unidad": unidad_id, "objetivo": objetivo})
                eventos += nuevos
                break
    if estado["estado"] == EN_JUEGO:
        estado, nuevos = aplicar(estado, bando, {"tipo": "terminar_turno"})
        eventos += nuevos
    return estado, eventos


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


def _sin_cobertura(estado: dict, casilla: list[int]) -> bool:
    return estado["tablero"]["terreno"].get(hexes.clave(casilla)) != hexes.RUINAS


def _aguante(unidad: dict) -> int:
    return (unidad["miniaturas_vivas"] - 1) * unidad["heridas"] + unidad["herida_actual"]


def _unidad(estado: dict, unidad_id: str) -> dict | None:
    return next((u for u in estado["unidades"] if u["id"] == unidad_id and u["miniaturas_vivas"]), None)
