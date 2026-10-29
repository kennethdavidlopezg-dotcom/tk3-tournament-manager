from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.unidad import Edicion

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class EntradaInput(BaseModel):
    unidad_id: str = Field(..., max_length=48)
    tamano: int = Field(0, ge=0, le=20, description="Posición del tramo de puntos de la unidad")
    cantidad: int = Field(1, ge=1, le=6)


class ListaInput(BaseModel):
    nombre: Nombre
    faccion: str = Field(..., min_length=1, max_length=100)
    edicion: Edicion = "10e"
    limite_puntos: int = Field(2000, ge=1, le=10000)
    unidades: list[EntradaInput] = Field(default_factory=list, max_length=100)


class EntradaVista(BaseModel):
    unidad_id: str
    nombre: str
    tamano: int
    miniaturas: Optional[int]
    heridas: int = 1
    cantidad: int
    puntos: int


class ListaResponse(BaseModel):
    id: int
    usuario_id: str
    nombre: str
    faccion: str
    edicion: Edicion
    limite_puntos: int
    nivel: Optional[int] = Field(None, description="Ejército predefinido de solo lectura (1-3); null = lista propia")
    puntos: int
    es_valida: bool
    errores: list[str]
    unidades: list[EntradaVista]
    fecha_creacion: datetime
    fecha_actualizacion: datetime
