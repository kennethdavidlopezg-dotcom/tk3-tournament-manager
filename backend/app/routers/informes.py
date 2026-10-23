from fastapi import APIRouter, Depends
from supabase import Client

from app.database import get_supabase
from app.schemas.informe import EstadisticaParticipante
from app.services.informe_service import InformeService

router = APIRouter(prefix="/informes", tags=["Informes"])


@router.get("/participantes", response_model=list[EstadisticaParticipante])
def estadisticas_participantes(supabase: Client = Depends(get_supabase)):
    """Victorias, derrotas y torneos ganados por participante (ranking)"""
    return InformeService.estadisticas_participantes(supabase)
