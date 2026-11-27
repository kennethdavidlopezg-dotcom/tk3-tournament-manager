"""Warhammer 40K unit catalog, imported from the OpenHammer clone in `database/openhammer` (never its API)."""

import json
from pathlib import Path

from app.database import Db
from app.motor import perfil_desde_catalogo
from app.services.errores import NoEncontrado

OPENHAMMER = Path(__file__).resolve().parents[3] / "database" / "openhammer" / "data" / "json"

COLUMNAS = (
    "id", "edicion", "faccion", "alianza", "nombre", "tipo", "puntos", "tamanos", "atributos", "invulnerable", "armas",
    "palabras_clave", "habilidades",
)
# Only placeholders in VALUES, so the driver sends all rows in one multi-row INSERT
UPSERT = (
    f"INSERT INTO tk3tm_unidades ({', '.join(COLUMNAS)}) "
    f"VALUES ({', '.join(':' + c for c in COLUMNAS)}) "
    f"ON DUPLICATE KEY UPDATE {', '.join(f'{c} = VALUE({c})' for c in COLUMNAS[1:])}, "
    "actualizado_en = CURRENT_TIMESTAMP(6)"
)


class UnidadService:
    @staticmethod
    def importar(db: Db, edicion: str = "10e", carpeta: Path = OPENHAMMER) -> int:
        """Load every faction file of an edition into `unidades`; returns how many units."""
        archivos = sorted((carpeta / edicion).glob("*.json"))
        if not archivos:
            raise FileNotFoundError(
                f"No hay datos de {edicion} en {carpeta}; ejecuta: git submodule update --init"
            )
        filas = construir_filas([u for a in archivos for u in json.loads(a.read_text(encoding="utf-8"))], edicion)
        db.ejecutar(UPSERT, filas)
        # Units dropped from the data leave the catalog; those still in a list stay, marked as outdated
        db.ejecutar(
            "UPDATE tk3tm_unidades SET vigente = id IN :ids WHERE edicion = :edicion",
            {"edicion": edicion, "ids": [f["id"] for f in filas]},
        )
        db.ejecutar(
            "DELETE FROM tk3tm_unidades WHERE edicion = :edicion AND NOT vigente "
            "AND id NOT IN (SELECT unidad_id FROM tk3tm_lista_unidades)",
            {"edicion": edicion},
        )
        return len(filas)

    @staticmethod
    def listar(db: Db, edicion: str, faccion: str | None = None, q: str | None = None) -> list[dict]:
        sql = "SELECT * FROM tk3tm_unidades WHERE edicion = :edicion AND vigente"
        params: dict = {"edicion": edicion}
        if faccion:
            sql += " AND faccion = :faccion"
            params["faccion"] = faccion
        if q:
            sql += " AND nombre LIKE CONCAT('%', :q, '%')"
            params["q"] = q
        return [_vista(u) for u in db.todos(sql + " ORDER BY faccion, nombre", params)]

    @staticmethod
    def facciones(db: Db, edicion: str) -> list[dict]:
        return db.todos(
            "SELECT faccion, alianza, COUNT(*) AS unidades FROM tk3tm_unidades WHERE edicion = :edicion AND vigente "
            "GROUP BY faccion, alianza ORDER BY alianza, faccion",
            {"edicion": edicion},
        )

    @staticmethod
    def ficha(db: Db, unidad_id: str) -> dict:
        """The whole datasheet of a unit: profile, weapons, abilities and keywords."""
        unidad = db.uno("SELECT * FROM tk3tm_unidades WHERE id = :id", {"id": unidad_id})
        if unidad is None:
            raise NoEncontrado("Unidad no encontrada")
        return {
            **_vista(unidad),
            "armas": json.loads(unidad["armas"]),
            "palabras_clave": json.loads(unidad["palabras_clave"]),
            "habilidades": json.loads(unidad["habilidades"]),
        }


def construir_filas(unidades: list[dict], edicion: str) -> list[dict]:
    """`unidades` rows from OpenHammer units, skipping those without points.

    BSData variants are thresholds ("from 11 models it costs 200"), so `tamanos` are point tiers.
    """
    filas = {}
    for u in unidades:
        base = u["points"]["base"]
        if not base:
            continue
        tamanos = {u["composition"]["min_models"] or 1: base}
        for variante in u["points"]["variants"]:
            tamanos.setdefault(variante["models"], variante["points"])
        id_ = f"{edicion}-{u['id']}"
        filas[id_] = {
            "id": id_,
            "edicion": edicion,
            "faccion": u["faction"],
            "alianza": u["faction_type"],
            "nombre": u["name"],
            "tipo": u.get("type"),
            "puntos": base,
            "tamanos": json.dumps([{"miniaturas": m, "puntos": p} for m, p in sorted(tamanos.items())]),
            "atributos": json.dumps(u["stats"]),
            "invulnerable": u.get("invuln_save"),
            "armas": json.dumps(u.get("weapons") or {}),
            "palabras_clave": json.dumps(u.get("keywords") or []),
            # Unit abilities with their text, then the faction rules it follows (names only in the data)
            "habilidades": json.dumps(
                [{"nombre": a["name"], "descripcion": a.get("description")} for a in u.get("abilities") or []]
                + [{"nombre": r, "descripcion": None} for r in u.get("special_rules") or []]
            ),
        }
    return list(filas.values())


def _vista(unidad: dict) -> dict:
    # JSON columns come back as text
    return {**unidad, "tamanos": json.loads(unidad["tamanos"]), "atributos": json.loads(unidad["atributos"])}


def miniaturas_en_mesa(tamanos: list[dict], tramo: int) -> int:
    """Models fielded for a point tier. Tiers are thresholds ("from 11 models": 200) and the data often
    says min 1, so a tier fields one model less than the next threshold, and the last tier twice the one before."""
    if tramo + 1 < len(tamanos):
        return max(tamanos[tramo]["miniaturas"], tamanos[tramo + 1]["miniaturas"] - 1)
    if tramo > 0:
        return max(tamanos[tramo]["miniaturas"], 2 * (tamanos[tramo]["miniaturas"] - 1))
    return tamanos[tramo]["miniaturas"]


def para_motor(unidad: dict, miniaturas: int) -> dict:
    """Engine profile of a catalog row (`armas` still as JSON text) fielded with `miniaturas` models."""
    return perfil_desde_catalogo(
        {
            "name": unidad["nombre"],
            "stats": json.loads(unidad["atributos"]),
            "invuln_save": unidad["invulnerable"],
            "weapons": json.loads(unidad["armas"]),
            "keywords": json.loads(unidad.get("palabras_clave") or "[]"),
        },
        miniaturas,
    )
