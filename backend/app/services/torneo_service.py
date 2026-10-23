from collections import Counter

from supabase import Client

from app.models import EstadoCombate, EstadoTorneo
from app.schemas.torneo import TorneoCreate
from app.services.bracket import generar_primera_ronda, total_rondas
from app.services.errores import Conflicto, NoEncontrado


class TorneoService:
    @staticmethod
    def crear_torneo(supabase: Client, datos: TorneoCreate) -> dict:
        ids = datos.participante_ids
        if len(set(ids)) != len(ids):
            raise ValueError("Hay participantes repetidos en la selección")

        encontrados = supabase.table("participantes").select("id, nick, activo").in_("id", ids).execute().data
        faltan = set(ids) - {p["id"] for p in encontrados}
        if faltan:
            raise ValueError(f"No existen los participantes con id: {sorted(faltan)}")
        inactivos = [p["nick"] for p in encontrados if not p["activo"]]
        if inactivos:
            raise ValueError(f"Solo se pueden inscribir participantes activos. Inactivos: {', '.join(inactivos)}")

        torneo = supabase.table("torneos").insert({"nombre": datos.nombre}).execute().data[0]
        try:
            supabase.table("participante_torneo").insert(
                [{"torneo_id": torneo["id"], "participante_id": i} for i in ids]
            ).execute()
        except Exception:
            # No transactions over the REST API: undo the tournament so no empty one is left behind
            supabase.table("torneos").delete().eq("id", torneo["id"]).execute()
            raise
        return TorneoService.obtener_detalle(supabase, torneo["id"])

    @staticmethod
    def listar_torneos(supabase: Client) -> list[dict]:
        torneos = supabase.table("torneos").select("*").order("fecha_creacion", desc=True).execute().data
        inscritos = Counter(
            i["torneo_id"] for i in supabase.table("participante_torneo").select("torneo_id").execute().data
        )
        con_cuadro = {
            c["torneo_id"]
            for c in supabase.table("combates").select("torneo_id").eq("ronda", 1).eq("posicion", 1).execute().data
        }
        ganador_ids = [t["ganador_id"] for t in torneos if t["ganador_id"]]
        nicks = {}
        if ganador_ids:
            nicks = {
                p["id"]: p["nick"]
                for p in supabase.table("participantes").select("id, nick").in_("id", ganador_ids).execute().data
            }
        return [
            _resumen(t, inscritos[t["id"]], t["id"] in con_cuadro, nicks.get(t["ganador_id"]))
            for t in torneos
        ]

    @staticmethod
    def obtener_detalle(supabase: Client, torneo_id: int) -> dict:
        torneo = _obtener_torneo(supabase, torneo_id)
        inscritos = (
            supabase.table("participante_torneo")
            .select("participantes(id, nick, logo, activo)")
            .eq("torneo_id", torneo_id)
            .execute()
            .data
        )
        participantes = sorted((i["participantes"] for i in inscritos), key=lambda p: p["nick"].lower())
        combates = (
            supabase.table("combates")
            .select("*")
            .eq("torneo_id", torneo_id)
            .order("ronda")
            .order("posicion")
            .execute()
            .data
        )
        nicks = {p["id"]: p["nick"] for p in participantes}
        return {
            **_resumen(torneo, len(participantes), bool(combates), nicks.get(torneo["ganador_id"])),
            "participantes": participantes,
            "combates": [_combate(c) for c in combates],
            "total_rondas": total_rondas(len(participantes)) if len(participantes) >= 2 else 0,
            "ronda_actual": combates[-1]["ronda"] if combates else None,
        }

    @staticmethod
    def generar_cuadro(supabase: Client, torneo_id: int) -> dict:
        torneo = _obtener_torneo(supabase, torneo_id)
        if torneo["estado"] == EstadoTorneo.finalizado.value:
            raise Conflicto("El torneo está finalizado")
        if supabase.table("combates").select("id").eq("torneo_id", torneo_id).limit(1).execute().data:
            raise Conflicto("El cuadro de este torneo ya está generado")

        ids = [
            i["participante_id"]
            for i in supabase.table("participante_torneo").select("participante_id").eq("torneo_id", torneo_id).execute().data
        ]
        filas = [
            {
                "torneo_id": torneo_id,
                "ronda": 1,
                "posicion": posicion,
                "participante1_id": p1,
                "participante2_id": p2,
                # A BYE is resolved on creation: participante1 goes through
                "ganador_id": p1 if p2 is None else None,
                "estado": (EstadoCombate.finalizado if p2 is None else EstadoCombate.pendiente).value,
            }
            for posicion, (p1, p2) in enumerate(generar_primera_ronda(ids), start=1)
        ]
        try:
            supabase.table("combates").insert(filas).execute()
        except Exception as e:
            if "duplicate key" in str(e).lower():
                raise Conflicto("El cuadro de este torneo ya está generado")
            raise
        return TorneoService.obtener_detalle(supabase, torneo_id)


def _obtener_torneo(supabase: Client, torneo_id: int) -> dict:
    data = supabase.table("torneos").select("*").eq("id", torneo_id).execute().data
    if not data:
        raise NoEncontrado("Torneo no encontrado")
    return data[0]


def _resumen(torneo: dict, num_participantes: int, cuadro_generado: bool, ganador_nick: str | None) -> dict:
    return {
        **torneo,
        "ganador_nick": ganador_nick,
        "num_participantes": num_participantes,
        "cuadro_generado": cuadro_generado,
    }


def _combate(combate: dict) -> dict:
    return {**combate, "es_bye": combate["ronda"] == 1 and combate["participante2_id"] is None}
