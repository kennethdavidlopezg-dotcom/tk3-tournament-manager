from datetime import date, datetime
from typing import Annotated, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.models import EstadoCombate, EstadoTorneo, Formato
from app.schemas.unidad import Edicion

PuntosBatalla = Annotated[int, Field(ge=0, le=100)]


class TorneoCreate(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    descripcion: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]] = None
    formato: Formato = Formato.eliminacion
    edicion: Edicion = "10e"
    limite_puntos: int = Field(2000, ge=1, le=10000, description="Puntos máximos de las listas inscritas")
    max_jugadores: Optional[int] = Field(None, ge=2, le=256)
    num_rondas: Optional[int] = Field(None, ge=1, le=20, description="Solo suizo; por defecto ceil(log2(inscritos))")
    fecha_inicio: Optional[date] = None
    participante_ids: list[int] = Field(
        default_factory=list, description="Jugadores locales que inscribe el organizador (sin lista)"
    )


class TorneoResumen(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str]
    formato: Formato
    edicion: Edicion
    limite_puntos: int
    max_jugadores: Optional[int]
    num_rondas: Optional[int]
    fecha_inicio: Optional[date]
    estado: EstadoTorneo
    creador_id: Optional[str]
    ganador_id: Optional[int]
    ganador_nick: Optional[str]
    num_participantes: int
    cuadro_generado: bool
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class ParticipanteInscrito(BaseModel):
    id: int
    nick: str
    logo: Optional[str]
    activo: bool
    eliminado: bool  # Removed while registered: disqualified
    usuario_id: Optional[str]
    lista_id: Optional[int]
    lista_nombre: Optional[str]
    faccion: Optional[str]
    lista_puntos: Optional[int]


class CombateResponse(BaseModel):
    id: int
    ronda: int
    posicion: int
    participante1_id: Optional[int]
    participante2_id: Optional[int]
    ganador_id: Optional[int]
    estado: EstadoCombate
    puntos_batalla1: Optional[int]
    puntos_batalla2: Optional[int]
    notas: Optional[str]
    reportado_por: Optional[str]
    es_bye: bool
    batalla_id: Optional[int] = None


class FilaClasificacion(BaseModel):
    posicion: int
    participante_id: int
    nick: str
    puntos: int
    victorias: int
    empates: int
    derrotas: int
    byes: int
    buchholz: int
    diferencia: int


class TorneoDetalle(TorneoResumen):
    participantes: list[ParticipanteInscrito]
    combates: list[CombateResponse]
    total_rondas: int
    ronda_actual: Optional[int] = Field(None, description="Última ronda generada; null sin cuadro")
    clasificacion: list[FilaClasificacion] = Field(
        default_factory=list, description="Suizo: clasificación con los combates confirmados"
    )


class InscripcionCreate(BaseModel):
    lista_id: int


class ResultadoCreate(BaseModel):
    ganador_id: Optional[int] = Field(..., description="Participante que gana el combate; null = empate (solo suizo)")
    puntos_batalla1: Optional[PuntosBatalla] = None
    puntos_batalla2: Optional[PuntosBatalla] = None
    notas: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]] = None
