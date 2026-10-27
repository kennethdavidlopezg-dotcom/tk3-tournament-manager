"""FastAPI dependencies that resolve the logged-in user from the Bearer token."""

from fastapi import Depends, Header

from app.database import Db, get_db
from app.schemas.auth import Usuario
from app.services.auth_service import AuthService
from app.services.errores import NoAutenticado


def _token(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization[7:].strip() or None


def usuario_actual(
    authorization: str | None = Header(None), db: Db = Depends(get_db)
) -> Usuario:
    token = _token(authorization)
    if token is None:
        raise NoAutenticado("Inicia sesión para continuar")
    return AuthService.usuario_desde_token(db, token)


def usuario_opcional(
    authorization: str | None = Header(None), db: Db = Depends(get_db)
) -> Usuario | None:
    """None for anonymous visitors; an invalid or expired token still gets 401 so the client refreshes it."""
    token = _token(authorization)
    if token is None:
        return None
    return AuthService.usuario_desde_token(db, token)
