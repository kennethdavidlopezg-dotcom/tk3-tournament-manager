from sqlalchemy import Column, Integer, String, Boolean, DateTime, LargeBinary, func
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Participante(Base):
    __tablename__ = "participantes"

    id = Column(Integer, primary_key=True, index=True)
    nick = Column(String(100), unique=True, nullable=False, index=True)
    logo = Column(LargeBinary, nullable=True)  # Base64 stored as bytes
    activo = Column(Boolean, default=True, nullable=False, index=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow, nullable=False)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    combates_p1 = relationship("Combate", foreign_keys="Combate.participante1_id", back_populates="participante1")
    combates_p2 = relationship("Combate", foreign_keys="Combate.participante2_id", back_populates="participante2")
    combates_ganador = relationship("Combate", foreign_keys="Combate.ganador_id", back_populates="ganador")
    torneos = relationship("ParticipanteTorneo", back_populates="participante")
