import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.batalla import AccionInput

client = TestClient(app)


@pytest.mark.parametrize("ruta", ["/batallas/entrenamiento", "/batallas/1/acciones"])
def test_acciones_sin_sesion_401(ruta):
    assert client.post(ruta, json={}).status_code == 401


def test_listar_sin_sesion_401():
    assert client.get("/batallas").status_code == 401


def test_accion_rechaza_tipos_desconocidos():
    with pytest.raises(ValueError):
        AccionInput(accion_id="12345678", version=0, tipo="teletransportar")
    with pytest.raises(ValueError):
        AccionInput(accion_id="12345678", version=0, tipo="mover", unidad="1-1", destino=[1, 2, 3])
