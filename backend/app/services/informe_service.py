from collections import Counter, defaultdict

from app.database import Db
from app.models import EstadoCombate, EstadoTorneo, Formato
from app.services.bracket import total_rondas
from app.services.suizo import clasificacion, rondas_por_defecto
from app.services.errores import NoEncontrado

# Finished fights with two participants (excludes BYEs)
COMBATES_DISPUTADOS = (
    "SELECT id, ronda, posicion, participante1_id, participante2_id, ganador_id, fecha_actualizacion "
    "FROM tk3tm_combates WHERE estado = :finalizado AND participante2_id IS NOT NULL"
)


class InformeService:
    @staticmethod
    def ranking(db: Db, formato: Formato | None = None) -> list[dict]:
        """Global ranking from confirmed fights of started tournaments, optionally of one format."""
        filtro = " AND formato = :formato" if formato else ""
        torneos = db.todos(
            f"SELECT id, formato, estado, ganador_id FROM tk3tm_torneos WHERE estado <> :inscripcion{filtro}",
            {"inscripcion": EstadoTorneo.inscripcion.value, "formato": formato.value if formato else None},
        )
        ids = {t["id"] for t in torneos}
        inscripciones = [
            i for i in db.todos("SELECT torneo_id, participante_id FROM tk3tm_participante_torneo") if i["torneo_id"] in ids
        ]
        combates = [
            c
            for c in db.todos(
                "SELECT torneo_id, ronda, participante1_id, participante2_id, ganador_id, puntos_batalla1, puntos_batalla2 "
                "FROM tk3tm_combates WHERE estado = :finalizado",
                {"finalizado": EstadoCombate.finalizado.value},
            )
            if c["torneo_id"] in ids
        ]
        participantes = db.todos("SELECT id, nick, logo, activo FROM tk3tm_participantes")
        return ranking(participantes, torneos, inscripciones, combates)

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


def ranking(participantes: list[dict], torneos: list[dict], inscripciones: list[dict], combates: list[dict]) -> list[dict]:
    """Wins, draws and losses per participant (byes are free passes, not fights), titles and best
    finishing position in finished tournaments. Ordered by titles, wins, draws, then fewest losses;
    participants who never fought go last."""
    jugados = Counter(i["participante_id"] for i in inscripciones)
    ganados = Counter(t["ganador_id"] for t in torneos if t["estado"] == EstadoTorneo.finalizado.value)
    victorias, empates, derrotas = Counter(), Counter(), Counter()
    for c in combates:
        p1, p2 = c["participante1_id"], c["participante2_id"]
        if p2 is None:
            continue
        if c["ganador_id"] is None:
            empates.update((p1, p2))
        else:
            victorias[c["ganador_id"]] += 1
            derrotas[p2 if c["ganador_id"] == p1 else p1] += 1

    mejor: dict[int, int] = {}
    for participante, posicion in _posiciones(participantes, torneos, inscripciones, combates):
        mejor[participante] = min(posicion, mejor.get(participante, posicion))

    filas = []
    for p in participantes:
        disputados = victorias[p["id"]] + empates[p["id"]] + derrotas[p["id"]]
        filas.append({
            **p,
            "torneos_jugados": jugados[p["id"]],
            "torneos_ganados": ganados[p["id"]],
            "combates": disputados,
            "victorias": victorias[p["id"]],
            "empates": empates[p["id"]],
            "derrotas": derrotas[p["id"]],
            "porcentaje_victorias": round(100 * victorias[p["id"]] / disputados, 1) if disputados else None,
            "mejor_posicion": mejor.get(p["id"]),
        })
    return sorted(
        filas,
        key=lambda e: (-e["torneos_ganados"], -e["victorias"], -e["empates"], e["combates"] == 0, e["derrotas"], e["nick"].lower()),
    )


def _posiciones(participantes, torneos, inscripciones, combates):
    """(participant, final position) for every finished tournament. Knockout: the champion is 1st and
    whoever falls in round r of R shares position 2^(R-r)+1 (final 2nd, semifinal 3rd...). Swiss: the
    final standings."""
    nicks = {p["id"]: p["nick"] for p in participantes}
    inscritos, por_torneo = defaultdict(list), defaultdict(list)
    for i in inscripciones:
        inscritos[i["torneo_id"]].append(i["participante_id"])
    for c in combates:
        por_torneo[c["torneo_id"]].append(c)
    for t in torneos:
        if t["estado"] != EstadoTorneo.finalizado.value or len(inscritos[t["id"]]) < 2:
            continue
        if t["formato"] == Formato.suizo.value:
            tabla = clasificacion({i: nicks[i] for i in inscritos[t["id"]]}, por_torneo[t["id"]])
            yield from ((f["participante_id"], f["posicion"]) for f in tabla)
            continue
        rondas = total_rondas(len(inscritos[t["id"]]))
        yield t["ganador_id"], 1
        for c in por_torneo[t["id"]]:
            if c["participante2_id"] is not None:
                perdedor = c["participante2_id"] if c["ganador_id"] == c["participante1_id"] else c["participante1_id"]
                yield perdedor, 2 ** (rondas - c["ronda"]) + 1
