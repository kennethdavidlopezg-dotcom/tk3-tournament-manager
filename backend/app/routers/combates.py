from fastapi import APIRouter, Depends

from app.auth import usuario_actual
from app.database import Db, get_db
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
    db: Db = Depends(get_db),
    usuario: Usuario = Depends(usuario_actual),
):
    """Registrar o corregir el resultado (solo el creador, en modo manual): queda confirmado y avanza el cuadro"""
    return TorneoService.registrar_resultado(db, combate_id, resultado, usuario.id)


@router.post("/{combate_id}/reporte", response_model=TorneoDetalle)
def reportar_resultado(
    combate_id: int,
    resultado: ResultadoCreate,
    db: Db = Depends(get_db),
    usuario: Usuario = Depends(usuario_actual),
):
    """Un jugador del combate reporta el resultado; falta que lo confirme el rival o el organizador"""
    return TorneoService.reportar(db, combate_id, resultado, usuario.id)


@router.post("/{combate_id}/confirmar", response_model=TorneoDetalle)
def confirmar_resultado(
    combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """El rival o el organizador confirma el resultado reportado; avanza el cuadro"""
    return TorneoService.confirmar(db, combate_id, usuario.id)


@router.post("/{combate_id}/rechazar", response_model=TorneoDetalle)
def rechazar_resultado(
    combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """El rival o el organizador descarta el resultado reportado; el combate vuelve a pendiente"""
    return TorneoService.rechazar(db, combate_id, usuario.id)


@router.post("/{combate_id}/partida", response_model=PartidaVista)
def iniciar_partida(
    combate_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Empezar la partida de cartas de un combate (o devolver la ya empezada)"""
    return PartidaService.iniciar(db, combate_id, usuario)
