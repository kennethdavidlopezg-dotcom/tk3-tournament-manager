from fastapi import APIRouter, Depends

from app.database import Db, get_db
from app.schemas.informe import EstadisticaParticipante
from app.services.informe_service import InformeService

router = APIRouter(prefix="/informes", tags=["Informes"])


@router.get("/participantes", response_model=list[EstadisticaParticipante])
def estadisticas_participantes(db: Db = Depends(get_db)):
    """Victorias, derrotas y torneos ganados por participante (ranking)"""
    return InformeService.estadisticas_participantes(db)
