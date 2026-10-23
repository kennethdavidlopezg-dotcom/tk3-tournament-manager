from fastapi import APIRouter, Depends
from supabase import Client

from app.auth import usuario_actual
from app.database import get_supabase
from app.schemas.auth import LoginCreate, RefreshCreate, RegistroCreate, Sesion, Usuario
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/registro", response_model=Sesion, status_code=201)
def registro(datos: RegistroCreate, supabase: Client = Depends(get_supabase)):
    """Crear una cuenta y su participante vinculado; devuelve la sesión iniciada"""
    return AuthService.registrar(supabase, datos.email, datos.password, datos.nick)


@router.post("/login", response_model=Sesion)
def login(datos: LoginCreate, supabase: Client = Depends(get_supabase)):
    """Iniciar sesión con email y contraseña"""
    return AuthService.iniciar_sesion(supabase, datos.email, datos.password)


@router.post("/refresh", response_model=Sesion)
def refresh(datos: RefreshCreate, supabase: Client = Depends(get_supabase)):
    """Renovar la sesión con el refresh token"""
    return AuthService.refrescar(supabase, datos.refresh_token)


@router.get("/yo", response_model=Usuario)
def yo(usuario: Usuario = Depends(usuario_actual)):
    """Usuario de la sesión actual"""
    return usuario
