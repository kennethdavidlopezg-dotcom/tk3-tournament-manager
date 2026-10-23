from fastapi import APIRouter, Depends
from supabase import Client

from app.database import get_supabase
from app.schemas.torneo import ResultadoCreate, TorneoDetalle
from app.services.torneo_service import TorneoService

router = APIRouter(prefix="/combates", tags=["Combates"])


@router.post("/{combate_id}/resultado", response_model=TorneoDetalle)
def registrar_resultado(combate_id: int, resultado: ResultadoCreate, supabase: Client = Depends(get_supabase)):
    """Registrar el ganador de un combate; avanza de ronda o finaliza el torneo cuando corresponde"""
    return TorneoService.registrar_resultado(supabase, combate_id, resultado.ganador_id)
