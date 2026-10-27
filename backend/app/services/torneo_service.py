from collections import Counter

from supabase import Client

from app.models import EstadoCombate, EstadoTorneo, ModoJuego
from app.schemas.torneo import TorneoCreate
from app.services.bracket import generar_primera_ronda, siguiente_ronda, total_rondas
from app.services.errores import Conflicto, NoEncontrado, Prohibido


class TorneoService:
    @staticmethod
    def crear_torneo(supabase: Client, datos: TorneoCreate, creador_id: str) -> dict:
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

        torneo = supabase.table("torneos").insert(
            {"nombre": datos.nombre, "modo_juego": datos.modo_juego.value, "creador_id": creador_id}
        ).execute().data[0]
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
            .select("participantes(id, nick, logo, activo, usuario_id)")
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
        partidas = {}
        if combates:
            partidas = {
                p["combate_id"]: p["id"]
                for p in supabase.table("partidas")
                .select("id, combate_id")
                .in_("combate_id", [c["id"] for c in combates])
                .execute()
                .data
            }
        return {
            **_resumen(torneo, len(participantes), bool(combates), nicks.get(torneo["ganador_id"])),
            "participantes": participantes,
            "combates": [{**_combate(c), "partida_id": partidas.get(c["id"])} for c in combates],
            "total_rondas": total_rondas(len(participantes)) if len(participantes) >= 2 else 0,
            "ronda_actual": combates[-1]["ronda"] if combates else None,
        }

    @staticmethod
    def generar_cuadro(supabase: Client, torneo_id: int, usuario_id: str) -> dict:
        torneo = _obtener_torneo(supabase, torneo_id)
        _exigir_creador(torneo, usuario_id)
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
        _avanzar_si_ronda_completa(supabase, torneo_id, 1)
        return TorneoService.obtener_detalle(supabase, torneo_id)

    @staticmethod
    def registrar_resultado(supabase: Client, combate_id: int, ganador_id: int, usuario_id: str) -> dict:
        data = supabase.table("combates").select("*").eq("id", combate_id).execute().data
        if not data:
            raise NoEncontrado("Combate no encontrado")
        combate = data[0]

        torneo = _obtener_torneo(supabase, combate["torneo_id"])
        _exigir_creador(torneo, usuario_id)
        if torneo["modo_juego"] == ModoJuego.cartas.value:
            raise Conflicto("En modo cartas el ganador se decide jugando la partida")
        TorneoService.resolver_combate(supabase, combate, ganador_id)
        return TorneoService.obtener_detalle(supabase, combate["torneo_id"])

    @staticmethod
    def resolver_combate(supabase: Client, combate: dict, ganador_id: int) -> None:
        """Record the winner and advance the bracket; shared by manual results and card games."""
        torneo = _obtener_torneo(supabase, combate["torneo_id"])
        if torneo["estado"] == EstadoTorneo.finalizado.value:
            raise Conflicto("El torneo está finalizado y no admite cambios")
        if combate["estado"] == EstadoCombate.finalizado.value:
            raise Conflicto("Este combate ya tiene ganador")
        if ganador_id not in (combate["participante1_id"], combate["participante2_id"]):
            raise ValueError("El ganador debe ser uno de los dos participantes del combate")

        combate_id = combate["id"]
        # Conditional update: if another request resolved it first, nothing is updated
        actualizado = (
            supabase.table("combates")
            .update({"ganador_id": ganador_id, "estado": EstadoCombate.finalizado.value})
            .eq("id", combate_id)
            .eq("estado", EstadoCombate.pendiente.value)
            .execute()
            .data
        )
        if not actualizado:
            raise Conflicto("Este combate ya tiene ganador")

        _avanzar_si_ronda_completa(supabase, combate["torneo_id"], combate["ronda"])


def _avanzar_si_ronda_completa(supabase: Client, torneo_id: int, ronda: int) -> None:
    """When every fight of `ronda` has a winner: create the next round, or close the tournament after the final."""
    combates = (
        supabase.table("combates")
        .select("posicion, ganador_id, estado")
        .eq("torneo_id", torneo_id)
        .eq("ronda", ronda)
        .order("posicion")
        .execute()
        .data
    )
    if any(c["estado"] != EstadoCombate.finalizado.value for c in combates):
        return

    ganadores = [c["ganador_id"] for c in combates]
    if len(ganadores) == 1:
        supabase.table("torneos").update(
            {"estado": EstadoTorneo.finalizado.value, "ganador_id": ganadores[0]}
        ).eq("id", torneo_id).execute()
        return

    filas = [
        {"torneo_id": torneo_id, "ronda": ronda + 1, "posicion": posicion, "participante1_id": p1, "participante2_id": p2}
        for posicion, (p1, p2) in enumerate(siguiente_ronda(ganadores), start=1)
    ]
    try:
        supabase.table("combates").insert(filas).execute()
    except Exception as e:
        # The unique (torneo_id, ronda, posicion) constraint stops a round from being created twice
        if "duplicate key" not in str(e).lower():
            raise


def _obtener_torneo(supabase: Client, torneo_id: int) -> dict:
    data = supabase.table("torneos").select("*").eq("id", torneo_id).execute().data
    if not data:
        raise NoEncontrado("Torneo no encontrado")
    return data[0]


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
