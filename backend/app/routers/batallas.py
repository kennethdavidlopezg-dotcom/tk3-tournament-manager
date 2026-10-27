from fastapi import APIRouter, Depends

from app.auth import usuario_actual, usuario_opcional
from app.database import Db, get_db
from app.schemas.auth import Usuario
from app.schemas.batalla import AccionesDisponibles, AccionInput, BatallaResumen, BatallaVista, EntrenamientoCreate
from app.services.batalla_service import BatallaService

router = APIRouter(prefix="/batallas", tags=["Batallas"])


@router.get("", response_model=list[BatallaResumen])
def listar_batallas(db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Batallas en las que juega el usuario, la más reciente primero"""
    return BatallaService.listar(db, usuario)


@router.post("/entrenamiento", response_model=BatallaVista, status_code=201)
def crear_entrenamiento(
    datos: EntrenamientoCreate, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Batalla de entrenamiento contra la IA (o a dos manos) con listas propias"""
    return BatallaService.crear_entrenamiento(db, usuario, datos.lista_id, datos.lista_rival_id, datos.contra_ia)


@router.get("/{batalla_id}", response_model=BatallaVista)
def obtener_batalla(
    batalla_id: int, db: Db = Depends(get_db), usuario: Usuario | None = Depends(usuario_opcional)
):
    """Estado autoritativo y últimos eventos; sirve también para recuperar la partida tras recargar"""
    return BatallaService.vista(db, batalla_id, usuario)


@router.get("/{batalla_id}/unidades/{unidad}/acciones", response_model=AccionesDisponibles)
def acciones_unidad(batalla_id: int, unidad: str, db: Db = Depends(get_db)):
    """Casillas a las que puede mover la unidad y objetivos a los que puede disparar o atacar"""
    return BatallaService.acciones(db, batalla_id, unidad)


@router.post("/{batalla_id}/acciones", response_model=BatallaVista)
def actuar(
    batalla_id: int, accion: AccionInput, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Mover, disparar, combatir, terminar el turno o rendirse; el servidor valida y tira los dados"""
    return BatallaService.actuar(db, batalla_id, usuario, accion)
