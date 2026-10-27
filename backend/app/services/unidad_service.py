"""Warhammer 40K unit catalog, imported from the OpenHammer clone in `database/openhammer` (never its API)."""

import json
from pathlib import Path

from app.database import Db

OPENHAMMER = Path(__file__).resolve().parents[3] / "database" / "openhammer" / "data" / "json"

COLUMNAS = ("id", "edicion", "faccion", "alianza", "nombre", "tipo", "puntos", "tamanos", "atributos")
UPSERT = (
    f"INSERT INTO tk3tm_unidades ({', '.join(COLUMNAS)}, actualizado_en) "
    f"VALUES ({', '.join(':' + c for c in COLUMNAS)}, CURRENT_TIMESTAMP(6)) "
    f"ON DUPLICATE KEY UPDATE {', '.join(f'{c} = VALUE({c})' for c in COLUMNAS[1:])}, actualizado_en = VALUE(actualizado_en)"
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
        # Units dropped from the data disappear from the catalog
        db.ejecutar(
            "DELETE FROM tk3tm_unidades WHERE edicion = :edicion AND id NOT IN :ids",
            {"edicion": edicion, "ids": [f["id"] for f in filas]},
        )
        return len(filas)

    @staticmethod
    def listar(db: Db, edicion: str, faccion: str | None = None, q: str | None = None) -> list[dict]:
        sql = "SELECT * FROM tk3tm_unidades WHERE edicion = :edicion"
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
            "SELECT faccion, alianza, COUNT(*) AS unidades FROM tk3tm_unidades WHERE edicion = :edicion "
            "GROUP BY faccion, alianza ORDER BY alianza, faccion",
            {"edicion": edicion},
        )


def construir_filas(unidades: list[dict], edicion: str) -> list[dict]:
    """`unidades` rows from OpenHammer units, skipping those without points.

    BSData variants are thresholds ("from 11 models it costs 200"), so `tamanos` are point tiers.
    """
    filas = {}
    for u in unidades:
        base = u["points"]["base"]
        if not base:
            continue
        tamanos = {u["composition"]["min_models"]: base}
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
        }
    return list(filas.values())


def _vista(unidad: dict) -> dict:
    # JSON columns come back as text
    return {**unidad, "tamanos": json.loads(unidad["tamanos"]), "atributos": json.loads(unidad["atributos"])}
