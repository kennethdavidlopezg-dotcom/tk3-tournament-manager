from fastapi import APIRouter, Depends
from supabase import Client

from app.auth import usuario_actual
from app.database import get_supabase
from app.schemas.auth import Usuario
from app.schemas.informe import HistorialTorneo
from app.schemas.torneo import TorneoCreate, TorneoDetalle, TorneoResumen
from app.services.informe_service import InformeService
from app.services.torneo_service import TorneoService

router = APIRouter(prefix="/torneos", tags=["Torneos"])


@router.get("", response_model=list[TorneoResumen])
def listar_torneos(supabase: Client = Depends(get_supabase)):
    """Listar torneos, del más reciente al más antiguo"""
    return TorneoService.listar_torneos(supabase)


@router.post("", response_model=TorneoDetalle, status_code=201)
def crear_torneo(
    torneo: TorneoCreate, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Crear un torneo inscribiendo participantes activos (mínimo 2); quien lo crea lo gestiona"""
    return TorneoService.crear_torneo(supabase, torneo, usuario.id)


@router.get("/{torneo_id}", response_model=TorneoDetalle)
def obtener_torneo(torneo_id: int, supabase: Client = Depends(get_supabase)):
    """Detalle de un torneo con participantes y combates"""
    return TorneoService.obtener_detalle(supabase, torneo_id)


@router.post("/{torneo_id}/generar-cuadro", response_model=TorneoDetalle)
def generar_cuadro(
    torneo_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Generar la primera ronda aleatoria (con BYEs si hace falta); solo el creador"""
    return TorneoService.generar_cuadro(supabase, torneo_id, usuario.id)


@router.get("/{torneo_id}/historial", response_model=HistorialTorneo)
def historial_torneo(torneo_id: int, supabase: Client = Depends(get_supabase)):
    """Combates disputados en un torneo (sin BYEs), por ronda"""
    return InformeService.historial_torneo(supabase, torneo_id)
