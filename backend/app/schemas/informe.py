from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models import EstadoTorneo


class EstadisticaParticipante(BaseModel):
    id: int
    nick: str
    logo: Optional[str]
    activo: bool
    torneos_jugados: int
    torneos_ganados: int
    combates: int
    victorias: int
    derrotas: int


class CombateHistorial(BaseModel):
    id: int
    ronda: int
    posicion: int
    participante1_nick: str
    participante2_nick: str
    ganador_nick: Optional[str]  # null = empate (suizo)
    fecha: datetime


class HistorialTorneo(BaseModel):
    torneo_id: int
    nombre: str
    estado: EstadoTorneo
    total_rondas: int
    combates: list[CombateHistorial]
