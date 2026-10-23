from sqlalchemy import Column, Integer, String, Enum, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
import enum

class EstadoCombate(str, enum.Enum):
    pendiente = "pendiente"
    finalizado = "finalizado"

class Combate(Base):
    __tablename__ = "combates"

    id = Column(Integer, primary_key=True, index=True)
    torneo_id = Column(Integer, ForeignKey("torneos.id", ondelete="CASCADE"), nullable=False, index=True)
    ronda = Column(Integer, nullable=False)
    posicion = Column(Integer, nullable=False)
    participante1_id = Column(Integer, ForeignKey("participantes.id", ondelete="SET NULL"), nullable=True)
    participante2_id = Column(Integer, ForeignKey("participantes.id", ondelete="SET NULL"), nullable=True)
    ganador_id = Column(Integer, ForeignKey("participantes.id", ondelete="SET NULL"), nullable=True, index=True)
    estado = Column(Enum(EstadoCombate), default=EstadoCombate.pendiente, nullable=False, index=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow, nullable=False)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Constraints
    __table_args__ = (
        UniqueConstraint('torneo_id', 'ronda', 'posicion', name='unique_combate_posicion'),
    )

    # Relationships
    torneo = relationship("Torneo", back_populates="combates")
    participante1 = relationship("Participante", foreign_keys=[participante1_id], back_populates="combates_p1")
    participante2 = relationship("Participante", foreign_keys=[participante2_id], back_populates="combates_p2")
    ganador = relationship("Participante", foreign_keys=[ganador_id], back_populates="combates_ganador")
