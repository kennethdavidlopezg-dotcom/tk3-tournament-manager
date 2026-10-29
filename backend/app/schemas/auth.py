from typing import Annotated, Optional

from pydantic import BaseModel, StringConstraints

from app.schemas.participante import Nick

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255
    ),
]
Password = Annotated[str, StringConstraints(min_length=6, max_length=72)]


class RegistroCreate(BaseModel):
    email: Email
    password: Password
    nick: Nick


class LoginCreate(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=72)]


class RefreshCreate(BaseModel):
    refresh_token: Annotated[str, StringConstraints(min_length=1)]


class Usuario(BaseModel):
    id: str
    email: str
    participante_id: Optional[int]
    nick: Optional[str]
    es_admin: bool = False


class Sesion(BaseModel):
    access_token: str
    refresh_token: str
    expires_at: int
    usuario: Usuario
