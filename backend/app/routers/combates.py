from fastapi import APIRouter, Depends
from supabase import Client

from app.auth import usuario_actual
from app.database import get_supabase
from app.schemas.auth import Usuario
from app.schemas.partida import PartidaVista
from app.schemas.torneo import ResultadoCreate, TorneoDetalle
from app.services.partida_service import PartidaService
from app.services.torneo_service import TorneoService

router = APIRouter(prefix="/combates", tags=["Combates"])


@router.post("/{combate_id}/resultado", response_model=TorneoDetalle)
def registrar_resultado(
    combate_id: int,
    resultado: ResultadoCreate,
    supabase: Client = Depends(get_supabase),
    usuario: Usuario = Depends(usuario_actual),
):
    """Registrar el ganador (solo el creador, en modo manual); avanza de ronda o finaliza el torneo"""
    return TorneoService.registrar_resultado(supabase, combate_id, resultado.ganador_id, usuario.id)


@router.post("/{combate_id}/partida", response_model=PartidaVista)
def iniciar_partida(
    combate_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Empezar la partida de cartas de un combate (o devolver la ya empezada)"""
    return PartidaService.iniciar(supabase, combate_id, usuario)
