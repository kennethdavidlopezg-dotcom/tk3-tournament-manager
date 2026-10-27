from collections import defaultdict
from datetime import datetime, timezone

import httpx
from supabase import Client

from app.services.errores import ServicioNoDisponible
from app.services.ki import asignar_niveles, parsear_ki

API_DRAGON_BALL = "https://dragonball-api.com/api"


class PersonajeService:
    @staticmethod
    def sincronizar(supabase: Client) -> int:
        """Copy the playable characters of dragonball-api.com into `personajes`; returns how many."""
        filas = construir_filas(_descargar())
        ahora = datetime.now(timezone.utc).isoformat()
        supabase.table("personajes").upsert([{**f, "actualizado_en": ahora} for f in filas]).execute()

        # Characters no longer playable are removed unless a game already used them
        jugables = {f["id"] for f in filas}
        existentes = {p["id"] for p in supabase.table("personajes").select("id").execute().data}
        sobrantes = existentes - jugables
        if sobrantes:
            usados = {
                c["personaje_id"]
                for c in supabase.table("cartas_partida")
                .select("personaje_id")
                .in_("personaje_id", list(sobrantes))
                .execute()
                .data
            }
            if sobrantes - usados:
                supabase.table("personajes").delete().in_("id", list(sobrantes - usados)).execute()
        return len(filas)

    @staticmethod
    def asegurar_catalogo(supabase: Client) -> None:
        """Sync on first use, so a fresh database needs no manual step."""
        if not supabase.table("personajes").select("id").limit(1).execute().data:
            PersonajeService.sincronizar(supabase)

    @staticmethod
    def por_nivel(supabase: Client) -> dict[int, list[dict]]:
        niveles: dict[int, list[dict]] = defaultdict(list)
        for p in supabase.table("personajes").select("*").execute().data:
            niveles[p["nivel"]].append(p)
        return dict(niveles)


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
