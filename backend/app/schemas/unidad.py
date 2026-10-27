from typing import Literal, Optional

from pydantic import BaseModel

Edicion = Literal["10e"]


class Tamano(BaseModel):
    miniaturas: int
    puntos: int


class UnidadResponse(BaseModel):
    id: str
    edicion: Edicion
    faccion: str
    alianza: str
    nombre: str
    tipo: Optional[str]
    puntos: int
    tamanos: list[Tamano]
    atributos: dict[str, str]


class FaccionResponse(BaseModel):
    faccion: str
    alianza: str
    unidades: int
