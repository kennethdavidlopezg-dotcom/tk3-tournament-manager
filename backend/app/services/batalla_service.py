"""Mesa de Guerra battles: persistence and permissions around the pure engine in `app.motor`."""

import json
import math
import random
import uuid

from app.database import Db, es_duplicado
from app.models import EstadoCombate, EstadoTorneo
from app.motor import AccionInvalida, acciones_disponibles, aplicar, crear_batalla, desempate, finalizar_por_desconexion, ia, repetir
from app.schemas.auth import Usuario
from app.schemas.batalla import AccionInput
from app.services.errores import Conflicto, NoEncontrado, Prohibido
from app.services.lista_service import ListaService
from app.services.salas import salas, salas_torneos
from app.services.torneo_service import TorneoService
from app.services.unidad_service import miniaturas_en_mesa, para_motor

EVENTOS_RECIENTES = 40
# How long the player whose turn it is may stay disconnected before the rival can claim the win
PLAZO_DESCONEXION = 120


class BatallaService:
    @staticmethod
    def crear_entrenamiento(
        db: Db, usuario: Usuario, lista_id: int, lista_rival_id: int | None, contra_ia: bool = True
    ) -> dict:
        """Practice battle outside tournaments: the user's list against one of their lists (or the same),
        led by the AI or by the user on the same device."""
        listas = [ListaService.obtener(db, i, usuario.id) for i in (lista_id, lista_rival_id or lista_id)]
        batalla_id = _crear(db, listas, [(usuario.id, None), (None if contra_ia else usuario.id, None)], None)
        return BatallaService.vista(db, batalla_id, usuario)

    @staticmethod
    def de_combate(db: Db, combate_id: int, usuario: Usuario) -> dict:
        """The battle of a tournament fight, created the first time one of its players opens it.
        Side 1 is participant 1 with their registered list; a local participant is led by the organizer."""
        existente = db.uno("SELECT id FROM tk3tm_batallas WHERE combate_id = :id", {"id": combate_id})
        if existente:
            return BatallaService.vista(db, existente["id"], usuario)
        combate = db.uno("SELECT * FROM tk3tm_combates WHERE id = :id", {"id": combate_id})
        if combate is None:
            raise NoEncontrado("Combate no encontrado")
        torneo = db.uno("SELECT estado, creador_id FROM tk3tm_torneos WHERE id = :id", {"id": combate["torneo_id"]})
        if torneo["estado"] != EstadoTorneo.en_curso.value:
            raise Conflicto("El torneo no está en curso")
        if combate["participante2_id"] is None:
            raise Conflicto("Un BYE no se disputa")
        if combate["estado"] != EstadoCombate.pendiente.value:
            raise Conflicto("Este combate ya tiene un resultado")
        inscritos = {
            i["participante_id"]: i
            for i in db.todos(
                "SELECT pt.participante_id, pt.lista_id, p.nick, p.usuario_id FROM tk3tm_participante_torneo pt "
                "JOIN tk3tm_participantes p ON p.id = pt.participante_id "
                "WHERE pt.torneo_id = :torneo_id AND pt.participante_id IN :ids",
                {"torneo_id": combate["torneo_id"], "ids": [combate["participante1_id"], combate["participante2_id"]]},
            )
        }
        jugadores = [inscritos[combate["participante1_id"]], inscritos[combate["participante2_id"]]]
        sin_lista = [j["nick"] for j in jugadores if j["lista_id"] is None]
        if sin_lista:
            raise Conflicto(f"Sin lista inscrita ({', '.join(sin_lista)}): este combate se decide con un resultado manual")
        duenos = [j["usuario_id"] or torneo["creador_id"] for j in jugadores]
        if usuario.id not in duenos and usuario.id != torneo["creador_id"]:
            raise Prohibido("No juegas en este combate")
        listas = ListaService.evaluadas(db, [j["lista_id"] for j in jugadores])
        try:
            batalla_id = _crear(
                db,
                [listas[j["lista_id"]] for j in jugadores],
                [(d, j["participante_id"]) for d, j in zip(duenos, jugadores)],
                combate_id,
            )
        except Exception as e:
            # Both players opened it at once: the other request created it
            if not es_duplicado(e):
                raise
            batalla_id = db.uno("SELECT id FROM tk3tm_batallas WHERE combate_id = :id", {"id": combate_id})["id"]
        # The bracket now offers "back to the battle" to both players
        salas_torneos.avisar_cambio(combate["torneo_id"])
        return BatallaService.vista(db, batalla_id, usuario)

    @staticmethod
    def listar(db: Db, usuario: Usuario) -> list[dict]:
        return db.todos(
            "SELECT b.id, b.combate_id, b.estado, b.ronda, b.puntos1, b.puntos2, b.ganador_bando, b.motivo_fin, "
            "b.fecha_actualizacion, MIN(bb.bando) AS mi_bando FROM tk3tm_batallas b "
            "JOIN tk3tm_batalla_bandos bb ON bb.batalla_id = b.id AND bb.usuario_id = :usuario_id "
            "GROUP BY b.id ORDER BY b.fecha_actualizacion DESC LIMIT 50",
            {"usuario_id": usuario.id},
        )

    @staticmethod
    def borrar(db: Db, batalla_id: int, usuario: Usuario) -> None:
        """A training battle is deleted by one of its players or an admin; tournament ones belong to their fight."""
        batalla = _obtener(db, batalla_id)
        if batalla["combate_id"] is not None:
            raise Conflicto("Es una batalla de torneo: se cierra con el combate o borrando el torneo")
        if not usuario.es_admin and not _mis_bandos(_bandos(db, batalla_id), usuario):
            raise Prohibido("Solo sus jugadores pueden borrar esta batalla")
        db.ejecutar("DELETE FROM tk3tm_batallas WHERE id = :id", {"id": batalla_id})

    @staticmethod
    def vista(db: Db, batalla_id: int, usuario: Usuario | None) -> dict:
        """Everything is public in this game (no hidden information): anyone may watch."""
        batalla = _obtener(db, batalla_id)
        bandos = _bandos(db, batalla_id)
        eventos = db.todos(
            "SELECT datos FROM tk3tm_batalla_eventos WHERE batalla_id = :id ORDER BY secuencia DESC LIMIT :n",
            {"id": batalla_id, "n": EVENTOS_RECIENTES},
        )
        return {
            "id": batalla["id"],
            "combate_id": batalla["combate_id"],
            "version": batalla["version"],
            "bandos": bandos,
            "mis_bandos": _mis_bandos(bandos, usuario),
            "estado": json.loads(batalla["estado_json"]),
            "interrumpida": batalla["estado"] == "interrumpida",
            "eventos": [json.loads(e["datos"]) for e in reversed(eventos)],
        }

    @staticmethod
    def repeticion(db: Db, batalla_id: int) -> dict:
        """The whole event log plus one replayed frame per event, deployment first."""
        batalla = _obtener(db, batalla_id)
        eventos = [
            json.loads(e["datos"])
            for e in db.todos(
                "SELECT datos FROM tk3tm_batalla_eventos WHERE batalla_id = :id ORDER BY secuencia", {"id": batalla_id}
            )
        ]
        return {"eventos": eventos, "fotogramas": repetir(json.loads(batalla["estado_json"]), eventos)}

    @staticmethod
    def bandos_de(db: Db, batalla_id: int, usuario: Usuario | None) -> tuple[int, ...]:
        _obtener(db, batalla_id)
        return tuple(_mis_bandos(_bandos(db, batalla_id), usuario))

    @staticmethod
    def reclamar_victoria(db: Db, batalla_id: int, usuario: Usuario) -> dict:
        """Win by disconnection: only online, during the rival's turn, after the rival has been gone a while."""
        batalla = _obtener(db, batalla_id)
        bandos = _bandos(db, batalla_id)
        mis_bandos = _mis_bandos(bandos, usuario)
        if len(mis_bandos) != 1:
            raise Prohibido("Solo un jugador de una batalla online puede reclamar la victoria")
        rival = 3 - mis_bandos[0]
        if next(b["usuario_id"] for b in bandos if b["bando"] == rival) is None:
            raise Conflicto("La IA no se desconecta")
        _exigir_no_interrumpida(batalla)
        estado = json.loads(batalla["estado_json"])
        if estado["estado"] != "en_juego":
            raise Conflicto("La batalla ha terminado")
        if estado["bando_activo"] != rival:
            raise Conflicto("Solo se puede reclamar durante el turno del rival")
        if rival in salas.presentes(batalla_id):
            raise Conflicto("Tu rival sigue conectado")
        ausente = salas.segundos_ausente(batalla_id, rival)
        if ausente < PLAZO_DESCONEXION:
            raise Conflicto(
                f"Tu rival puede volver: espera {math.ceil(PLAZO_DESCONEXION - ausente)} s antes de reclamar la victoria"
            )
        nuevo, eventos = finalizar_por_desconexion(estado, rival)
        _guardar(db, batalla, nuevo, eventos, [usuario.id] * len(eventos), str(uuid.uuid4()))
        return BatallaService.vista(db, batalla_id, usuario)

    @staticmethod
    def acciones(db: Db, batalla_id: int, unidad: str) -> dict:
        estado = json.loads(_obtener(db, batalla_id)["estado_json"])
        try:
            return acciones_disponibles(estado, unidad)
        except AccionInvalida as e:
            raise NoEncontrado(str(e))

    @staticmethod
    def actuar(db: Db, batalla_id: int, usuario: Usuario, accion: AccionInput) -> dict:
        """Apply one player action. A repeated `accion_id` is a no-op; a stale `version` is a conflict."""
        if db.uno(
            "SELECT id FROM tk3tm_batalla_eventos WHERE batalla_id = :id AND accion_id = :accion_id",
            {"id": batalla_id, "accion_id": accion.accion_id},
        ):
            return BatallaService.vista(db, batalla_id, usuario)
        batalla = _obtener(db, batalla_id)
        mis_bandos = _mis_bandos(_bandos(db, batalla_id), usuario)
        if not mis_bandos:
            raise Prohibido("No juegas en esta batalla")
        _exigir_no_interrumpida(batalla)
        if accion.version != batalla["version"]:
            raise Conflicto("La batalla ha cambiado; se ha recargado el estado")
        estado = json.loads(batalla["estado_json"])
        # Whoever controls both sides (hot seat) acts, and surrenders, with the side whose turn it is
        bando = estado["bando_activo"] if estado["bando_activo"] in mis_bandos else mis_bandos[0]
        try:
            nuevo, eventos = aplicar(estado, bando, accion.model_dump(exclude={"accion_id", "version"}, exclude_none=True))
        except AccionInvalida as e:
            raise ValueError(str(e))
        autores = [usuario.id] * len(eventos)
        # The AI answers at once: its whole turn is stored with the player's action
        bandos_ia = {b["bando"] for b in _bandos(db, batalla_id) if b["usuario_id"] is None}
        while nuevo["estado"] == "en_juego" and nuevo["bando_activo"] in bandos_ia:
            nuevo, turno_ia = ia.jugar_turno(nuevo)
            eventos += turno_ia
            autores += [None] * len(turno_ia)
        _guardar(db, batalla, nuevo, eventos, autores, accion.accion_id)
        return BatallaService.vista(db, batalla_id, usuario)


def _crear(db: Db, listas: list[dict], bandos: list[tuple[str | None, int | None]], combate_id: int | None) -> int:
    """Store a new battle; `bandos` = (controlling user or None for the AI, participant) per side."""
    ejercitos = [_ejercito(db, l) for l in listas]
    semilla = random.SystemRandom().randrange(2**53)
    estado = crear_batalla(semilla, *ejercitos)
    batalla = db.uno(
        "INSERT INTO tk3tm_batallas (combate_id, semilla, estado_json) VALUES (:combate_id, :semilla, :estado) RETURNING id",
        {"combate_id": combate_id, "semilla": semilla, "estado": json.dumps(estado)},
    )
    db.ejecutar(
        "INSERT INTO tk3tm_batalla_bandos (batalla_id, bando, usuario_id, participante_id, lista_id) "
        "VALUES (:batalla_id, :bando, :usuario_id, :participante_id, :lista_id)",
        [
            {"batalla_id": batalla["id"], "bando": b, "usuario_id": dueno, "participante_id": participante, "lista_id": l["id"]}
            for b, l, (dueno, participante) in zip((1, 2), listas, bandos)
        ],
    )
    db.ejecutar(
        "INSERT INTO tk3tm_batalla_unidades (batalla_id, clave, bando, unidad_id, nombre, perfil) "
        "VALUES (:batalla_id, :clave, :bando, :unidad_id, :nombre, :perfil)",
        [
            {
                "batalla_id": batalla["id"],
                "clave": u["id"],
                "bando": u["bando"],
                "unidad_id": u["unidad_id"],
                "nombre": u["nombre"],
                "perfil": json.dumps({k: u[k] for k in _PERFIL}),
            }
            for u in estado["unidades"]
        ],
    )
    return batalla["id"]


_PERFIL = ("movimiento", "resistencia", "salvacion", "invulnerable", "heridas", "miniaturas", "control", "armas")


def _ejercito(db: Db, lista: dict) -> list[dict]:
    if not lista["unidades"]:
        raise ValueError(f"La lista {lista['nombre']} no tiene unidades")
    catalogo = {
        u["id"]: u
        for u in db.todos(
            "SELECT * FROM tk3tm_unidades WHERE id IN :ids", {"ids": [e["unidad_id"] for e in lista["unidades"]]}
        )
    }
    ejercito = []
    for entrada in lista["unidades"]:
        unidad = catalogo[entrada["unidad_id"]]
        tamanos = json.loads(unidad["tamanos"])
        miniaturas = miniaturas_en_mesa(tamanos, entrada["tamano"]) if entrada["tamano"] < len(tamanos) else 1
        perfil = para_motor(unidad, miniaturas)
        ejercito += [{**perfil, "unidad_id": entrada["unidad_id"]} for _ in range(entrada["cantidad"])]
    return ejercito


def _guardar(
    db: Db, batalla: dict, estado: dict, eventos: list[dict], autores: list[str | None], accion_id: str
) -> None:
    """The unique event sequence is the lock: of two concurrent actions only one inserts its events."""
    try:
        db.ejecutar(
            "INSERT INTO tk3tm_batalla_eventos (batalla_id, secuencia, tipo, bando, usuario_id, accion_id, datos) "
            "VALUES (:batalla_id, :secuencia, :tipo, :bando, :usuario_id, :accion_id, :datos)",
            [
                {
                    "batalla_id": batalla["id"],
                    "secuencia": e["secuencia"],
                    "tipo": e["tipo"],
                    "bando": e["bando"],
                    "usuario_id": autor,
                    # Only the first event carries the client's key
                    "accion_id": accion_id if i == 0 else None,
                    "datos": json.dumps(e),
                }
                for i, (e, autor) in enumerate(zip(eventos, autores))
            ],
        )
    except Exception as e:
        if es_duplicado(e):
            raise Conflicto("La batalla ha cambiado; se ha recargado el estado")
        raise
    guardada = db.ejecutar(
        "UPDATE tk3tm_batallas SET estado_json = :estado, version = version + 1, ronda = :ronda, "
        "bando_activo = :bando_activo, puntos1 = :puntos1, puntos2 = :puntos2, ganador_bando = :ganador, "
        "motivo_fin = :motivo, estado = :fase WHERE id = :id AND version = :version",
        {
            "id": batalla["id"],
            "version": batalla["version"],
            "estado": json.dumps(estado),
            "ronda": estado["ronda"],
            "bando_activo": estado["bando_activo"],
            "puntos1": estado["puntos"][0],
            "puntos2": estado["puntos"][1],
            "ganador": estado["ganador"],
            "motivo": estado["motivo_fin"],
            "fase": estado["estado"],
        },
    )
    if guardada and estado["estado"] == "finalizada" and batalla["combate_id"]:
        _cerrar_combate(db, batalla, estado, autores[-1])
    salas.avisar(batalla["id"], batalla["version"] + 1)


def _cerrar_combate(db: Db, batalla: dict, estado: dict, autor: str | None) -> None:
    """The server's result goes to the tournament fight. A knockout needs a winner, so a draw is broken
    (`desempate`); the swiss system keeps it. A win by disconnection is only reported: the rival or the organizer confirms it."""
    participantes = {b["bando"]: b["participante_id"] for b in _bandos(db, batalla["id"])}
    combate = db.uno(
        "SELECT c.*, t.formato FROM tk3tm_combates c JOIN tk3tm_torneos t ON t.id = c.torneo_id WHERE c.id = :id",
        {"id": batalla["combate_id"]},
    )
    empate_valido = estado["ganador"] is None and combate["formato"] == "suizo"
    ganador = None if empate_valido else participantes[estado["ganador"] or desempate(estado)]
    motivo = estado["motivo_fin"]
    detalles = {
        "puntos_batalla1": estado["puntos"][0],
        "puntos_batalla2": estado["puntos"][1],
        "notas": f"Mesa de Guerra, batalla {batalla['id']}: {_MOTIVOS[motivo]}"
        + ("; empate a PV, decidido por desempate" if estado["ganador"] is None and not empate_valido else ""),
        "reportado_por": autor if motivo == "desconexion" else None,
    }
    try:
        if motivo == "desconexion":
            TorneoService.reportar_resultado(db, combate, ganador, detalles)
        else:
            TorneoService.resolver_combate(db, combate, ganador, detalles)
    except Conflicto:
        # The organizer already decided this fight by hand
        return
    salas_torneos.avisar_cambio(combate["torneo_id"])


_MOTIVOS = {
    "rondas": "cinco rondas",
    "aniquilacion": "aniquilación",
    "abandono": "rendición",
    "desconexion": "desconexión del rival",
}


def _exigir_no_interrumpida(batalla: dict) -> None:
    if batalla["estado"] == "interrumpida":
        raise Conflicto("El organizador ha decidido este combate: la batalla ya no se juega")


def _obtener(db: Db, batalla_id: int) -> dict:
    batalla = db.uno("SELECT * FROM tk3tm_batallas WHERE id = :id", {"id": batalla_id})
    if batalla is None:
        raise NoEncontrado("Batalla no encontrada")
    return batalla


def _bandos(db: Db, batalla_id: int) -> list[dict]:
    return db.todos(
        "SELECT bb.bando, bb.usuario_id, bb.participante_id, p.nick, l.nombre AS lista_nombre, l.faccion "
        "FROM tk3tm_batalla_bandos bb LEFT JOIN tk3tm_participantes p ON p.id = bb.participante_id "
        "LEFT JOIN tk3tm_listas l ON l.id = bb.lista_id WHERE bb.batalla_id = :id ORDER BY bb.bando",
        {"id": batalla_id},
    )


def _mis_bandos(bandos: list[dict], usuario: Usuario | None) -> list[int]:
    return [b["bando"] for b in bandos if usuario is not None and b["usuario_id"] == usuario.id]
