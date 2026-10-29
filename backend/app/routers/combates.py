from fastapi import APIRouter, Depends

from app.auth import usuario_actual
from app.database import Db, get_db
from app.schemas.auth import Usuario
from app.schemas.batalla import BatallaVista
from app.schemas.torneo import ResultadoCreate, TorneoDetalle
from app.services.batalla_service import BatallaService
from app.services.salas import avisar_torneo
from app.services.torneo_service import TorneoService

router = APIRouter(prefix="/combates", tags=["Combates"])


@router.post("/{combate_id}/resultado", response_model=TorneoDetalle)
def registrar_resultado(
    combate_id: int,
    resultado: ResultadoCreate,
    db: Db = Depends(get_db),
    usuario: Usuario = Depends(usuario_actual),
):
    """Registrar o corregir el resultado (solo el creador): queda confirmado y avanza el cuadro"""
    return avisar_torneo(TorneoService.registrar_resultado(db, combate_id, resultado, usuario.id))


@router.post("/{combate_id}/reporte", response_model=TorneoDetalle)
def reportar_resultado(
    combate_id: int,
    resultado: ResultadoCreate,
    db: Db = Depends(get_db),
    usuario: Usuario = Depends(usuario_actual),
):
    """Un jugador del combate reporta el resultado; falta que lo confirme el rival o el organizador"""
    return avisar_torneo(TorneoService.reportar(db, combate_id, resultado, usuario.id))


@router.post("/{combate_id}/confirmar", response_model=TorneoDetalle)
def confirmar_resultado(
    combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """El rival o el organizador confirma el resultado reportado; avanza el cuadro"""
    return avisar_torneo(TorneoService.confirmar(db, combate_id, usuario.id))


@router.post("/{combate_id}/rechazar", response_model=TorneoDetalle)
def rechazar_resultado(
    combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """El rival o el organizador descarta el resultado reportado; el combate vuelve a pendiente"""
    return avisar_torneo(TorneoService.rechazar(db, combate_id, usuario.id))



@router.post("/{combate_id}/batalla", response_model=BatallaVista)
def abrir_batalla(combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Batalla de la Mesa de Guerra del combate: la crea la primera vez (cada bando con su lista inscrita)"""
    return BatallaService.de_combate(db, combate_id, usuario)
