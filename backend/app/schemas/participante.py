from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ParticipanteBase(BaseModel):
    nick: str = Field(..., min_length=1, max_length=100, description="Nickname del participante")
    logo: Optional[str] = Field(None, description="Logo en Base64")
    activo: bool = Field(default=True, description="Estado activo/inactivo")

class ParticipanteCreate(ParticipanteBase):
    pass

class ParticipanteUpdate(BaseModel):
    nick: Optional[str] = Field(None, min_length=1, max_length=100)
    logo: Optional[str] = None
    activo: Optional[bool] = None

class ParticipanteResponse(ParticipanteBase):
    id: int
    fecha_creacion: datetime
    fecha_actualizacion: datetime

    class Config:
        from_attributes = True
