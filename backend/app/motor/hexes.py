"""Hex board geometry: odd-r offset coordinates [col, fila], cube math for distance and lines."""

import random

ANCHO = 13
# Odd height: mirroring a row keeps its parity, so the map can be exactly symmetric
ALTO = 11
FILAS_DESPLIEGUE = 2
# Fixed objectives, symmetric between both deployment zones
OBJETIVOS = ([6, 5], [2, 5], [10, 5], [6, 2], [6, 8])

RUINAS = "ruinas"  # cover against shooting
MURO = "muro"  # impassable, blocks line of sight

_DIRECCIONES = ((1, 0, -1), (1, -1, 0), (0, -1, 1), (-1, 0, 1), (-1, 1, 0), (0, 1, -1))


def clave(hexagono) -> str:
    return f"{hexagono[0]},{hexagono[1]}"


def a_cubo(hexagono) -> tuple[int, int, int]:
    col, fila = hexagono
    x = col - (fila - (fila & 1)) // 2
    return x, -x - fila, fila


def desde_cubo(x: int, z: int) -> list[int]:
    return [x + (z - (z & 1)) // 2, z]


def distancia(a, b) -> int:
    ca, cb = a_cubo(a), a_cubo(b)
    return max(abs(ca[i] - cb[i]) for i in range(3))


def en_tablero(hexagono) -> bool:
    return 0 <= hexagono[0] < ANCHO and 0 <= hexagono[1] < ALTO


def vecinos(hexagono) -> list[list[int]]:
    x, y, z = a_cubo(hexagono)
    candidatos = (desde_cubo(x + dx, z + dz) for dx, _, dz in _DIRECCIONES)
    return [h for h in candidatos if en_tablero(h)]


def linea(a, b) -> list[list[int]]:
    """Hexes crossed by the straight line between two centres, both ends included."""
    n = distancia(a, b)
    if n == 0:
        return [list(a)]
    # A tiny nudge so lines along hex edges always fall on the same side
    ca = [c + e for c, e in zip(a_cubo(a), (1e-6, 2e-6, -3e-6))]
    cb = [c + e for c, e in zip(a_cubo(b), (1e-6, 2e-6, -3e-6))]
    resultado = []
    for i in range(n + 1):
        t = i / n
        x, y, z = (ca[k] + (cb[k] - ca[k]) * t for k in range(3))
        rx, ry, rz = round(x), round(y), round(z)
        dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy <= dz:
            rz = -rx - ry
        resultado.append(desde_cubo(rx, rz))
    return resultado


def zona_despliegue(bando: int) -> list[list[int]]:
    filas = range(FILAS_DESPLIEGUE) if bando == 1 else range(ALTO - FILAS_DESPLIEGUE, ALTO)
    return [[c, f] for f in filas for c in range(ANCHO)]


def espejo(hexagono) -> list[int]:
    return [hexagono[0], ALTO - 1 - hexagono[1]]


def generar_terreno(semilla: int) -> dict[str, str]:
    """Reproducible symmetric terrain in no man's land; walls never cut off an objective."""
    rng = random.Random(f"terreno:{semilla}")
    libres = [
        [c, f]
        for f in range(FILAS_DESPLIEGUE, ALTO // 2 + 1)
        for c in range(ANCHO)
        if [c, f] not in OBJETIVOS
    ]
    while True:
        elegidos = rng.sample(libres, 14)
        terreno = {}
        for i, h in enumerate(elegidos):
            tipo = MURO if i < 4 else RUINAS
            terreno[clave(h)] = tipo
            terreno[clave(espejo(h))] = tipo
        if _todo_alcanzable(terreno):
            return terreno


def _todo_alcanzable(terreno: dict[str, str]) -> bool:
    inicio = [0, 0]
    vistos = {clave(inicio)}
    pendientes = [inicio]
    while pendientes:
        actual = pendientes.pop()
        for v in vecinos(actual):
            if clave(v) not in vistos and terreno.get(clave(v)) != MURO:
                vistos.add(clave(v))
                pendientes.append(v)
    abiertos = sum(1 for f in range(ALTO) for c in range(ANCHO) if terreno.get(clave([c, f])) != MURO)
    return len(vistos) == abiertos
