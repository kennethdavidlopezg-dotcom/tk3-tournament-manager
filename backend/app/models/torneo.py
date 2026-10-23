from sqlalchemy import Column, Integer, String, Enum, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
import enum

class EstadoTorneo(str, enum.Enum):
    en_curso = "en_curso"
    finalizado = "finalizado"

class Torneo(Base):
    __tablename__ = "torneos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(255), nullable=False)
    estado = Column(Enum(EstadoTorneo), default=EstadoTorneo.en_curso, nullable=False, index=True)
    ganador_id = Column(Integer, ForeignKey("participantes.id"), nullable=True, index=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow, nullable=False)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    participantes = relationship("ParticipanteTorneo", back_populates="torneo", cascade="all, delete-orphan")
    combates = relationship("Combate", back_populates="torneo", cascade="all, delete-orphan")
    ganador = relationship("Participante", foreign_keys=[ganador_id])
