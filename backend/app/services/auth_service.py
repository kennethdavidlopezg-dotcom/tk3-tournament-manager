from supabase import Client
from supabase_auth.errors import AuthApiError, AuthError

from app.database import cliente_auth
from app.schemas.auth import Sesion, Usuario
from app.services.errores import Conflicto, NoAutenticado


class AuthService:
    @staticmethod
    def registrar(supabase: Client, email: str, password: str, nick: str) -> Sesion:
        if supabase.table("participantes").select("id").eq("nick", nick).execute().data:
            raise ValueError(f"El nick '{nick}' ya existe")
        try:
            # Created already confirmed, so no confirmation email is needed
            creado = supabase.auth.admin.create_user(
                {"email": email, "password": password, "email_confirm": True}
            )
        except AuthApiError as e:
            if e.code == "email_exists" or "already" in str(e).lower():
                raise Conflicto("Ya existe una cuenta con ese email")
            raise ValueError(str(e))

        usuario_id = creado.user.id
        try:
            supabase.table("participantes").insert({"nick": nick, "usuario_id": usuario_id}).execute()
        except Exception as e:
            supabase.auth.admin.delete_user(usuario_id)
            if "duplicate key" in str(e).lower() or "unique" in str(e).lower():
                raise ValueError(f"El nick '{nick}' ya existe")
            raise
        return AuthService.iniciar_sesion(supabase, email, password)

    @staticmethod
    def iniciar_sesion(supabase: Client, email: str, password: str) -> Sesion:
        try:
            respuesta = cliente_auth().auth.sign_in_with_password({"email": email, "password": password})
        except AuthError:
            raise NoAutenticado("Email o contraseña incorrectos")
        return _sesion(supabase, respuesta.session)

    @staticmethod
    def refrescar(supabase: Client, refresh_token: str) -> Sesion:
        try:
            respuesta = cliente_auth().auth.refresh_session(refresh_token)
        except AuthError:
            raise NoAutenticado("La sesión ha caducado; vuelve a iniciar sesión")
        if respuesta.session is None:
            raise NoAutenticado("La sesión ha caducado; vuelve a iniciar sesión")
        return _sesion(supabase, respuesta.session)

    @staticmethod
    def usuario_desde_token(supabase: Client, token: str) -> Usuario:
        try:
            respuesta = supabase.auth.get_user(token)
        except AuthError:
            raise NoAutenticado("Sesión no válida o caducada")
        if respuesta is None or respuesta.user is None:
            raise NoAutenticado("Sesión no válida o caducada")
        return _usuario(supabase, respuesta.user.id, respuesta.user.email)


def _sesion(supabase: Client, sesion) -> Sesion:
    return Sesion(
        access_token=sesion.access_token,
        refresh_token=sesion.refresh_token,
        expires_at=sesion.expires_at,
        usuario=_usuario(supabase, sesion.user.id, sesion.user.email),
    )


def _usuario(supabase: Client, usuario_id: str, email: str | None) -> Usuario:
    data = supabase.table("participantes").select("id, nick").eq("usuario_id", usuario_id).execute().data
    participante = data[0] if data else None
    return Usuario(
        id=usuario_id,
        email=email or "",
        participante_id=participante["id"] if participante else None,
        nick=participante["nick"] if participante else None,
    )
