import hashlib
import os
import secrets
import time
import uuid

import bcrypt
import jwt

from app.database import Db, es_duplicado
from app.schemas.auth import Sesion, Usuario
from app.services.errores import Conflicto, NoAutenticado

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise ValueError("JWT_SECRET must be set in environment variables")

DURACION_ACCESO = 3600  # seconds
DURACION_REFRESCO_DIAS = 30
# Accounts that administer the app (delete any tournament or battle), from ADMIN_EMAILS
ADMINS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}

# A refreshed token still works this long, so parallel requests that all got a 401 can refresh at once
GRACIA_REFRESCO = 10  # seconds


class AuthService:
    @staticmethod
    def registrar(db: Db, email: str, password: str, nick: str) -> Sesion:
        if db.uno("SELECT id FROM tk3tm_participantes WHERE nick = :nick", {"nick": nick}):
            raise ValueError(f"El nick '{nick}' ya existe")
        usuario_id = str(uuid.uuid4())
        try:
            db.ejecutar(
                "INSERT INTO tk3tm_usuarios (id, email, password_hash) VALUES (:id, :email, :hash)",
                {"id": usuario_id, "email": email, "hash": _hash_password(password)},
            )
        except Exception as e:
            if es_duplicado(e):
                raise Conflicto("Ya existe una cuenta con ese email")
            raise
        try:
            db.ejecutar(
                "INSERT INTO tk3tm_participantes (nick, usuario_id) VALUES (:nick, :usuario_id)",
                {"nick": nick, "usuario_id": usuario_id},
            )
        except Exception as e:
            db.ejecutar("DELETE FROM tk3tm_usuarios WHERE id = :id", {"id": usuario_id})
            if es_duplicado(e):
                raise ValueError(f"El nick '{nick}' ya existe")
            raise
        return _nueva_sesion(db, usuario_id)

    @staticmethod
    def iniciar_sesion(db: Db, email: str, password: str) -> Sesion:
        usuario = db.uno("SELECT id, password_hash FROM tk3tm_usuarios WHERE email = :email", {"email": email})
        clave = password.encode()
        if usuario is None or len(clave) > 72 or not bcrypt.checkpw(clave, usuario["password_hash"].encode()):
            raise NoAutenticado("Email o contraseña incorrectos")
        return _nueva_sesion(db, usuario["id"])

    @staticmethod
    def refrescar(db: Db, refresh_token: str) -> Sesion:
        token_hash = _hash_token(refresh_token)
        sesion = db.uno(
            "SELECT usuario_id FROM tk3tm_sesiones WHERE token_hash = :hash AND expira_en > CURRENT_TIMESTAMP(6)",
            {"hash": token_hash},
        )
        if sesion is None:
            raise NoAutenticado("La sesión ha caducado; vuelve a iniciar sesión")
        # Rotation: the old token expires after a short grace period
        db.ejecutar(
            "UPDATE tk3tm_sesiones SET expira_en = LEAST(expira_en, CURRENT_TIMESTAMP(6) + INTERVAL :gracia SECOND) "
            "WHERE token_hash = :hash",
            {"gracia": GRACIA_REFRESCO, "hash": token_hash},
        )
        return _nueva_sesion(db, sesion["usuario_id"])

    @staticmethod
    def usuario_desde_token(db: Db, token: str) -> Usuario:
        try:
            datos = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})
        except jwt.PyJWTError:
            raise NoAutenticado("Sesión no válida o caducada")
        usuario = _usuario_reciente(db, datos["sub"])
        if usuario is None:
            raise NoAutenticado("Sesión no válida o caducada")
        return usuario


# Every request checks its user; with a remote database a short memory saves a round trip each time
_RECIENTES: dict[str, tuple[float, Usuario]] = {}
_VIGENCIA = 60


def _usuario_reciente(db: Db, usuario_id: str) -> Usuario | None:
    guardado = _RECIENTES.get(usuario_id)
    if guardado and time.monotonic() - guardado[0] < _VIGENCIA:
        return guardado[1]
    usuario = _usuario(db, usuario_id)
    if usuario is not None:
        _RECIENTES[usuario_id] = (time.monotonic(), usuario)
    return usuario


def olvidar_usuarios() -> None:
    """A player profile changed (nick, linked account): users are read again on their next request."""
    _RECIENTES.clear()


def _hash_password(password: str) -> str:
    clave = password.encode()
    if len(clave) > 72:
        raise ValueError("La contraseña no puede superar 72 bytes")
    return bcrypt.hashpw(clave, bcrypt.gensalt()).decode()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _nueva_sesion(db: Db, usuario_id: str) -> Sesion:
    usuario = _usuario(db, usuario_id)
    if usuario is None:
        raise NoAutenticado("La sesión ha caducado; vuelve a iniciar sesión")
    expira = int(time.time()) + DURACION_ACCESO
    access_token = jwt.encode({"sub": usuario_id, "email": usuario.email, "exp": expira}, JWT_SECRET, algorithm="HS256")
    refresh_token = secrets.token_urlsafe(32)
    db.ejecutar(
        "DELETE FROM tk3tm_sesiones WHERE usuario_id = :usuario_id AND expira_en <= CURRENT_TIMESTAMP(6)",
        {"usuario_id": usuario_id},
    )
    db.ejecutar(
        "INSERT INTO tk3tm_sesiones (usuario_id, token_hash, expira_en) "
        "VALUES (:usuario_id, :hash, CURRENT_TIMESTAMP(6) + INTERVAL :dias DAY)",
        {"usuario_id": usuario_id, "hash": _hash_token(refresh_token), "dias": DURACION_REFRESCO_DIAS},
    )
    return Sesion(access_token=access_token, refresh_token=refresh_token, expires_at=expira, usuario=usuario)


def _usuario(db: Db, usuario_id: str) -> Usuario | None:
    fila = db.uno(
        "SELECT u.id, u.email, p.id AS participante_id, p.nick FROM tk3tm_usuarios u "
        "LEFT JOIN tk3tm_participantes p ON p.usuario_id = u.id WHERE u.id = :id",
        {"id": usuario_id},
    )
    return Usuario(**fila, es_admin=fila["email"] in ADMINS) if fila else None
