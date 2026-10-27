from datetime import date, datetime
from typing import Annotated, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.models import EstadoCombate, EstadoTorneo, Formato, ModoJuego
from app.schemas.unidad import Edicion

PuntosBatalla = Annotated[int, Field(ge=0, le=100)]


class TorneoCreate(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    descripcion: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]] = None
    formato: Formato = Formato.eliminacion
    edicion: Edicion = "10e"
    limite_puntos: int = Field(2000, ge=1, le=10000, description="Puntos máximos de las listas inscritas")
    max_jugadores: Optional[int] = Field(None, ge=2, le=256)
    fecha_inicio: Optional[date] = None
    participante_ids: list[int] = Field(
        default_factory=list, description="Jugadores locales que inscribe el organizador (sin lista)"
    )
    modo_juego: ModoJuego = ModoJuego.manual


class TorneoResumen(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str]
    formato: Formato
    edicion: Edicion
    limite_puntos: int
    max_jugadores: Optional[int]
    fecha_inicio: Optional[date]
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
    partida_id: Optional[int] = None


class TorneoDetalle(TorneoResumen):
    participantes: list[ParticipanteInscrito]
    combates: list[CombateResponse]
    total_rondas: int
    ronda_actual: Optional[int] = Field(None, description="Última ronda generada; null sin cuadro")


class InscripcionCreate(BaseModel):
    lista_id: int


class ResultadoCreate(BaseModel):
    ganador_id: int = Field(..., description="ID del participante que gana el combate")
    puntos_batalla1: Optional[PuntosBatalla] = None
    puntos_batalla2: Optional[PuntosBatalla] = None
    notas: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]] = None
