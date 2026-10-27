"""Swiss system (docs/sistema-suizo.md): standings and pairings from confirmed fights. Pure functions.

A fight is a dict with participante1_id, participante2_id (None = bye), ganador_id (None = draw),
puntos_batalla1 and puntos_batalla2; only confirmed fights are passed in.
"""

import math

PUNTOS_VICTORIA = 3
PUNTOS_EMPATE = 1

Emparejamiento = tuple[int, int | None]


def rondas_por_defecto(num_participantes: int) -> int:
    return max(1, math.ceil(math.log2(num_participantes)))


def rondas_maximas(num_participantes: int) -> int:
    """Rounds possible without a rematch: everyone meets everyone once (one bye per round when odd)."""
    return num_participantes if num_participantes % 2 else num_participantes - 1


def clasificacion(participantes: dict[int, str], combates: list[dict]) -> list[dict]:
    """Standings: tournament points (win 3, draw 1, bye 3), then Buchholz (sum of the opponents'
    points), then battle point difference, then nick."""
    filas = {
        i: {"participante_id": i, "nick": nick, "puntos": 0, "victorias": 0, "empates": 0, "derrotas": 0,
            "byes": 0, "rivales": [], "diferencia": 0}
        for i, nick in participantes.items()
    }
    for c in combates:
        p1, p2 = c["participante1_id"], c["participante2_id"]
        if p2 is None:
            filas[p1]["byes"] += 1
            filas[p1]["puntos"] += PUNTOS_VICTORIA
            continue
        pb1, pb2 = c["puntos_batalla1"] or 0, c["puntos_batalla2"] or 0
        for yo, rival, diferencia in ((p1, p2, pb1 - pb2), (p2, p1, pb2 - pb1)):
            fila = filas[yo]
            fila["rivales"].append(rival)
            fila["diferencia"] += diferencia
            if c["ganador_id"] is None:
                fila["empates"] += 1
                fila["puntos"] += PUNTOS_EMPATE
            elif c["ganador_id"] == yo:
                fila["victorias"] += 1
                fila["puntos"] += PUNTOS_VICTORIA
            else:
                fila["derrotas"] += 1
    for fila in filas.values():
        fila["buchholz"] = sum(filas[r]["puntos"] for r in fila["rivales"])
    orden = sorted(
        filas.values(), key=lambda f: (-f["puntos"], -f["buchholz"], -f["diferencia"], f["nick"].lower(), f["participante_id"])
    )
    return [{**{k: v for k, v in f.items() if k != "rivales"}, "posicion": i} for i, f in enumerate(orden, start=1)]


def emparejar(orden: list[int], combates: list[dict]) -> list[Emparejamiento]:
    """Pair players in standings order, each with the best-placed rival not met before. With an odd
    count, the lowest-placed player without a bye yet gets it. If no rematch-free pairing exists,
    rematches are allowed rather than leaving anyone out."""
    enfrentados = {frozenset((c["participante1_id"], c["participante2_id"])) for c in combates if c["participante2_id"]}
    con_bye = {c["participante1_id"] for c in combates if c["participante2_id"] is None}
    ids = list(orden)
    bye = None
    if len(ids) % 2:
        bye = next((i for i in reversed(ids) if i not in con_bye), ids[-1])
        ids.remove(bye)
    parejas = _parejas(ids, enfrentados)
    if parejas is None:
        parejas = _parejas(ids, set())
    return parejas + ([(bye, None)] if bye is not None else [])


def _parejas(ids: list[int], enfrentados: set[frozenset]) -> list[Emparejamiento] | None:
    """Backtracking from the top of the standings; None when no valid pairing exists."""
    if not ids:
        return []
    primero, resto = ids[0], ids[1:]
    for rival in resto:
        if frozenset((primero, rival)) in enfrentados:
            continue
        siguientes = _parejas([i for i in resto if i != rival], enfrentados)
        if siguientes is not None:
            return [(primero, rival)] + siguientes
    return None
