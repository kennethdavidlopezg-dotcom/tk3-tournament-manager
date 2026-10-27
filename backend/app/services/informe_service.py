from collections import Counter

from app.database import Db
from app.models import EstadoCombate, EstadoTorneo
from app.services.bracket import total_rondas
from app.services.suizo import rondas_por_defecto
from app.services.errores import NoEncontrado

# Finished fights with two participants (excludes BYEs)
COMBATES_DISPUTADOS = (
    "SELECT id, ronda, posicion, participante1_id, participante2_id, ganador_id, fecha_actualizacion "
    "FROM tk3tm_combates WHERE estado = :finalizado AND participante2_id IS NOT NULL"
)


class InformeService:
    @staticmethod
    def estadisticas_participantes(db: Db) -> list[dict]:
        """Wins/losses per participant. BYEs are free passes, not fights, so they are not counted."""
        participantes = db.todos("SELECT id, nick, logo, activo FROM tk3tm_participantes")
        jugados = Counter(i["participante_id"] for i in db.todos("SELECT participante_id FROM tk3tm_participante_torneo"))
        ganados = Counter(
            t["ganador_id"]
            for t in db.todos(
                "SELECT ganador_id FROM tk3tm_torneos WHERE estado = :estado", {"estado": EstadoTorneo.finalizado.value}
            )
        )
        victorias, derrotas = Counter(), Counter()
        for c in db.todos(COMBATES_DISPUTADOS, {"finalizado": EstadoCombate.finalizado.value}):
            if c["ganador_id"] is None:
                # A swiss draw: a fight for both, a win for neither
                continue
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
    def historial_torneo(db: Db, torneo_id: int) -> dict:
        """Fights actually played in a tournament (BYEs excluded), in bracket order."""
        torneo = db.uno("SELECT id, nombre, estado, formato, num_rondas FROM tk3tm_torneos WHERE id = :id", {"id": torneo_id})
        if torneo is None:
            raise NoEncontrado("Torneo no encontrado")

        inscritos = db.todos(
            "SELECT p.id, p.nick FROM tk3tm_participante_torneo pt "
            "JOIN tk3tm_participantes p ON p.id = pt.participante_id WHERE pt.torneo_id = :torneo_id",
            {"torneo_id": torneo_id},
        )
        nicks = {i["id"]: i["nick"] for i in inscritos}
        combates = db.todos(
            f"{COMBATES_DISPUTADOS} AND torneo_id = :torneo_id ORDER BY ronda, posicion",
            {"finalizado": EstadoCombate.finalizado.value, "torneo_id": torneo_id},
        )
        return {
            "torneo_id": torneo["id"],
            "nombre": torneo["nombre"],
            "estado": torneo["estado"],
            "total_rondas": 0 if len(nicks) < 2
            else (torneo["num_rondas"] or rondas_por_defecto(len(nicks))) if torneo["formato"] == "suizo"
            else total_rondas(len(nicks)),
            "combates": [
                {
                    "id": c["id"],
                    "ronda": c["ronda"],
                    "posicion": c["posicion"],
                    "participante1_nick": nicks[c["participante1_id"]],
                    "participante2_nick": nicks[c["participante2_id"]],
                    "ganador_nick": nicks.get(c["ganador_id"]),
                    "fecha": c["fecha_actualizacion"],
                }
                for c in combates
            ],
        }
