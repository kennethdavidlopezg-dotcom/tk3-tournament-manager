from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.models import EstadoCombate, EstadoTorneo, ModoJuego


class TorneoCreate(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    participante_ids: list[int] = Field(..., min_length=2, description="IDs de participantes activos")
    modo_juego: ModoJuego = ModoJuego.manual


class TorneoResumen(BaseModel):
    id: int
    nombre: str
    estado: EstadoTorneo
    modo_juego: ModoJuego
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
    usuario_id: Optional[str]


class CombateResponse(BaseModel):
    id: int
    ronda: int
    posicion: int
    participante1_id: Optional[int]
    participante2_id: Optional[int]
    ganador_id: Optional[int]
    estado: EstadoCombate
    es_bye: bool
    partida_id: Optional[int] = None


class TorneoDetalle(TorneoResumen):
    participantes: list[ParticipanteInscrito]
    combates: list[CombateResponse]
    total_rondas: int
    ronda_actual: Optional[int] = Field(None, description="Última ronda generada; null sin cuadro")


class ResultadoCreate(BaseModel):
    ganador_id: int = Field(..., description="ID del participante que gana el combate")
