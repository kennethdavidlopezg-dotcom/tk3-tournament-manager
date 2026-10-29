from fastapi import APIRouter, Depends, Response, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool

from app.auth import usuario_actual, usuario_opcional
from app.database import Db, db as base, get_db
from app.schemas.auth import Usuario
from app.schemas.batalla import AccionesDisponibles, AccionInput, BatallaResumen, BatallaVista, EntrenamientoCreate, Repeticion
from app.services.auth_service import AuthService
from app.services.batalla_service import BatallaService
from app.services.errores import NoAutenticado, NoEncontrado
from app.services.salas import salas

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


@router.delete("/{batalla_id}", status_code=204)
def borrar_batalla(batalla_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Borrar una batalla de entrenamiento: uno de sus jugadores o un administrador"""
    BatallaService.borrar(db, batalla_id, usuario)
    return Response(status_code=204)


@router.get("/{batalla_id}/repeticion", response_model=Repeticion)
def repeticion(batalla_id: int, db: Db = Depends(get_db)):
    """Repetición de la batalla a partir de su historial de eventos; pública, como la batalla"""
    return BatallaService.repeticion(db, batalla_id)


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


@router.post("/{batalla_id}/reclamar-victoria", response_model=BatallaVista)
def reclamar_victoria(batalla_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Ganar por desconexión: el rival lleva un rato sin conexión en su turno"""
    return BatallaService.reclamar_victoria(db, batalla_id, usuario)


@router.websocket("/{batalla_id}/ws")
async def sala(websocket: WebSocket, batalla_id: int, token: str | None = None):
    """Avisos en vivo: {"tipo": "version", "version"} cuando cambia la batalla y {"tipo": "presencia", "presentes"}.
    El token va en la URL porque el navegador no deja poner cabeceras a un WebSocket; sin token se mira."""
    try:
        usuario = await run_in_threadpool(AuthService.usuario_desde_token, base, token) if token else None
        bandos = await run_in_threadpool(BatallaService.bandos_de, base, batalla_id, usuario)
    except (NoAutenticado, NoEncontrado) as e:
        await websocket.close(code=4401 if isinstance(e, NoAutenticado) else 4404, reason=str(e))
        return
    await websocket.accept()
    await salas.entrar(batalla_id, websocket, bandos)
    try:
        while True:
            # Clients only send keep-alive pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await salas.salir(batalla_id, websocket)
