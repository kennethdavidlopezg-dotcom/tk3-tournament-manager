from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.auth import usuario_actual
from app.database import get_supabase
from app.schemas.auth import Usuario
from app.schemas.participante import (
    ParticipanteCreate,
    ParticipanteResponse,
    ParticipanteUpdate,
)
from app.services.participante_service import ParticipanteService

router = APIRouter(prefix="/participantes", tags=["Participantes"])

@router.get("", response_model=list[ParticipanteResponse])
def listar_participantes(
    supabase: Client = Depends(get_supabase),
    solo_activos: bool = Query(False, description="Filtrar solo participantes activos")
):
    """Obtener lista de participantes"""
    return ParticipanteService.obtener_todos_participantes(supabase, solo_activos)

@router.get("/{participante_id}", response_model=ParticipanteResponse)
def obtener_participante(participante_id: int, supabase: Client = Depends(get_supabase)):
    """Obtener un participante por ID"""
    participante = ParticipanteService.obtener_participante(supabase, participante_id)
    if not participante:
        raise HTTPException(status_code=404, detail="Participante no encontrado")
    return participante

@router.post("", response_model=ParticipanteResponse, status_code=201)
def crear_participante(
    participante: ParticipanteCreate,
    supabase: Client = Depends(get_supabase),
    usuario: Usuario = Depends(usuario_actual),
):
    """Crear un nuevo participante"""
    try:
        return ParticipanteService.crear_participante(supabase, participante)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{participante_id}", response_model=ParticipanteResponse)
def actualizar_participante(
    participante_id: int,
    participante_update: ParticipanteUpdate,
    supabase: Client = Depends(get_supabase),
    usuario: Usuario = Depends(usuario_actual),
):
    """Actualizar un participante"""
    ParticipanteService.comprobar_permiso(supabase, participante_id, usuario.id)
    try:
        participante = ParticipanteService.actualizar_participante(supabase, participante_id, participante_update)
        if not participante:
            raise HTTPException(status_code=404, detail="Participante no encontrado")
        return participante
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/{participante_id}/activar", response_model=ParticipanteResponse)
def activar_participante(
    participante_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Activar un participante"""
    ParticipanteService.comprobar_permiso(supabase, participante_id, usuario.id)
    participante = ParticipanteService.activar_participante(supabase, participante_id)
    if not participante:
        raise HTTPException(status_code=404, detail="Participante no encontrado")
    return participante

@router.patch("/{participante_id}/desactivar", response_model=ParticipanteResponse)
def desactivar_participante(
    participante_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Desactivar un participante"""
    ParticipanteService.comprobar_permiso(supabase, participante_id, usuario.id)
    participante = ParticipanteService.desactivar_participante(supabase, participante_id)
    if not participante:
        raise HTTPException(status_code=404, detail="Participante no encontrado")
    return participante

@router.delete("/{participante_id}", status_code=204)
def eliminar_participante(
    participante_id: int, supabase: Client = Depends(get_supabase), usuario: Usuario = Depends(usuario_actual)
):
    """Eliminar un participante"""
    ParticipanteService.comprobar_permiso(supabase, participante_id, usuario.id)
    if not ParticipanteService.eliminar_participante(supabase, participante_id):
        raise HTTPException(status_code=404, detail="Participante no encontrado")
    return None
