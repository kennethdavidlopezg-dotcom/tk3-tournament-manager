from typing import Optional

from fastapi import APIRouter, Depends

from app.database import Db, get_db
from app.models import Formato
from app.schemas.informe import EstadisticaParticipante
from app.services.informe_service import InformeService

router = APIRouter(prefix="/informes", tags=["Informes"])


@router.get("/participantes", response_model=list[EstadisticaParticipante])
def ranking(formato: Optional[Formato] = None, db: Db = Depends(get_db)):
    """Ranking global: victorias, empates, derrotas, títulos y mejor puesto, solo con resultados confirmados"""
    return InformeService.ranking(db, formato)
