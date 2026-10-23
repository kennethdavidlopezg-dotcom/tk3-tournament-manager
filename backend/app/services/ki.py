"""Parse the free-text ki values of dragonball-api.com and split characters into power tiers."""

import re

MULTIPLICADORES = {
    "thousand": 1e3,
    "million": 1e6,
    "billion": 1e9,
    "trillion": 1e12,
    "quadrillion": 1e15,
    "quintillion": 1e18,
    "sextillion": 1e21,
    "septillion": 1e24,
    "septllion": 1e24,  # typo present in the API data
    "octillion": 1e27,
}

_CON_PALABRA = re.compile(r"^([\d.,]+)\s+([a-z]+)$")
_SOLO_NUMERO = re.compile(r"^[\d.,]+$")


def parsear_ki(texto: str | None) -> float | None:
    """Numeric ki, or None when it is not playable (0, unknown, googolplex...)."""
    if texto is None:
        return None
    limpio = texto.strip().lower()

    con_palabra = _CON_PALABRA.match(limpio)
    if con_palabra:
        multiplicador = MULTIPLICADORES.get(con_palabra.group(2))
        if multiplicador is None:
            return None
        # With a word, "." is the decimal mark: "3.2 Billion"
        valor = float(con_palabra.group(1).replace(",", ".")) * multiplicador
    elif _SOLO_NUMERO.match(limpio):
        # Without a word, "." and "," are thousands separators: "60.000.000", "280,000,000"
        valor = float(limpio.replace(".", "").replace(",", ""))
    else:
        return None
    return valor if valor > 0 else None


def asignar_niveles(personajes: list[dict], niveles: int = 5) -> list[dict]:
    """Copy of the characters sorted by ki with a `nivel` 1..niveles of near-equal size."""
    ordenados = sorted(personajes, key=lambda p: (p["ki"], p["id"]))
    total = len(ordenados)
    return [{**p, "nivel": i * niveles // total + 1} for i, p in enumerate(ordenados)]
