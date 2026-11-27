"""Unit profiles for the engine, built from OpenHammer (BSData) unit data. One hex = 3 inches."""

import random
import re

PULGADAS_POR_HEX = 3
_DADOS = re.compile(r"^(\d*)D(3|6)([+-]\d+)?$")
# Units without a melee profile still fight with this one
ARMA_BASICA = {
    "nombre": "Combate cuerpo a cuerpo",
    "tipo": "cuerpo",
    "alcance": 1,
    "ataques": "1",
    "habilidad": 4,
    "fuerza": 3,
    "fp": 0,
    "dano": "1",
}


def hexes(pulgadas: int) -> int:
    """Inches to hexes, rounding to the nearest (6" = 2, 24" = 8), at least 1."""
    return max(1, (pulgadas + 1) // PULGADAS_POR_HEX)


def valido_dados(expresion: str) -> bool:
    return expresion.isdigit() or bool(_DADOS.match(expresion))


def tirar(expresion: str, rng: random.Random) -> int:
    """Roll "3", "D6", "2D3" or "D6+1" (never below 0)."""
    if expresion.isdigit():
        return int(expresion)
    numero, caras, extra = _DADOS.match(expresion).groups()
    total = sum(rng.randint(1, int(caras)) for _ in range(int(numero or 1)))
    return max(0, total + int(extra or 0))


def perfil_desde_catalogo(unidad: dict, miniaturas: int | None = None) -> dict:
    """Engine profile from an OpenHammer unit (stats, invuln_save, weapons, composition)."""
    stats = unidad["stats"]
    armas = [
        a
        for tipo, lista in (("distancia", unidad["weapons"].get("ranged", [])), ("cuerpo", unidad["weapons"].get("melee", [])))
        for a in _sin_alternativas(lista, tipo)
    ]
    composicion = unidad.get("composition") or {}
    return {
        "nombre": unidad["name"],
        "movimiento": hexes(_entero(stats["M"], 1)),
        "resistencia": _entero(stats["T"], 4),
        "salvacion": _entero(stats["SV"], 7),
        "invulnerable": _entero(unidad.get("invuln_save") or "", None),
        "heridas": max(1, _entero(stats["W"], 1)),
        "miniaturas": max(1, miniaturas or composicion.get("min_models") or 1),
        "control": _entero(stats["OC"], 0),
        "liderazgo": _entero(stats.get("LD", ""), 7),
        # Lower case, without the "Faction:" ones: what rules such as Anti-X and grenades look at
        "palabras_clave": sorted({k.lower() for k in unidad.get("keywords") or [] if not k.startswith("Faction")}),
        "armas": armas,
    }


def claves_arma(texto: str) -> dict:
    """Weapon abilities the engine plays, from the datasheet's "Keywords" text; the rest are ignored.

    Values are dice expressions ("1", "D3") for the X of Rapid Fire, Sustained Hits and Melta, and
    [keyword, roll] pairs for Anti-X.
    """
    claves: dict = {}
    for parte in (p.strip().lower() for p in texto.split(",")):
        if m := re.fullmatch(r"(rapid fire|sustained hits|melta) (\d*d?\d+)", parte):
            claves[_CLAVES_CON_VALOR[m.group(1)]] = m.group(2).upper()
        elif m := re.fullmatch(r"anti-(.+?) (\d)\+", parte):
            claves.setdefault("anti", []).append([m.group(1), int(m.group(2))])
        elif parte in _CLAVES_SIMPLES:
            claves[_CLAVES_SIMPLES[parte]] = True
    return claves


_CLAVES_CON_VALOR = {"rapid fire": "fuego_rapido", "sustained hits": "impactos_sostenidos", "melta": "fusion"}
_CLAVES_SIMPLES = {
    "assault": "asalto",
    "heavy": "pesada",
    "pistol": "pistola",
    "torrent": "torrente",
    "blast": "area",
    "lethal hits": "impactos_letales",
    "devastating wounds": "heridas_devastadoras",
    "twin-linked": "acoplada",
    "ignores cover": "ignora_cobertura",
    "hazardous": "peligrosa",
    "lance": "lanza",
    "indirect fire": "fuego_indirecto",
}


def _sin_alternativas(lista: list[dict], tipo: str) -> list[dict]:
    """Profiles marked with ➤ are alternative modes of one weapon: keep only the first."""
    vistas, armas = set(), []
    for arma in lista:
        nombre = arma["name"]
        if nombre.startswith("➤"):
            base = nombre.lstrip("➤ ").split(" - ")[0]
            if base in vistas:
                continue
            vistas.add(base)
            nombre = nombre.lstrip("➤ ")
        convertida = _arma(arma, nombre, tipo)
        if convertida:
            armas.append(convertida)
    return armas


def _arma(arma: dict, nombre: str, tipo: str) -> dict | None:
    ataques, dano = arma.get("A", "").upper().replace(" ", ""), arma.get("D", "").upper().replace(" ", "")
    if not valido_dados(ataques) or not valido_dados(dano):
        return None
    habilidad = arma.get("BS" if tipo == "distancia" else "WS", "")
    return {
        "nombre": nombre,
        "tipo": tipo,
        "alcance": 1 if tipo == "cuerpo" else hexes(_entero(arma.get("Range", ""), 1)),
        "ataques": ataques,
        # None = hits automatically (torrent weapons have no BS)
        "habilidad": _entero(habilidad, None),
        "fuerza": _entero(arma.get("S", ""), 4),
        "fp": abs(_entero(arma.get("AP", ""), 0)),
        "dano": dano,
        "claves": claves_arma(arma.get("Keywords", "")),
    }


def _entero(texto: str, defecto):
    numero = re.search(r"\d+", str(texto))
    return int(numero.group()) if numero else defecto
