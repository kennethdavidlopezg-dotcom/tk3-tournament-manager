from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.database import Db, get_db
from app.schemas.unidad import Edicion, FaccionResponse, FichaResponse, UnidadResponse
from app.services.unidad_service import UnidadService

router = APIRouter(prefix="/unidades", tags=["Unidades"])


@router.get("", response_model=list[UnidadResponse])
def listar_unidades(
    db: Db = Depends(get_db),
    edicion: Edicion = "10e",
    faccion: Optional[str] = None,
    q: Optional[str] = Query(None, max_length=100, description="Texto a buscar en el nombre"),
):
    """Unidades del catálogo, filtradas por edición, facción y nombre"""
    return UnidadService.listar(db, edicion, faccion, q)


@router.get("/facciones", response_model=list[FaccionResponse])
def listar_facciones(db: Db = Depends(get_db), edicion: Edicion = "10e"):
    """Facciones de una edición con su número de unidades"""
    return UnidadService.facciones(db, edicion)


@router.get("/{unidad_id}", response_model=FichaResponse)
def ficha_unidad(unidad_id: str, db: Db = Depends(get_db)):
    """Ficha completa de una unidad: atributos, armas, habilidades y palabras clave"""
    return UnidadService.ficha(db, unidad_id)
