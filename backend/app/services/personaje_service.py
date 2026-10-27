import json
from collections import defaultdict
from pathlib import Path

import httpx

from app.database import Db
from app.services.errores import ServicioNoDisponible
from app.services.ki import asignar_niveles, parsear_ki

API_DRAGON_BALL = "https://dragonball-api.com/api"
# Versioned catalog: games never depend on the API being up
CATALOGO = Path(__file__).resolve().parent.parent / "data" / "personajes.json"


COLUMNAS = (
    "id", "nombre", "imagen", "raza", "ki", "ki_texto", "nivel",
    "transformacion_nombre", "transformacion_imagen", "transformacion_ki", "transformacion_ki_texto",
)
UPSERT = (
    f"INSERT INTO tk3tm_personajes ({', '.join(COLUMNAS)}, actualizado_en) "
    f"VALUES ({', '.join(':' + c for c in COLUMNAS)}, CURRENT_TIMESTAMP(6)) "
    f"ON DUPLICATE KEY UPDATE {', '.join(f'{c} = VALUE({c})' for c in COLUMNAS[1:])}, actualizado_en = VALUE(actualizado_en)"
)


class PersonajeService:
    @staticmethod
    def sincronizar(db: Db) -> int:
        """Load the catalog in `app/data/personajes.json` into `personajes`; returns how many."""
        filas = json.loads(CATALOGO.read_text(encoding="utf-8"))
        db.ejecutar(UPSERT, filas)

        # Characters no longer playable are removed unless a game already used them
        jugables = {f["id"] for f in filas}
        existentes = {p["id"] for p in db.todos("SELECT id FROM tk3tm_personajes")}
        sobrantes = existentes - jugables
        if sobrantes:
            usados = {
                c["personaje_id"]
                for c in db.todos(
                    "SELECT personaje_id FROM tk3tm_cartas_partida WHERE personaje_id IN :ids", {"ids": list(sobrantes)}
                )
            }
            if sobrantes - usados:
                db.ejecutar("DELETE FROM tk3tm_personajes WHERE id IN :ids", {"ids": list(sobrantes - usados)})
        return len(filas)

    @staticmethod
    def asegurar_catalogo(db: Db) -> None:
        """Sync on first use, so a fresh database needs no manual step."""
        if not db.uno("SELECT id FROM tk3tm_personajes LIMIT 1"):
            PersonajeService.sincronizar(db)

    @staticmethod
    def por_nivel(db: Db) -> dict[int, list[dict]]:
        niveles: dict[int, list[dict]] = defaultdict(list)
        for p in db.todos("SELECT * FROM tk3tm_personajes"):
            niveles[p["nivel"]].append(p)
        return dict(niveles)


def exportar_catalogo() -> int:
    """Rebuild `app/data/personajes.json` from dragonball-api.com; returns how many."""
    filas = construir_filas(_descargar())
    CATALOGO.write_text(json.dumps(filas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return len(filas)


def construir_filas(detalles: list[dict]) -> list[dict]:
    """`personajes` rows from the API's character details, skipping unplayable ki."""
    filas = []
    for d in detalles:
        ki = parsear_ki(d.get("ki"))
        if ki is None:
            continue
        transformaciones = [
            (parsear_ki(t.get("ki")), t) for t in d.get("transformations") or [] if parsear_ki(t.get("ki"))
        ]
        mejor_ki, mejor = max(transformaciones, key=lambda par: par[0], default=(None, None))
        filas.append(
            {
                "id": d["id"],
                "nombre": d["name"],
                "imagen": d["image"],
                "raza": d.get("race"),
                "ki": ki,
                "ki_texto": d["ki"].strip(),
                "transformacion_nombre": mejor["name"] if mejor else None,
                "transformacion_imagen": mejor["image"] if mejor else None,
                "transformacion_ki": mejor_ki,
                "transformacion_ki_texto": mejor["ki"].strip() if mejor else None,
            }
        )
    return asignar_niveles(filas) if filas else []


def _descargar() -> list[dict]:
    """Every character's detail (transformations only come in the detail endpoint)."""
    try:
        with httpx.Client(timeout=10) as http:
            lista = http.get(f"{API_DRAGON_BALL}/characters", params={"limit": 1000})
            lista.raise_for_status()
            detalles = []
            for personaje in lista.json()["items"]:
                if parsear_ki(personaje.get("ki")) is None:
                    continue
                detalle = http.get(f"{API_DRAGON_BALL}/characters/{personaje['id']}")
                detalle.raise_for_status()
                detalles.append(detalle.json())
            return detalles
    except (httpx.HTTPError, KeyError, ValueError):
        raise ServicioNoDisponible("No se pudo contactar con la API de Dragon Ball")
