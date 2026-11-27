import random
from collections import Counter

from app.database import Db, es_duplicado
from app.models import EstadoCombate, EstadoTorneo, Formato
from app.schemas.auth import Usuario
from app.schemas.torneo import ResultadoCreate, TorneoCreate
from app.services import cache_batallas
from app.services.bracket import generar_primera_ronda, siguiente_ronda, total_rondas
from app.services.errores import Conflicto, NoEncontrado, Prohibido
from app.services.lista_service import ListaService
from app.services.permisos import lados_controlados
from app.services.salas import salas
from app.services.suizo import clasificacion, emparejar, rondas_maximas, rondas_por_defecto

INSERTAR_COMBATE = (
    "INSERT INTO tk3tm_combates (torneo_id, ronda, posicion, participante1_id, participante2_id, ganador_id, estado) "
    "VALUES (:torneo_id, :ronda, :posicion, :participante1_id, :participante2_id, :ganador_id, :estado)"
)
DESCALIFICADO = "Descalificado: jugador eliminado"
CAMPOS_TORNEO = ("nombre", "descripcion", "formato", "edicion", "limite_puntos", "max_jugadores", "num_rondas", "fecha_inicio")


class TorneoService:
    @staticmethod
    def crear_torneo(db: Db, datos: TorneoCreate, creador_id: str) -> dict:
        ids = datos.participante_ids
        if len(set(ids)) != len(ids):
            raise ValueError("Hay participantes repetidos en la selección")
        if datos.max_jugadores is not None and len(ids) > datos.max_jugadores:
            raise ValueError(f"Has inscrito {len(ids)} jugadores y el máximo es {datos.max_jugadores}")

        encontrados = []
        if ids:
            encontrados = db.todos(
                "SELECT id, nick, activo, usuario_id FROM tk3tm_participantes WHERE id IN :ids", {"ids": ids}
            )
            faltan = set(ids) - {p["id"] for p in encontrados}
            if faltan:
                raise ValueError(f"No existen los participantes con id: {sorted(faltan)}")
            inactivos = [p["nick"] for p in encontrados if not p["activo"]]
            if inactivos:
                raise ValueError(f"Solo se pueden inscribir participantes activos. Inactivos: {', '.join(inactivos)}")

        if datos.num_rondas is not None and datos.formato != Formato.suizo:
            raise ValueError("El número de rondas solo se elige en el sistema suizo")
        valores = datos.model_dump(include=set(CAMPOS_TORNEO))
        valores["formato"] = datos.formato.value
        torneo = db.uno(
            f"INSERT INTO tk3tm_torneos ({', '.join(CAMPOS_TORNEO)}, creador_id) "
            f"VALUES ({', '.join(':' + c for c in CAMPOS_TORNEO)}, :creador_id) RETURNING id",
            {**valores, "creador_id": creador_id},
        )
        try:
            db.ejecutar(
                "INSERT INTO tk3tm_participante_torneo (torneo_id, participante_id, lista_id) "
                "VALUES (:torneo_id, :participante_id, :lista_id)",
                [
                    {
                        "torneo_id": torneo["id"],
                        "participante_id": p["id"],
                        "lista_id": ListaService.predefinida(db, p["usuario_id"], datos.limite_puntos)
                        if p["usuario_id"]
                        else None,
                    }
                    for p in encontrados
                ],
            )
        except Exception:
            # Each statement commits on its own: undo the tournament so no empty one is left behind
            db.ejecutar("DELETE FROM tk3tm_torneos WHERE id = :id", {"id": torneo["id"]})
            raise
        return TorneoService.obtener_detalle(db, torneo["id"])

    @staticmethod
    def borrar_torneo(db: Db, torneo_id: int, usuario: Usuario) -> None:
        """Its creator or an admin deletes a tournament in any state; registrations, fights and battles cascade."""
        torneo = _obtener_torneo(db, torneo_id)
        if not usuario.es_admin:
            _exigir_creador(torneo, usuario.id)
        db.ejecutar("DELETE FROM tk3tm_torneos WHERE id = :id", {"id": torneo_id})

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
            "SELECT p.id, p.nick, p.logo, p.activo, p.eliminado, p.usuario_id, pt.lista_id FROM tk3tm_participante_torneo pt "
            "JOIN tk3tm_participantes p ON p.id = pt.participante_id WHERE pt.torneo_id = :torneo_id",
            {"torneo_id": torneo_id},
        )
        listas = ListaService.evaluadas(db, [i["lista_id"] for i in inscritos if i["lista_id"]])
        participantes = sorted(
            (
                {
                    **i,
                    "lista_nombre": listas[i["lista_id"]]["nombre"] if i["lista_id"] else None,
                    "faccion": listas[i["lista_id"]]["faccion"] if i["lista_id"] else None,
                    "lista_puntos": listas[i["lista_id"]]["puntos"] if i["lista_id"] else None,
                }
                for i in inscritos
            ),
            key=lambda p: p["nick"].lower(),
        )
        combates = db.todos(
            "SELECT * FROM tk3tm_combates WHERE torneo_id = :torneo_id ORDER BY ronda, posicion",
            {"torneo_id": torneo_id},
        )
        nicks = {p["id"]: p["nick"] for p in participantes}
        batallas = {}
        if combates:
            batallas = {
                b["combate_id"]: b["id"]
                for b in db.todos(
                    "SELECT id, combate_id FROM tk3tm_batallas WHERE combate_id IN :ids",
                    {"ids": [c["id"] for c in combates]},
                )
            }
        return {
            **_resumen(torneo, len(participantes), bool(combates), nicks.get(torneo["ganador_id"])),
            "participantes": participantes,
            "combates": [{**_combate(c), "batalla_id": batallas.get(c["id"])} for c in combates],
            "total_rondas": _total_rondas(torneo, len(participantes)),
            "ronda_actual": combates[-1]["ronda"] if combates else None,
            "clasificacion": _clasificacion(torneo, nicks, combates),
        }

    @staticmethod
    def inscribirse(db: Db, torneo_id: int, usuario: Usuario, lista_id: int) -> dict:
        """The user's own player joins with one of their lists, while registration is open."""
        torneo = _obtener_torneo(db, torneo_id)
        if torneo["estado"] != EstadoTorneo.inscripcion.value:
            raise Conflicto("Las inscripciones de este torneo están cerradas")
        if usuario.participante_id is None:
            raise ValueError("Tu cuenta no tiene un jugador asociado")
        if torneo["max_jugadores"] is not None:
            inscritos = db.uno(
                "SELECT COUNT(*) AS n FROM tk3tm_participante_torneo WHERE torneo_id = :id", {"id": torneo_id}
            )["n"]
            if inscritos >= torneo["max_jugadores"]:
                raise Conflicto("El torneo está completo")
        lista = ListaService.obtener(db, lista_id, usuario.id)
        if not lista["es_valida"]:
            raise ValueError(f"La lista no es válida: {'. '.join(lista['errores'])}")
        if lista["edicion"] != torneo["edicion"]:
            raise ValueError(f"El torneo es de la edición {torneo['edicion']} y la lista de la {lista['edicion']}")
        if lista["puntos"] > torneo["limite_puntos"]:
            raise ValueError(f"La lista suma {lista['puntos']} puntos y el torneo admite {torneo['limite_puntos']}")
        try:
            db.ejecutar(
                "INSERT INTO tk3tm_participante_torneo (torneo_id, participante_id, lista_id) "
                "VALUES (:torneo_id, :participante_id, :lista_id)",
                {"torneo_id": torneo_id, "participante_id": usuario.participante_id, "lista_id": lista_id},
            )
        except Exception as e:
            if es_duplicado(e):
                raise Conflicto("Ya estás inscrito en este torneo")
            raise
        return TorneoService.obtener_detalle(db, torneo_id)

    @staticmethod
    def retirarse(db: Db, torneo_id: int, usuario: Usuario) -> dict:
        torneo = _obtener_torneo(db, torneo_id)
        if torneo["estado"] != EstadoTorneo.inscripcion.value:
            raise Conflicto("Las inscripciones de este torneo están cerradas")
        if not db.ejecutar(
            "DELETE FROM tk3tm_participante_torneo WHERE torneo_id = :torneo_id AND participante_id = :participante_id",
            {"torneo_id": torneo_id, "participante_id": usuario.participante_id},
        ):
            raise NoEncontrado("No estás inscrito en este torneo")
        return TorneoService.obtener_detalle(db, torneo_id)

    @staticmethod
    def generar_cuadro(db: Db, torneo_id: int, usuario: Usuario) -> dict:
        """Close registration and draw the first round. The organizer can do it at any time; once every
        seat is taken, any registered player can too, since there is nobody left to wait for."""
        torneo = _obtener_torneo(db, torneo_id)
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
        if torneo["creador_id"] != usuario.id:
            completo = torneo["max_jugadores"] is not None and len(ids) >= torneo["max_jugadores"]
            if not (completo and usuario.participante_id in ids):
                raise Prohibido("Hasta que se llenen las plazas, solo el organizador puede empezar el torneo")
        if len(ids) < 2:
            raise Conflicto("Hacen falta al menos 2 inscritos para generar el cuadro")
        if torneo["formato"] == Formato.suizo.value:
            rondas = min(torneo["num_rondas"] or rondas_por_defecto(len(ids)), rondas_maximas(len(ids)))
            db.ejecutar("UPDATE tk3tm_torneos SET num_rondas = :n WHERE id = :id", {"n": rondas, "id": torneo_id})
            random.shuffle(ids)
            primera = emparejar(ids, [])
        else:
            primera = generar_primera_ronda(ids)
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
            for posicion, (p1, p2) in enumerate(primera, start=1)
        ]
        try:
            db.ejecutar(INSERTAR_COMBATE, filas)
        except Exception as e:
            if es_duplicado(e):
                raise Conflicto("El cuadro de este torneo ya está generado")
            raise
        db.ejecutar(
            "UPDATE tk3tm_torneos SET estado = :en_curso WHERE id = :id",
            {"en_curso": EstadoTorneo.en_curso.value, "id": torneo_id},
        )
        _avanzar_si_ronda_completa(db, torneo_id, 1)
        return TorneoService.obtener_detalle(db, torneo_id)

    @staticmethod
    def registrar_resultado(db: Db, combate_id: int, resultado: ResultadoCreate, usuario_id: str) -> dict:
        """The organizer records or corrects a result: it is confirmed at once."""
        combate = _obtener_combate(db, combate_id)
        torneo = _obtener_torneo(db, combate["torneo_id"])
        _exigir_creador(torneo, usuario_id)
        TorneoService.resolver_combate(db, combate, resultado.ganador_id, _detalles(resultado, usuario_id))
        # The organizer's word ends a battle still being played for this fight
        _interrumpir_batalla(db, combate_id)
        return TorneoService.obtener_detalle(db, combate["torneo_id"])

    @staticmethod
    def descalificar(db: Db, participante_id: int) -> None:
        """A removed player loses every open fight of the tournaments in progress; later rounds that
        still pair them are decided on creation (see _crear_ronda)."""
        abiertos = db.todos(
            "SELECT c.* FROM tk3tm_combates c JOIN tk3tm_torneos t ON t.id = c.torneo_id "
            "WHERE t.estado = :en_curso AND c.estado IN (:pendiente, :reportado) "
            "AND :id IN (c.participante1_id, c.participante2_id) ORDER BY c.ronda, c.posicion",
            {
                "id": participante_id,
                "en_curso": EstadoTorneo.en_curso.value,
                "pendiente": EstadoCombate.pendiente.value,
                "reportado": EstadoCombate.reportado.value,
            },
        )
        for combate in abiertos:
            rival = combate["participante2_id" if combate["participante1_id"] == participante_id else "participante1_id"]
            detalles = {"puntos_batalla1": None, "puntos_batalla2": None, "notas": DESCALIFICADO, "reportado_por": None}
            try:
                TorneoService.resolver_combate(db, combate, rival, detalles)
            except Conflicto:  # Resolved by someone else meanwhile
                continue
            _interrumpir_batalla(db, combate["id"])

    @staticmethod
    def reportar(db: Db, combate_id: int, resultado: ResultadoCreate, usuario_id: str) -> dict:
        """A player of the fight gives the result; the rival or the organizer confirms it."""
        combate = _obtener_combate(db, combate_id)
        torneo = _obtener_torneo(db, combate["torneo_id"])
        if torneo["creador_id"] == usuario_id:
            return TorneoService.registrar_resultado(db, combate_id, resultado, usuario_id)
        _exigir_disputable(torneo, combate, resultado.ganador_id)
        if not _lados(db, torneo, combate, usuario_id):
            raise Prohibido("No juegas en este combate")
        if db.uno(
            "SELECT id FROM tk3tm_batallas WHERE combate_id = :id AND estado = 'en_juego'", {"id": combate_id}
        ):
            raise Conflicto("Este combate se está jugando en la Mesa de Guerra: el resultado sale de la batalla")
        TorneoService.reportar_resultado(db, combate, resultado.ganador_id, _detalles(resultado, usuario_id))
        return TorneoService.obtener_detalle(db, combate["torneo_id"])

    @staticmethod
    def reportar_resultado(db: Db, combate: dict, ganador_id: int, detalles: dict) -> None:
        """Leave a result waiting for confirmation; shared by player reports and battles won by disconnection."""
        if combate["estado"] != EstadoCombate.pendiente.value:
            raise Conflicto("Ya hay un resultado reportado: confírmalo o recházalo")
        if not db.ejecutar(
            "UPDATE tk3tm_combates SET estado = :reportado, ganador_id = :ganador_id, puntos_batalla1 = :puntos_batalla1, "
            "puntos_batalla2 = :puntos_batalla2, notas = :notas, reportado_por = :reportado_por "
            "WHERE id = :id AND estado = :pendiente",
            {
                **detalles,
                "ganador_id": ganador_id,
                "reportado": EstadoCombate.reportado.value,
                "pendiente": EstadoCombate.pendiente.value,
                "id": combate["id"],
            },
        ):
            raise Conflicto("Ya hay un resultado reportado: confírmalo o recházalo")

    @staticmethod
    def confirmar(db: Db, combate_id: int, usuario_id: str) -> dict:
        combate, torneo = _reportado_revisable(db, combate_id, usuario_id)
        # Same checks as a direct result, then the bracket advances
        _exigir_disputable(torneo, combate, combate["ganador_id"])
        if not db.ejecutar(
            "UPDATE tk3tm_combates SET estado = :finalizado WHERE id = :id AND estado = :reportado",
            {"finalizado": EstadoCombate.finalizado.value, "reportado": EstadoCombate.reportado.value, "id": combate_id},
        ):
            raise Conflicto("El resultado ya no está pendiente de confirmar")
        _avanzar_si_ronda_completa(db, combate["torneo_id"], combate["ronda"])
        return TorneoService.obtener_detalle(db, combate["torneo_id"])

    @staticmethod
    def rechazar(db: Db, combate_id: int, usuario_id: str) -> dict:
        """Discard a reported result: the fight is pending again."""
        combate, _ = _reportado_revisable(db, combate_id, usuario_id)
        if not db.ejecutar(
            "UPDATE tk3tm_combates SET estado = :pendiente, ganador_id = NULL, puntos_batalla1 = NULL, "
            "puntos_batalla2 = NULL, notas = NULL, reportado_por = NULL WHERE id = :id AND estado = :reportado",
            {"pendiente": EstadoCombate.pendiente.value, "reportado": EstadoCombate.reportado.value, "id": combate_id},
        ):
            raise Conflicto("El resultado ya no está pendiente de confirmar")
        return TorneoService.obtener_detalle(db, combate["torneo_id"])

    @staticmethod
    def resolver_combate(db: Db, combate: dict, ganador_id: int, detalles: dict | None = None) -> None:
        """Record the confirmed winner and advance the bracket; shared by manual results and card games."""
        torneo = _obtener_torneo(db, combate["torneo_id"])
        _exigir_disputable(torneo, combate, ganador_id)
        if combate["estado"] == EstadoCombate.finalizado.value:
            raise Conflicto("Este combate ya tiene ganador")
        detalles = detalles or {"puntos_batalla1": None, "puntos_batalla2": None, "notas": None, "reportado_por": None}

        # Conditional update: if another request resolved it first, nothing is updated
        actualizado = db.ejecutar(
            "UPDATE tk3tm_combates SET ganador_id = :ganador_id, estado = :finalizado, puntos_batalla1 = :puntos_batalla1, "
            "puntos_batalla2 = :puntos_batalla2, notas = :notas, reportado_por = :reportado_por "
            "WHERE id = :id AND estado IN (:pendiente, :reportado)",
            {
                **detalles,
                "ganador_id": ganador_id,
                "finalizado": EstadoCombate.finalizado.value,
                "id": combate["id"],
                "pendiente": EstadoCombate.pendiente.value,
                "reportado": EstadoCombate.reportado.value,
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
    torneo = _obtener_torneo(db, torneo_id)
    if torneo["formato"] == Formato.suizo.value:
        _avanzar_suizo(db, torneo, ronda)
        return

    ganadores = [c["ganador_id"] for c in combates]
    if len(ganadores) == 1:
        db.ejecutar(
            "UPDATE tk3tm_torneos SET estado = :estado, ganador_id = :ganador_id WHERE id = :id",
            {"estado": EstadoTorneo.finalizado.value, "ganador_id": ganadores[0], "id": torneo_id},
        )
        return

    _crear_ronda(db, torneo_id, ronda + 1, siguiente_ronda(ganadores))
    # Fights against a removed player are decided on creation and may complete the round
    _avanzar_si_ronda_completa(db, torneo_id, ronda + 1)


def _avanzar_suizo(db: Db, torneo: dict, ronda: int) -> None:
    """Pair the next round from the standings, or close the tournament with the leader as champion."""
    inscritos = db.todos(
        "SELECT p.id, p.nick, p.eliminado FROM tk3tm_participante_torneo pt "
        "JOIN tk3tm_participantes p ON p.id = pt.participante_id WHERE pt.torneo_id = :torneo_id",
        {"torneo_id": torneo["id"]},
    )
    nicks = {i["id"]: i["nick"] for i in inscritos}
    eliminados = {i["id"] for i in inscritos if i["eliminado"]}
    combates = db.todos(
        "SELECT * FROM tk3tm_combates WHERE torneo_id = :torneo_id AND estado = :finalizado",
        {"torneo_id": torneo["id"], "finalizado": EstadoCombate.finalizado.value},
    )
    # Removed players keep their results in the standings but play no more rounds
    tabla = clasificacion(nicks, combates)
    en_liza = [f["participante_id"] for f in tabla if f["participante_id"] not in eliminados]
    if ronda >= torneo["num_rondas"] or len(en_liza) < 2:
        campeon = en_liza[0] if en_liza else tabla[0]["participante_id"]
        db.ejecutar(
            "UPDATE tk3tm_torneos SET estado = :estado, ganador_id = :ganador_id WHERE id = :id",
            {"estado": EstadoTorneo.finalizado.value, "ganador_id": campeon, "id": torneo["id"]},
        )
        return
    parejas = emparejar(en_liza, combates)
    _crear_ronda(db, torneo["id"], ronda + 1, parejas)
    # A bye is decided on creation, so a round of only byes (impossible with 2+ players) never blocks
    _avanzar_si_ronda_completa(db, torneo["id"], ronda + 1)


def _crear_ronda(db: Db, torneo_id: int, ronda: int, parejas: list[tuple[int, int | None]]) -> None:
    ids = [p for pareja in parejas for p in pareja if p is not None]
    eliminados = {
        p["id"] for p in db.todos("SELECT id FROM tk3tm_participantes WHERE eliminado AND id IN :ids", {"ids": ids})
    }
    filas = []
    for posicion, (p1, p2) in enumerate(parejas, start=1):
        ganador = _ganador_directo(p1, p2, eliminados)
        filas.append(
            {
                "torneo_id": torneo_id,
                "ronda": ronda,
                "posicion": posicion,
                "participante1_id": p1,
                "participante2_id": p2,
                "ganador_id": ganador,
                "estado": (EstadoCombate.pendiente if ganador is None else EstadoCombate.finalizado).value,
            }
        )
    try:
        db.ejecutar(INSERTAR_COMBATE, filas)
    except Exception as e:
        # The unique (torneo_id, ronda, posicion) constraint stops a round from being created twice
        if not es_duplicado(e):
            raise


def _ganador_directo(p1: int, p2: int | None, eliminados: set[int]) -> int | None:
    """Winner known without playing: a bye is a free win, and a removed player forfeits."""
    if p2 is None or p2 in eliminados:
        return p1
    if p1 in eliminados:
        return p2
    return None


def _interrumpir_batalla(db: Db, combate_id: int) -> None:
    """End a battle still being played for a fight that was decided outside the table."""
    if db.ejecutar(
        "UPDATE tk3tm_batallas SET estado = 'interrumpida', version = version + 1 "
        "WHERE combate_id = :id AND estado = 'en_juego'",
        {"id": combate_id},
    ):
        batalla = db.uno("SELECT id, version FROM tk3tm_batallas WHERE combate_id = :id", {"id": combate_id})
        cache_batallas.olvidar(batalla["id"])
        salas.avisar(batalla["id"], batalla["version"])


def _total_rondas(torneo: dict, num_participantes: int) -> int:
    if num_participantes < 2:
        return 0
    if torneo["formato"] == Formato.suizo.value:
        return torneo["num_rondas"] or rondas_por_defecto(num_participantes)
    return total_rondas(num_participantes)


def _clasificacion(torneo: dict, nicks: dict[int, str], combates: list[dict]) -> list[dict]:
    if torneo["formato"] != Formato.suizo.value or not combates:
        return []
    return clasificacion(nicks, [c for c in combates if c["estado"] == EstadoCombate.finalizado.value])


def _reportado_revisable(db: Db, combate_id: int, usuario_id: str) -> tuple[dict, dict]:
    """The reported fight and its tournament, if the user may confirm or reject it: the organizer, or the rival."""
    combate = _obtener_combate(db, combate_id)
    torneo = _obtener_torneo(db, combate["torneo_id"])
    if combate["estado"] != EstadoCombate.reportado.value:
        raise Conflicto("Este combate no tiene un resultado pendiente de confirmar")
    if torneo["creador_id"] != usuario_id:
        if not _lados(db, torneo, combate, usuario_id):
            raise Prohibido("No juegas en este combate")
        if combate["reportado_por"] == usuario_id:
            raise Prohibido("Debe confirmarlo tu rival o el organizador")
    return combate, torneo


def _lados(db: Db, torneo: dict, combate: dict, usuario_id: str) -> set[int]:
    duenos = {
        p["id"]: p["usuario_id"]
        for p in db.todos(
            "SELECT id, usuario_id FROM tk3tm_participantes WHERE id IN :ids",
            {"ids": [combate["participante1_id"], combate["participante2_id"]]},
        )
    }
    return lados_controlados(
        usuario_id,
        duenos.get(combate["participante1_id"]),
        duenos.get(combate["participante2_id"]),
        torneo["creador_id"],
    )


def _detalles(resultado: ResultadoCreate, usuario_id: str) -> dict:
    return {
        "puntos_batalla1": resultado.puntos_batalla1,
        "puntos_batalla2": resultado.puntos_batalla2,
        "notas": resultado.notas or None,
        "reportado_por": usuario_id,
    }


def _exigir_disputable(torneo: dict, combate: dict, ganador_id: int) -> None:
    if torneo["estado"] == EstadoTorneo.finalizado.value:
        raise Conflicto("El torneo está finalizado y no admite cambios")
    if combate["participante2_id"] is None:
        raise Conflicto("Un BYE no se disputa")
    if ganador_id is None:
        if torneo["formato"] != Formato.suizo.value:
            raise ValueError("En eliminación directa el combate necesita un ganador")
    elif ganador_id not in (combate["participante1_id"], combate["participante2_id"]):
        raise ValueError("El ganador debe ser uno de los dos participantes del combate")


def _obtener_combate(db: Db, combate_id: int) -> dict:
    combate = db.uno("SELECT * FROM tk3tm_combates WHERE id = :id", {"id": combate_id})
    if combate is None:
        raise NoEncontrado("Combate no encontrado")
    return combate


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
    return {**combate, "es_bye": combate["participante2_id"] is None}
