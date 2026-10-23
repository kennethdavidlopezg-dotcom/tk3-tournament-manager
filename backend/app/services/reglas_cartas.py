"""Pure rules of the Dragon Ball card game (no database access)."""

import random

CARTAS_POR_MAZO = 5
MANOS_PARA_GANAR = 3
MAX_MANOS = 5


def repartir_mazos(por_nivel: dict[int, list[int]], rng: random.Random) -> tuple[list[int], list[int]]:
    """One character per tier for each side, never the same character twice in a game."""
    mazo1, mazo2 = [], []
    for nivel in range(1, CARTAS_POR_MAZO + 1):
        ids = por_nivel.get(nivel, [])
        if len(ids) < 2:
            raise ValueError(f"El nivel {nivel} necesita al menos 2 personajes")
        a, b = rng.sample(ids, 2)
        mazo1.append(a)
        mazo2.append(b)
    return mazo1, mazo2


def ki_efectivo(personaje: dict, transforma: bool) -> float:
    if not transforma:
        return personaje["ki"]
    if personaje.get("transformacion_ki") is None:
        raise ValueError("Este personaje no tiene transformación")
    return personaje["transformacion_ki"]


def ganador_mano(ki1: float, ki2: float) -> int | None:
    if ki1 == ki2:
        return None
    return 1 if ki1 > ki2 else 2


def resultado_partida(manos: list[dict], rng: random.Random) -> tuple[int, str] | None:
    """(winning side, motivo) once the game is decided by the resolved hands, else None."""
    puntos = {1: 0, 2: 0}
    for mano in manos:
        if mano["ganador_lado"] is not None:
            puntos[mano["ganador_lado"]] += 1
    for lado in (1, 2):
        if puntos[lado] >= MANOS_PARA_GANAR:
            return lado, "manos"
    if len(manos) < MAX_MANOS:
        return None

    if puntos[1] != puntos[2]:
        return (1 if puntos[1] > puntos[2] else 2), "manos"
    total1 = sum(m["ki1"] for m in manos)
    total2 = sum(m["ki2"] for m in manos)
    if total1 != total2:
        return (1 if total1 > total2 else 2), "desempate"
    return rng.choice([1, 2]), "desempate"
