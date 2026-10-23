from collections import Counter

from supabase import Client

from app.models import EstadoCombate, EstadoTorneo
from app.services.bracket import total_rondas
from app.services.errores import NoEncontrado


class InformeService:
    @staticmethod
    def estadisticas_participantes(supabase: Client) -> list[dict]:
        """Wins/losses per participant. BYEs are free passes, not fights, so they are not counted."""
        participantes = supabase.table("participantes").select("id, nick, logo, activo").execute().data
        jugados = Counter(
            i["participante_id"] for i in supabase.table("participante_torneo").select("participante_id").execute().data
        )
        ganados = Counter(
            t["ganador_id"]
            for t in supabase.table("torneos").select("ganador_id").eq("estado", EstadoTorneo.finalizado.value).execute().data
        )
        victorias, derrotas = Counter(), Counter()
        for c in _combates_disputados(supabase).execute().data:
            perdedor = c["participante2_id"] if c["ganador_id"] == c["participante1_id"] else c["participante1_id"]
            victorias[c["ganador_id"]] += 1
            derrotas[perdedor] += 1

        estadisticas = [
            {
                **p,
                "torneos_jugados": jugados[p["id"]],
                "torneos_ganados": ganados[p["id"]],
                "combates": victorias[p["id"]] + derrotas[p["id"]],
                "victorias": victorias[p["id"]],
                "derrotas": derrotas[p["id"]],
            }
            for p in participantes
        ]
        # Titles, then wins, then fewest losses; participants who never fought go last
        return sorted(
            estadisticas,
            key=lambda e: (-e["torneos_ganados"], -e["victorias"], e["combates"] == 0, e["derrotas"], e["nick"].lower()),
        )

    @staticmethod
    def historial_torneo(supabase: Client, torneo_id: int) -> dict:
        """Fights actually played in a tournament (BYEs excluded), in bracket order."""
        data = supabase.table("torneos").select("id, nombre, estado").eq("id", torneo_id).execute().data
        if not data:
            raise NoEncontrado("Torneo no encontrado")
        torneo = data[0]

        inscritos = (
            supabase.table("participante_torneo")
            .select("participantes(id, nick)")
            .eq("torneo_id", torneo_id)
            .execute()
            .data
        )
        nicks = {i["participantes"]["id"]: i["participantes"]["nick"] for i in inscritos}
        combates = _combates_disputados(supabase).eq("torneo_id", torneo_id).order("ronda").order("posicion").execute().data
        return {
            "torneo_id": torneo["id"],
            "nombre": torneo["nombre"],
            "estado": torneo["estado"],
            "total_rondas": total_rondas(len(nicks)) if len(nicks) >= 2 else 0,
            "combates": [
                {
                    "id": c["id"],
                    "ronda": c["ronda"],
                    "posicion": c["posicion"],
                    "participante1_nick": nicks[c["participante1_id"]],
                    "participante2_nick": nicks[c["participante2_id"]],
                    "ganador_nick": nicks[c["ganador_id"]],
                    "fecha": c["fecha_actualizacion"],
                }
                for c in combates
            ],
        }


def _combates_disputados(supabase: Client):
    """Finished fights with two participants (excludes BYEs)."""
    return (
        supabase.table("combates")
        .select("id, ronda, posicion, participante1_id, participante2_id, ganador_id, fecha_actualizacion")
        .eq("estado", EstadoCombate.finalizado.value)
        .not_.is_("participante2_id", "null")
    )
