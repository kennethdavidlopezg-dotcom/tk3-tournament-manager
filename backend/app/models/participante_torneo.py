from sqlalchemy import Column, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class ParticipanteTorneo(Base):
    __tablename__ = "participante_torneo"

    id = Column(Integer, primary_key=True, index=True)
    torneo_id = Column(Integer, ForeignKey("torneos.id", ondelete="CASCADE"), nullable=False, index=True)
    participante_id = Column(Integer, ForeignKey("participantes.id", ondelete="CASCADE"), nullable=False, index=True)
    fecha_inscripcion = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    torneo = relationship("Torneo", back_populates="participantes")
    participante = relationship("Participante", back_populates="torneos")
