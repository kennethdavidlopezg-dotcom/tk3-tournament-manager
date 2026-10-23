import random

from supabase import Client

from app.models import EstadoCombate, ModoJuego
from app.schemas.auth import Usuario
from app.services.errores import Conflicto, NoEncontrado, Prohibido
from app.services.permisos import lados_controlados
from app.services.personaje_service import PersonajeService
from app.services.reglas_cartas import (
    ganador_mano,
    ki_efectivo,
    repartir_mazos,
    resultado_partida,
)
from app.services.torneo_service import TorneoService

EN_JUEGO = "en_juego"
FINALIZADA = "finalizada"
PENDIENTE = "pendiente"
RESUELTA = "resuelta"


class PartidaService:
    @staticmethod
    def iniciar(supabase: Client, combate_id: int, usuario: Usuario) -> dict:
        """Start the card game of a fight, or return the one already started."""
        combate = _uno(supabase, "combates", combate_id, "Combate no encontrado")
        existente = supabase.table("partidas").select("id").eq("combate_id", combate_id).execute().data
        if existente:
            return PartidaService.vista(supabase, existente[0]["id"], usuario)

        torneo = _uno(supabase, "torneos", combate["torneo_id"], "Torneo no encontrado")
        if torneo["modo_juego"] != ModoJuego.cartas.value:
            raise Conflicto("Este torneo no se juega con cartas")
        if combate["estado"] != EstadoCombate.pendiente.value or combate["participante2_id"] is None:
            raise Conflicto("Este combate no tiene partida pendiente")
        p1, p2 = _participantes(supabase, combate)
        if not lados_controlados(usuario.id, p1["usuario_id"], p2["usuario_id"], torneo["creador_id"]):
            raise Prohibido("No juegas en este combate")

        # Before writing anything: a missing catalog and an unreachable API give 503 with no partial game
        PersonajeService.asegurar_catalogo(supabase)
        por_nivel = {n: [p["id"] for p in ps] for n, ps in PersonajeService.por_nivel(supabase).items()}
        mazo1, mazo2 = repartir_mazos(por_nivel, random.Random())

        try:
            partida = supabase.table("partidas").insert({"combate_id": combate_id}).execute().data[0]
        except Exception as e:
            # Another request started it first (unique combate_id)
            if "duplicate key" not in str(e).lower():
                raise
            existente = supabase.table("partidas").select("id").eq("combate_id", combate_id).execute().data
            return PartidaService.vista(supabase, existente[0]["id"], usuario)
        try:
            cartas = [{"partida_id": partida["id"], "lado": 1, "personaje_id": p} for p in mazo1]
            cartas += [{"partida_id": partida["id"], "lado": 2, "personaje_id": p} for p in mazo2]
            supabase.table("cartas_partida").insert(cartas).execute()
            supabase.table("manos").insert({"partida_id": partida["id"], "numero": 1}).execute()
        except Exception:
            # No transactions over the REST API: undo the game (cascade removes its cards)
            supabase.table("partidas").delete().eq("id", partida["id"]).execute()
            raise
        return PartidaService.vista(supabase, partida["id"], usuario)

    @staticmethod
    def vista(supabase: Client, partida_id: int, usuario: Usuario | None) -> dict:
        ctx = _contexto(supabase, partida_id, usuario)
        return _vista(ctx)

    @staticmethod
    def jugar(
        supabase: Client, partida_id: int, usuario: Usuario, lado: int, carta_id: int, transformar: bool
    ) -> dict:
        ctx = _contexto(supabase, partida_id, usuario)
        partida = ctx["partida"]
        _exigir_turno(ctx, lado)

        mano = next((m for m in ctx["manos"] if m["estado"] == PENDIENTE), None)
        if mano is None:
            raise Conflicto("La mano aún se está resolviendo; inténtalo de nuevo")
        if mano[f"carta{lado}_id"] is not None:
            raise Conflicto("Ya elegiste carta en esta mano")
        carta = next((c for c in ctx["cartas"] if c["id"] == carta_id and c["lado"] == lado), None)
        if carta is None:
            raise ValueError("Esa carta no es de tu mazo")
        if carta["usada"]:
            raise Conflicto("Esa carta ya se jugó")
        if transformar and partida[f"transformacion_usada{lado}"]:
            raise Conflicto("Ya usaste la transformación en esta partida")
        ki = ki_efectivo(ctx["personajes"][carta["personaje_id"]], transformar)

        # Conditional updates: a repeated or concurrent submission changes nothing and gets 409
        if transformar and not _actualizar_si(
            supabase, "partidas", partida_id, {f"transformacion_usada{lado}": True}, {f"transformacion_usada{lado}": False}
        ):
            raise Conflicto("Ya usaste la transformación en esta partida")
        if not _actualizar_si(supabase, "cartas_partida", carta_id, {"usada": True}, {"usada": False}):
            _deshacer_transformacion(supabase, partida_id, lado, transformar)
            raise Conflicto("Esa carta ya se jugó")
        colocada = (
            supabase.table("manos")
            .update({f"carta{lado}_id": carta_id, f"transforma{lado}": transformar, f"ki{lado}": ki})
            .eq("id", mano["id"])
            .eq("estado", PENDIENTE)
            .is_(f"carta{lado}_id", "null")
            .execute()
            .data
        )
        if not colocada:
            supabase.table("cartas_partida").update({"usada": False}).eq("id", carta_id).execute()
            _deshacer_transformacion(supabase, partida_id, lado, transformar)
            raise Conflicto("Ya elegiste carta en esta mano")

        mano = colocada[0]
        if mano["carta1_id"] is not None and mano["carta2_id"] is not None:
            _resolver_mano(supabase, ctx, mano)
        return PartidaService.vista(supabase, partida_id, usuario)

    @staticmethod
    def abandonar(supabase: Client, partida_id: int, usuario: Usuario, lado: int) -> dict:
        ctx = _contexto(supabase, partida_id, usuario)
        _exigir_turno(ctx, lado)
        _finalizar(supabase, ctx, 3 - lado, "abandono")
        return PartidaService.vista(supabase, partida_id, usuario)


def construir_vista(
    partida: dict,
    cartas: list[dict],
    manos: list[dict],
    personajes: dict[int, dict],
    participantes: list[dict],
    mis_lados: list[int],
) -> dict:
    """What a viewer may see: own decks only, and never a card chosen in the unresolved hand."""
    pendiente = next((m for m in manos if m["estado"] == PENDIENTE), None)

    def carta_vista(carta: dict) -> dict:
        p = personajes[carta["personaje_id"]]
        return {
            "id": carta["id"],
            "personaje_id": p["id"],
            "nombre": p["nombre"],
            "imagen": p["imagen"],
            "raza": p["raza"],
            "ki": p["ki"],
            "ki_texto": p["ki_texto"],
            "nivel": p["nivel"],
            "transformacion_nombre": p["transformacion_nombre"],
            "transformacion_imagen": p["transformacion_imagen"],
            "transformacion_ki_texto": p["transformacion_ki_texto"],
            "usada": carta["usada"],
        }

    lados = []
    for lado, participante in zip((1, 2), participantes):
        propias = [c for c in cartas if c["lado"] == lado]
        ha_elegido = pendiente is not None and pendiente[f"carta{lado}_id"] is not None
        transformacion_usada = partida[f"transformacion_usada{lado}"]
        restantes = sum(1 for c in propias if not c["usada"])
        if lado not in mis_lados and ha_elegido:
            # Counted as before the pending choice so the rival learns nothing about it
            restantes += 1
            if pendiente[f"transforma{lado}"]:
                transformacion_usada = False
        lados.append(
            {
                "lado": lado,
                "participante_id": participante["id"],
                "nick": participante["nick"],
                "logo": participante["logo"],
                "puntos": partida[f"puntos{lado}"],
                "transformacion_usada": transformacion_usada,
                "cartas_restantes": restantes,
                "ha_elegido": ha_elegido,
                "mazo": [carta_vista(c) for c in propias] if lado in mis_lados else None,
            }
        )

    por_id = {c["id"]: c for c in cartas}
    resueltas = sorted((m for m in manos if m["estado"] == RESUELTA), key=lambda m: m["numero"])
    return {
        "id": partida["id"],
        "combate_id": partida["combate_id"],
        "torneo_id": partida["torneo_id"],
        "estado": partida["estado"],
        "mano_actual": partida["mano_actual"],
        "ganador_lado": partida["ganador_lado"],
        "motivo_fin": partida["motivo_fin"],
        "mis_lados": sorted(mis_lados),
        "lados": lados,
        "manos": [
            {
                "numero": m["numero"],
                "carta1": carta_vista(por_id[m["carta1_id"]]),
                "carta2": carta_vista(por_id[m["carta2_id"]]),
                "transforma1": m["transforma1"],
                "transforma2": m["transforma2"],
                "ki1": m["ki1"],
                "ki2": m["ki2"],
                "ganador_lado": m["ganador_lado"],
            }
            for m in resueltas
        ],
    }


def _contexto(supabase: Client, partida_id: int, usuario: Usuario | None) -> dict:
    partida = _uno(supabase, "partidas", partida_id, "Partida no encontrada")
    combate = _uno(supabase, "combates", partida["combate_id"], "Combate no encontrado")
    torneo = _uno(supabase, "torneos", combate["torneo_id"], "Torneo no encontrado")
    p1, p2 = _participantes(supabase, combate)
    cartas = supabase.table("cartas_partida").select("*").eq("partida_id", partida_id).order("id").execute().data
    manos = supabase.table("manos").select("*").eq("partida_id", partida_id).order("numero").execute().data
    ids = list({c["personaje_id"] for c in cartas})
    personajes = {p["id"]: p for p in supabase.table("personajes").select("*").in_("id", ids).execute().data}
    mis_lados = (
        lados_controlados(usuario.id, p1["usuario_id"], p2["usuario_id"], torneo["creador_id"]) if usuario else set()
    )
    return {
        "partida": {**partida, "torneo_id": combate["torneo_id"]},
        "combate": combate,
        "participantes": [p1, p2],
        "cartas": cartas,
        "manos": manos,
        "personajes": personajes,
        "mis_lados": mis_lados,
    }


def _vista(ctx: dict) -> dict:
    return construir_vista(
        ctx["partida"], ctx["cartas"], ctx["manos"], ctx["personajes"], ctx["participantes"], list(ctx["mis_lados"])
    )


def _exigir_turno(ctx: dict, lado: int) -> None:
    if lado not in ctx["mis_lados"]:
        raise Prohibido("No controlas este lado")
    if ctx["partida"]["estado"] != EN_JUEGO:
        raise Conflicto("La partida ha terminado")


def _resolver_mano(supabase: Client, ctx: dict, mano: dict) -> None:
    resuelta = (
        supabase.table("manos")
        .update({"estado": RESUELTA, "ganador_lado": ganador_mano(mano["ki1"], mano["ki2"])})
        .eq("id", mano["id"])
        .eq("estado", PENDIENTE)
        .execute()
        .data
    )
    if not resuelta:
        return  # The other player's request resolved it

    partida_id = ctx["partida"]["id"]
    manos = (
        supabase.table("manos").select("*").eq("partida_id", partida_id).eq("estado", RESUELTA).order("numero").execute().data
    )
    puntos = {1: 0, 2: 0}
    for m in manos:
        if m["ganador_lado"] is not None:
            puntos[m["ganador_lado"]] += 1
    supabase.table("partidas").update({"puntos1": puntos[1], "puntos2": puntos[2]}).eq("id", partida_id).execute()

    resultado = resultado_partida(manos, random.Random())
    if resultado:
        _finalizar(supabase, ctx, *resultado)
        return
    siguiente = mano["numero"] + 1
    try:
        supabase.table("manos").insert({"partida_id": partida_id, "numero": siguiente}).execute()
    except Exception as e:
        # unique (partida_id, numero): the next hand already exists
        if "duplicate key" not in str(e).lower():
            raise
    supabase.table("partidas").update({"mano_actual": siguiente}).eq("id", partida_id).execute()


def _finalizar(supabase: Client, ctx: dict, ganador_lado: int, motivo: str) -> None:
    finalizada = _actualizar_si(
        supabase,
        "partidas",
        ctx["partida"]["id"],
        {"estado": FINALIZADA, "ganador_lado": ganador_lado, "motivo_fin": motivo},
        {"estado": EN_JUEGO},
    )
    if not finalizada:
        raise Conflicto("La partida ha terminado")
    ganador_id = ctx["participantes"][ganador_lado - 1]["id"]
    combate = _uno(supabase, "combates", ctx["combate"]["id"], "Combate no encontrado")
    TorneoService.resolver_combate(supabase, combate, ganador_id)


def _actualizar_si(supabase: Client, tabla: str, id_: int, cambios: dict, condiciones: dict) -> bool:
    consulta = supabase.table(tabla).update(cambios).eq("id", id_)
    for columna, valor in condiciones.items():
        consulta = consulta.eq(columna, valor)
    return bool(consulta.execute().data)


def _deshacer_transformacion(supabase: Client, partida_id: int, lado: int, transformar: bool) -> None:
    if transformar:
        supabase.table("partidas").update({f"transformacion_usada{lado}": False}).eq("id", partida_id).execute()


def _uno(supabase: Client, tabla: str, id_: int, mensaje: str) -> dict:
    data = supabase.table(tabla).select("*").eq("id", id_).execute().data
    if not data:
        raise NoEncontrado(mensaje)
    return data[0]


def _participantes(supabase: Client, combate: dict) -> tuple[dict, dict]:
    ids = [combate["participante1_id"], combate["participante2_id"]]
    filas = {
        p["id"]: p
        for p in supabase.table("participantes").select("id, nick, logo, usuario_id").in_("id", ids).execute().data
    }
    return filas[ids[0]], filas[ids[1]]
