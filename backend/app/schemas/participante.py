from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Nick = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class ParticipanteBase(BaseModel):
    nick: Nick = Field(..., description="Nickname del participante")
    logo: Optional[str] = Field(None, description="Logo en Base64")
    activo: bool = Field(default=True, description="Estado activo/inactivo")

class ParticipanteCreate(ParticipanteBase):
    pass

class ParticipanteUpdate(BaseModel):
    nick: Optional[Nick] = None
    logo: Optional[str] = None
    activo: Optional[bool] = None

    @field_validator("nick", "activo")
    @classmethod
    def no_nulo(cls, v):
        # Only runs when the field is sent; null is not allowed for required DB columns
        if v is None:
            raise ValueError("no puede ser null")
        return v

class ParticipanteResponse(ParticipanteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: Optional[str] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
