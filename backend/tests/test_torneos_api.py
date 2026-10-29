import pytest
from fastapi.testclient import TestClient

from app.auth import usuario_actual
from app.main import app
from app.schemas.auth import Usuario
from app.services.errores import Prohibido
from app.services.torneo_service import TorneoService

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


def test_borrar_torneo_sin_sesion_401():
    assert client.delete("/torneos/1").status_code == 401


class DbTorneo:
    def __init__(self, creador_id):
        self.creador_id = creador_id
        self.ejecutadas = []

    def uno(self, sql, params=None):
        return {"id": params["id"], "creador_id": self.creador_id, "estado": "en_curso"}

    def ejecutar(self, sql, params=None):
        self.ejecutadas.append(sql)


def _usuario(es_admin=False):
    return Usuario(id="u1", email="a@a.com", participante_id=1, nick="a", es_admin=es_admin)


def test_solo_el_creador_borra_el_torneo():
    db = DbTorneo("otro")
    with pytest.raises(Prohibido):
        TorneoService.borrar_torneo(db, 1, _usuario())
    assert db.ejecutadas == []


def test_el_creador_borra_su_torneo_en_curso():
    db = DbTorneo("u1")
    TorneoService.borrar_torneo(db, 1, _usuario())
    assert db.ejecutadas == ["DELETE FROM tk3tm_torneos WHERE id = :id"]


def test_un_administrador_borra_cualquier_torneo():
    db = DbTorneo("otro")
    TorneoService.borrar_torneo(db, 1, _usuario(es_admin=True))
    assert db.ejecutadas == ["DELETE FROM tk3tm_torneos WHERE id = :id"]


class DbCrear:
    def __init__(self):
        self.inscritos = []

    def todos(self, sql, params=None):
        return [
            {"id": 1, "nick": "local", "activo": True, "usuario_id": None},
            {"id": 2, "nick": "cuenta", "activo": True, "usuario_id": "u2"},
        ]

    def uno(self, sql, params=None):
        return {"id": 7}

    def ejecutar(self, sql, params=None):
        self.inscritos = params


def test_los_convocados_con_cuenta_llevan_su_ejercito_predefinido(monkeypatch):
    from app.schemas.torneo import TorneoCreate
    from app.services.lista_service import ListaService

    monkeypatch.setattr(ListaService, "predefinida", lambda db, usuario_id, limite: 40)
    monkeypatch.setattr(TorneoService, "obtener_detalle", lambda db, torneo_id: {"id": torneo_id})
    db = DbCrear()
    TorneoService.crear_torneo(db, TorneoCreate(nombre="Copa", participante_ids=[1, 2]), "u1")
    assert db.inscritos == [
        {"torneo_id": 7, "participante_id": 1, "lista_id": None},
        {"torneo_id": 7, "participante_id": 2, "lista_id": 40},
    ]
