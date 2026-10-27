from fastapi import APIRouter, Depends, Response

from app.auth import usuario_actual
from app.database import Db, get_db
from app.schemas.auth import Usuario
from app.schemas.lista import ListaInput, ListaResponse
from app.services.lista_service import ListaService

router = APIRouter(prefix="/listas", tags=["Listas de ejército"])


@router.get("", response_model=list[ListaResponse])
def listar_listas(db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Listas de ejército del usuario, con puntos y validación"""
    return ListaService.listar(db, usuario.id)


@router.get("/{lista_id}", response_model=ListaResponse)
def obtener_lista(lista_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    return ListaService.obtener(db, lista_id, usuario.id)


@router.post("", response_model=ListaResponse, status_code=201)
def crear_lista(datos: ListaInput, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Crear una lista; se guarda aunque no sea válida (borrador)"""
    return ListaService.crear(db, datos, usuario.id)


@router.put("/{lista_id}", response_model=ListaResponse)
def actualizar_lista(
    lista_id: int, datos: ListaInput, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)
):
    """Reemplazar la lista entera, unidades incluidas"""
    return ListaService.actualizar(db, lista_id, datos, usuario.id)


@router.delete("/{lista_id}", status_code=204)
def borrar_lista(lista_id: int, db: Db = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    ListaService.borrar(db, lista_id, usuario.id)
    return Response(status_code=204)
