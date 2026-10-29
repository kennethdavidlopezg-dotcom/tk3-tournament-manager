import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.auth import Usuario
from app.schemas.batalla import AccionInput
from app.services.batalla_service import BatallaService
from app.services.errores import Conflicto, Prohibido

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


class DbBatalla:
    def __init__(self, combate_id=None):
        self.combate_id = combate_id
        self.borrada = False

    def uno(self, sql, params=None):
        return {"id": params["id"], "combate_id": self.combate_id}

    def todos(self, sql, params=None):
        return [{"bando": 1, "usuario_id": "u1"}, {"bando": 2, "usuario_id": "u2"}]

    def ejecutar(self, sql, params=None):
        self.borrada = True


def _jugador(uid, es_admin=False):
    return Usuario(id=uid, email="a@a.com", participante_id=1, nick="a", es_admin=es_admin)


def test_un_jugador_borra_su_batalla_de_entrenamiento():
    db = DbBatalla()
    BatallaService.borrar(db, 1, _jugador("u2"))
    assert db.borrada


def test_un_ajeno_no_borra_la_batalla_pero_un_admin_si():
    db = DbBatalla()
    with pytest.raises(Prohibido):
        BatallaService.borrar(db, 1, _jugador("u3"))
    BatallaService.borrar(db, 1, _jugador("u3", es_admin=True))
    assert db.borrada


def test_la_batalla_de_un_torneo_no_se_borra_sola():
    with pytest.raises(Conflicto):
        BatallaService.borrar(DbBatalla(combate_id=5), 1, _jugador("u1", es_admin=True))
