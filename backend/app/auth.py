"""FastAPI dependencies that resolve the logged-in user from the Bearer token."""

from fastapi import Depends, Header
from supabase import Client

from app.database import get_supabase
from app.schemas.auth import Usuario
from app.services.auth_service import AuthService
from app.services.errores import NoAutenticado


def _token(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization[7:].strip() or None


def usuario_actual(
    authorization: str | None = Header(None), supabase: Client = Depends(get_supabase)
) -> Usuario:
    token = _token(authorization)
    if token is None:
        raise NoAutenticado("Inicia sesión para continuar")
    return AuthService.usuario_desde_token(supabase, token)


def usuario_opcional(
    authorization: str | None = Header(None), supabase: Client = Depends(get_supabase)
) -> Usuario | None:
    token = _token(authorization)
    if token is None:
        return None
    try:
        return AuthService.usuario_desde_token(supabase, token)
    except NoAutenticado:
        return None
