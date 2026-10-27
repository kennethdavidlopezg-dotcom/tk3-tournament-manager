from collections import Counter

from app.database import Db, es_duplicado
from app.models import EstadoCombate, EstadoTorneo, ModoJuego
from app.schemas.torneo import TorneoCreate
from app.services.bracket import generar_primera_ronda, siguiente_ronda, total_rondas
from app.services.errores import Conflicto, NoEncontrado, Prohibido

INSERTAR_COMBATE = (
    "INSERT INTO tk3tm_combates (torneo_id, ronda, posicion, participante1_id, participante2_id, ganador_id, estado) "
    "VALUES (:torneo_id, :ronda, :posicion, :participante1_id, :participante2_id, :ganador_id, :estado)"
)


class TorneoService:
    @staticmethod
    def crear_torneo(db: Db, datos: TorneoCreate, creador_id: str) -> dict:
        ids = datos.participante_ids
        if len(set(ids)) != len(ids):
            raise ValueError("Hay participantes repetidos en la selección")

        encontrados = db.todos("SELECT id, nick, activo FROM tk3tm_participantes WHERE id IN :ids", {"ids": ids})
        faltan = set(ids) - {p["id"] for p in encontrados}
        if faltan:
            raise ValueError(f"No existen los participantes con id: {sorted(faltan)}")
        inactivos = [p["nick"] for p in encontrados if not p["activo"]]
        if inactivos:
            raise ValueError(f"Solo se pueden inscribir participantes activos. Inactivos: {', '.join(inactivos)}")

        torneo = db.uno(
            "INSERT INTO tk3tm_torneos (nombre, modo_juego, creador_id) VALUES (:nombre, :modo_juego, :creador_id) "
            "RETURNING id",
            {"nombre": datos.nombre, "modo_juego": datos.modo_juego.value, "creador_id": creador_id},
        )
        try:
            db.ejecutar(
                "INSERT INTO tk3tm_participante_torneo (torneo_id, participante_id) VALUES (:torneo_id, :participante_id)",
                [{"torneo_id": torneo["id"], "participante_id": i} for i in ids],
            )
        except Exception:
            # Each statement commits on its own: undo the tournament so no empty one is left behind
            db.ejecutar("DELETE FROM tk3tm_torneos WHERE id = :id", {"id": torneo["id"]})
            raise
        return TorneoService.obtener_detalle(db, torneo["id"])

    @staticmethod
    def listar_torneos(db: Db) -> list[dict]:
        torneos = db.todos("SELECT * FROM tk3tm_torneos ORDER BY fecha_creacion DESC")
        inscritos = Counter(i["torneo_id"] for i in db.todos("SELECT torneo_id FROM tk3tm_participante_torneo"))
        con_cuadro = {
            c["torneo_id"] for c in db.todos("SELECT torneo_id FROM tk3tm_combates WHERE ronda = 1 AND posicion = 1")
        }
        ganador_ids = [t["ganador_id"] for t in torneos if t["ganador_id"]]
        nicks = {}
        if ganador_ids:
            nicks = {
                p["id"]: p["nick"]
                for p in db.todos("SELECT id, nick FROM tk3tm_participantes WHERE id IN :ids", {"ids": ganador_ids})
            }
        return [
            _resumen(t, inscritos[t["id"]], t["id"] in con_cuadro, nicks.get(t["ganador_id"]))
            for t in torneos
        ]

    @staticmethod
    def obtener_detalle(db: Db, torneo_id: int) -> dict:
        torneo = _obtener_torneo(db, torneo_id)
        inscritos = db.todos(
            "SELECT p.id, p.nick, p.logo, p.activo, p.usuario_id FROM tk3tm_participante_torneo pt "
            "JOIN tk3tm_participantes p ON p.id = pt.participante_id WHERE pt.torneo_id = :torneo_id",
            {"torneo_id": torneo_id},
        )
        participantes = sorted(inscritos, key=lambda p: p["nick"].lower())
        combates = db.todos(
            "SELECT * FROM tk3tm_combates WHERE torneo_id = :torneo_id ORDER BY ronda, posicion",
            {"torneo_id": torneo_id},
        )
        nicks = {p["id"]: p["nick"] for p in participantes}
        partidas = {}
        if combates:
            partidas = {
                p["combate_id"]: p["id"]
                for p in db.todos(
                    "SELECT id, combate_id FROM tk3tm_partidas WHERE combate_id IN :ids",
                    {"ids": [c["id"] for c in combates]},
                )
            }
        return {
            **_resumen(torneo, len(participantes), bool(combates), nicks.get(torneo["ganador_id"])),
            "participantes": participantes,
            "combates": [{**_combate(c), "partida_id": partidas.get(c["id"])} for c in combates],
            "total_rondas": total_rondas(len(participantes)) if len(participantes) >= 2 else 0,
            "ronda_actual": combates[-1]["ronda"] if combates else None,
        }

    @staticmethod
    def generar_cuadro(db: Db, torneo_id: int, usuario_id: str) -> dict:
        torneo = _obtener_torneo(db, torneo_id)
        _exigir_creador(torneo, usuario_id)
        if torneo["estado"] == EstadoTorneo.finalizado.value:
            raise Conflicto("El torneo está finalizado")
        if db.uno("SELECT id FROM tk3tm_combates WHERE torneo_id = :torneo_id LIMIT 1", {"torneo_id": torneo_id}):
            raise Conflicto("El cuadro de este torneo ya está generado")

        ids = [
            i["participante_id"]
            for i in db.todos(
                "SELECT participante_id FROM tk3tm_participante_torneo WHERE torneo_id = :torneo_id",
                {"torneo_id": torneo_id},
            )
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
            db.ejecutar(INSERTAR_COMBATE, filas)
        except Exception as e:
            if es_duplicado(e):
                raise Conflicto("El cuadro de este torneo ya está generado")
            raise
        _avanzar_si_ronda_completa(db, torneo_id, 1)
        return TorneoService.obtener_detalle(db, torneo_id)

    @staticmethod
    def registrar_resultado(db: Db, combate_id: int, ganador_id: int, usuario_id: str) -> dict:
        combate = db.uno("SELECT * FROM tk3tm_combates WHERE id = :id", {"id": combate_id})
        if combate is None:
            raise NoEncontrado("Combate no encontrado")

        torneo = _obtener_torneo(db, combate["torneo_id"])
        _exigir_creador(torneo, usuario_id)
        if torneo["modo_juego"] == ModoJuego.cartas.value:
            raise Conflicto("En modo cartas el ganador se decide jugando la partida")
        TorneoService.resolver_combate(db, combate, ganador_id)
        return TorneoService.obtener_detalle(db, combate["torneo_id"])

    @staticmethod
    def resolver_combate(db: Db, combate: dict, ganador_id: int) -> None:
        """Record the winner and advance the bracket; shared by manual results and card games."""
        torneo = _obtener_torneo(db, combate["torneo_id"])
        if torneo["estado"] == EstadoTorneo.finalizado.value:
            raise Conflicto("El torneo está finalizado y no admite cambios")
        if combate["estado"] == EstadoCombate.finalizado.value:
            raise Conflicto("Este combate ya tiene ganador")
        if ganador_id not in (combate["participante1_id"], combate["participante2_id"]):
            raise ValueError("El ganador debe ser uno de los dos participantes del combate")

        # Conditional update: if another request resolved it first, nothing is updated
        actualizado = db.ejecutar(
            "UPDATE tk3tm_combates SET ganador_id = :ganador_id, estado = :finalizado "
            "WHERE id = :id AND estado = :pendiente",
            {
                "ganador_id": ganador_id,
                "finalizado": EstadoCombate.finalizado.value,
                "id": combate["id"],
                "pendiente": EstadoCombate.pendiente.value,
            },
        )
        if not actualizado:
            raise Conflicto("Este combate ya tiene ganador")

        _avanzar_si_ronda_completa(db, combate["torneo_id"], combate["ronda"])


def _avanzar_si_ronda_completa(db: Db, torneo_id: int, ronda: int) -> None:
    """When every fight of `ronda` has a winner: create the next round, or close the tournament after the final."""
    combates = db.todos(
        "SELECT posicion, ganador_id, estado FROM tk3tm_combates WHERE torneo_id = :torneo_id AND ronda = :ronda "
        "ORDER BY posicion",
        {"torneo_id": torneo_id, "ronda": ronda},
    )
    if any(c["estado"] != EstadoCombate.finalizado.value for c in combates):
        return

    ganadores = [c["ganador_id"] for c in combates]
    if len(ganadores) == 1:
        db.ejecutar(
            "UPDATE tk3tm_torneos SET estado = :estado, ganador_id = :ganador_id WHERE id = :id",
            {"estado": EstadoTorneo.finalizado.value, "ganador_id": ganadores[0], "id": torneo_id},
        )
        return

    filas = [
        {
            "torneo_id": torneo_id,
            "ronda": ronda + 1,
            "posicion": posicion,
            "participante1_id": p1,
            "participante2_id": p2,
            "ganador_id": None,
            "estado": EstadoCombate.pendiente.value,
        }
        for posicion, (p1, p2) in enumerate(siguiente_ronda(ganadores), start=1)
    ]
    try:
        db.ejecutar(INSERTAR_COMBATE, filas)
    except Exception as e:
        # The unique (torneo_id, ronda, posicion) constraint stops a round from being created twice
        if not es_duplicado(e):
            raise


def _obtener_torneo(db: Db, torneo_id: int) -> dict:
    torneo = db.uno("SELECT * FROM tk3tm_torneos WHERE id = :id", {"id": torneo_id})
    if torneo is None:
        raise NoEncontrado("Torneo no encontrado")
    return torneo


def _exigir_creador(torneo: dict, usuario_id: str) -> None:
    if torneo["creador_id"] != usuario_id:
        raise Prohibido("Solo el creador del torneo puede hacerlo")


def _resumen(torneo: dict, num_participantes: int, cuadro_generado: bool, ganador_nick: str | None) -> dict:
    return {
        **torneo,
        "ganador_nick": ganador_nick,
        "num_participantes": num_participantes,
        "cuadro_generado": cuadro_generado,
    }


def _combate(combate: dict) -> dict:
    return {**combate, "es_bye": combate["ronda"] == 1 and combate["participante2_id"] is None}
