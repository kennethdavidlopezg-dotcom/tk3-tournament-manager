from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field

Casilla = Annotated[list[int], Field(min_length=2, max_length=2)]


class EntrenamientoCreate(BaseModel):
    lista_id: int
    lista_rival_id: Optional[int] = Field(None, description="Ejército rival; por defecto, el mismo")
    contra_ia: bool = Field(True, description="false = el usuario maneja los dos bandos en el mismo dispositivo")


class AccionInput(BaseModel):
    accion_id: str = Field(..., min_length=8, max_length=36, description="Clave única del cliente: repetirla no repite la acción")
    version: int = Field(..., ge=0, description="Versión de la batalla que ve el cliente")
    tipo: Literal[
        "mover", "avanzar", "disparar", "cargar", "combatir", "granada", "estratagema", "terminar_turno", "rendirse"
    ]
    unidad: Optional[str] = Field(None, max_length=16)
    destino: Optional[Casilla] = None
    objetivo: Optional[str] = Field(None, max_length=16)
    nombre: Optional[Literal["fuego_defensivo", "cuerpo_a_tierra"]] = Field(None, description="Estratagema a usar")
    repetir: Optional[bool] = Field(None, description="Gastar 1 PM en repetir una carga o avance fallidos")
    lanzamiento: Optional[str] = Field(
        None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$", description="Entropía del gesto con el que el jugador lanza los dados"
    )


class Bando(BaseModel):
    bando: int
    usuario_id: Optional[str]
    participante_id: Optional[int]
    nick: Optional[str]
    lista_nombre: Optional[str]
    faccion: Optional[str]


class BatallaVista(BaseModel):
    id: int
    combate_id: Optional[int]
    version: int
    bandos: list[Bando]
    mis_bandos: list[int]
    estado: dict = Field(..., description="Estado completo del motor (docs/reglas-mesa-de-guerra.md)")
    interrumpida: bool = Field(False, description="El organizador decidió el combate a mano; ya no se juega")
    eventos: list[dict] = Field(..., description="Últimos eventos, del más antiguo al más reciente")
    acciones: dict[str, "AccionesDisponibles"] = Field(
        default_factory=dict, description="Solo para quien juega el turno: lo que puede hacer cada unidad suya"
    )


class BatallaResumen(BaseModel):
    id: int
    combate_id: Optional[int]
    estado: str
    ronda: int
    puntos1: int
    puntos2: int
    ganador_bando: Optional[int]
    motivo_fin: Optional[str]
    mi_bando: int
    fecha_actualizacion: datetime


class AccionesDisponibles(BaseModel):
    mover: list[Casilla]
    disparar: list[str]
    combatir: list[str]
    cargar: list[str] = []
    granada: list[str] = []
    sin_disparo: dict[str, str] = Field({}, description="Por qué no puede disparar a cada otro enemigo")
    avanzar: bool = False
    estratagemas: list[str] = []
    repetir: bool = False


class Repeticion(BaseModel):
    eventos: list[dict] = Field(..., description="Todos los eventos, del primero al último")
    fotogramas: list[dict] = Field(..., description="Ronda, turno, puntos y unidades tras el despliegue y tras cada evento")
