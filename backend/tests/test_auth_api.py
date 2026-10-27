from fastapi.testclient import TestClient

from app.main import app
from app.schemas.auth import Usuario
from app.services.auth_service import AuthService
from app.services.errores import NoAutenticado

client = TestClient(app)


def test_yo_sin_token_401():
    assert client.get("/auth/yo").status_code == 401


def test_yo_con_token_valido(monkeypatch):
    usuario = Usuario(id="u1", email="a@a.com", participante_id=7, nick="goku")
    monkeypatch.setattr(AuthService, "usuario_desde_token", staticmethod(lambda db, token: usuario))
    respuesta = client.get("/auth/yo", headers={"Authorization": "Bearer abc"})
    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == "u1"


def test_registro_password_corta_422():
    respuesta = client.post("/auth/registro", json={"email": "a@a.com", "password": "123", "nick": "goku"})
    assert respuesta.status_code == 422


def test_login_credenciales_malas_401(monkeypatch):
    def falla(supabase, email, password):
        raise NoAutenticado("Email o contraseña incorrectos")

    monkeypatch.setattr(AuthService, "iniciar_sesion", staticmethod(falla))
    respuesta = client.post("/auth/login", json={"email": "a@a.com", "password": "secreta"})
    assert respuesta.status_code == 401


def test_token_caducado_en_lectura_publica_401(monkeypatch):
    # An expired token must not silently downgrade a player to spectator: 401 lets the client refresh
    def caducado(db, token):
        raise NoAutenticado("Sesión no válida o caducada")

    monkeypatch.setattr(AuthService, "usuario_desde_token", staticmethod(caducado))
    respuesta = client.get("/partidas/1", headers={"Authorization": "Bearer caducado"})
    assert respuesta.status_code == 401
