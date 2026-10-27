import pytest
from fastapi.testclient import TestClient

from app.auth import usuario_actual
from app.main import app
from app.schemas.auth import Usuario

client = TestClient(app)


@pytest.fixture
def con_sesion():
    app.dependency_overrides[usuario_actual] = lambda: Usuario(id="u1", email="a@a.com", participante_id=1, nick="a")
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "ruta",
    ["/torneos/1/inscripcion", "/combates/1/reporte", "/combates/1/confirmar", "/combates/1/rechazar"],
)
def test_acciones_sin_sesion_401(ruta):
    assert client.post(ruta, json={"lista_id": 1, "ganador_id": 1}).status_code == 401


def test_puntos_de_batalla_fuera_de_rango_422(con_sesion):
    respuesta = client.post("/combates/1/reporte", json={"ganador_id": 1, "puntos_batalla1": 101})
    assert respuesta.status_code == 422


def test_torneo_con_un_solo_jugador_maximo_422(con_sesion):
    assert client.post("/torneos", json={"nombre": "Copa", "max_jugadores": 1}).status_code == 422


def test_formato_no_disponible_422(con_sesion):
    assert client.post("/torneos", json={"nombre": "Copa", "formato": "doble"}).status_code == 422
