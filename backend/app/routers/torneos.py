from fastapi import APIRouter, Depends, Response, WebSocket, WebSocketDisconnect

from app.auth import usuario_actual
from app.database import Db, get_db
from app.schemas.auth import Usuario
from app.schemas.informe import HistorialTorneo
from app.schemas.torneo import InscripcionCreate, TorneoCreate, TorneoDetalle, TorneoResumen
from app.services.informe_service import InformeService
from app.services.salas import avisar_torneo, salas_torneos
from app.services.torneo_service import TorneoService

router = APIRouter(prefix="/torneos", tags=["Torneos"])


@router.get("", response_model=list[TorneoResumen])
def listar_torneos(db: Db = Depends(get_db)):
    """Listar torneos, del más reciente al más antiguo"""
    return TorneoService.listar_torneos(db)


@router.post("", response_model=TorneoDetalle, status_code=201)
def crear_torneo(
    torneo: TorneoCreate, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Crear un torneo con inscripciones abiertas; quien lo crea lo organiza"""
    return TorneoService.crear_torneo(db, torneo, usuario.id)


@router.get("/{torneo_id}", response_model=TorneoDetalle)
def obtener_torneo(torneo_id: int, db: Db = Depends(get_db)):
    """Detalle de un torneo con participantes, sus listas y combates"""
    return TorneoService.obtener_detalle(db, torneo_id)


@router.delete("/{torneo_id}", status_code=204)
def borrar_torneo(torneo_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Eliminar un torneo en cualquier estado, con sus inscripciones, combates y batallas. Su creador o un administrador"""
    TorneoService.borrar_torneo(db, torneo_id, usuario)
    # Open pages re-read the tournament, get 404 and leave
    salas_torneos.avisar_cambio(torneo_id)
    return Response(status_code=204)


@router.post("/{torneo_id}/inscripcion", response_model=TorneoDetalle)
def inscribirse(
    torneo_id: int,
    inscripcion: InscripcionCreate,
    db: Db = Depends(get_db),
    usuario: Usuario = Depends(usuario_actual),
):
    """Inscribir al propio jugador con una lista válida de la edición y dentro del límite de puntos"""
    return avisar_torneo(TorneoService.inscribirse(db, torneo_id, usuario, inscripcion.lista_id))


@router.delete("/{torneo_id}/inscripcion", response_model=TorneoDetalle)
def retirarse(torneo_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Retirar al propio jugador mientras las inscripciones siguen abiertas"""
    return avisar_torneo(TorneoService.retirarse(db, torneo_id, usuario))


@router.post("/{torneo_id}/generar-cuadro", response_model=TorneoDetalle)
def generar_cuadro(
    torneo_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Cerrar inscripciones y generar la primera ronda aleatoria (con BYEs si hace falta). El creador en cualquier momento; con todas las plazas ocupadas, también cualquier inscrito"""
    return avisar_torneo(TorneoService.generar_cuadro(db, torneo_id, usuario))


@router.get("/{torneo_id}/historial", response_model=HistorialTorneo)
def historial_torneo(torneo_id: int, db: Db = Depends(get_db)):
    """Combates disputados en un torneo (sin BYEs), por ronda"""
    return InformeService.historial_torneo(db, torneo_id)


@router.websocket("/{torneo_id}/ws")
async def sala(websocket: WebSocket, torneo_id: int):
    """Avisos en vivo {"tipo": "cambio"}: inscripciones, sorteo y resultados; el cliente vuelve a leer el torneo"""
    await websocket.accept()
    await salas_torneos.entrar(torneo_id, websocket, ())
    try:
        while True:
            # Clients only send keep-alive pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await salas_torneos.salir(torneo_id, websocket)
