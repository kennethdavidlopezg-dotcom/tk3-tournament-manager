from fastapi import APIRouter, Depends
from supabase import Client

from app.auth import usuario_actual, usuario_opcional
from app.database import get_supabase
from app.schemas.auth import Usuario
from app.schemas.partida import AbandonoCreate, JugadaCreate, PartidaVista
from app.services.partida_service import PartidaService

router = APIRouter(prefix="/partidas", tags=["Partidas"])


@router.get("/{partida_id}", response_model=PartidaVista)
def obtener_partida(
    partida_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario | None = Depends(usuario_opcional)
):
    """Estado de la partida; solo incluye los mazos de los lados que controla quien pregunta"""
    return PartidaService.vista(supabase, partida_id, usuario)


@router.post("/{partida_id}/jugadas", response_model=PartidaVista)
def jugar_carta(
    partida_id: int,
    jugada: JugadaCreate,
    supabase: Client = Depends(get_supabase),
    usuario: Usuario = Depends(usuario_actual),
):
    """Elegir carta (y si se transforma) para la mano en curso; resuelve la mano cuando juegan los dos"""
    return PartidaService.jugar(supabase, partida_id, usuario, jugada.lado, jugada.carta_id, jugada.transformar)


@router.post("/{partida_id}/abandonar", response_model=PartidaVista)
def abandonar_partida(
    partida_id: int,
    abandono: AbandonoCreate,
    supabase: Client = Depends(get_supabase),
    usuario: Usuario = Depends(usuario_actual),
):
    """Rendirse: el rival gana la partida y el combate"""
    return PartidaService.abandonar(supabase, partida_id, usuario, abandono.lado)
