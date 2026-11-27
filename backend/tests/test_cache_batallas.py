import json

import pytest

from app.motor import crear_batalla
from app.schemas.auth import Usuario
from app.schemas.batalla import AccionInput
from app.services import cache_batallas
from app.services.batalla_service import BatallaService
from tests.test_motor import perfil


class DbContada:
    """A battle against the AI in a fake database that counts every statement."""

    def __init__(self):
        self.lecturas = 0
        self.escrituras = 0
        self.estado = crear_batalla(3, [perfil()], [perfil()])

    def uno(self, sql, params=None):
        self.lecturas += 1
        return {"id": params["id"], "combate_id": None, "version": 0, "estado": "en_juego", "estado_json": json.dumps(self.estado)}

    def todos(self, sql, params=None):
        self.lecturas += 1
        if "batalla_bandos" in sql:
            return [{"bando": 1, "usuario_id": "u1"}, {"bando": 2, "usuario_id": None}]
        return []

    def ejecutar(self, sql, params=None):
        self.escrituras += 1
        return 1


@pytest.fixture
def db():
    cache_batallas.olvidar(77)
    yield DbContada()
    cache_batallas.olvidar(77)


JUGADOR = Usuario(id="u1", email="a@a.com", participante_id=1, nick="a", es_admin=False)


def test_la_batalla_se_lee_una_vez_y_trae_las_acciones_del_turno(db):
    primera = BatallaService.vista(db, 77, JUGADOR)
    lecturas = db.lecturas
    segunda = BatallaService.vista(db, 77, JUGADOR)
    assert db.lecturas == lecturas
    assert segunda == primera
    assert primera["acciones"] and all(a["mover"] for a in primera["acciones"].values())
    assert BatallaService.vista(db, 77, None)["acciones"] == {}


def test_una_accion_solo_escribe_y_un_reintento_no_repite(db):
    vista = BatallaService.vista(db, 77, JUGADOR)
    unidad, acciones = next(iter(vista["acciones"].items()))
    accion = AccionInput(accion_id="a" * 8, version=0, tipo="mover", unidad=unidad, destino=acciones["mover"][0])
    lecturas = db.lecturas
    nueva = BatallaService.actuar(db, 77, JUGADOR, accion)
    assert db.lecturas == lecturas and db.escrituras == 2
    assert nueva["version"] == 1
    assert next(u for u in nueva["estado"]["unidades"] if u["id"] == unidad)["posicion"] == acciones["mover"][0]
    BatallaService.actuar(db, 77, JUGADOR, accion)
    assert db.escrituras == 2


def test_la_semilla_no_sale_mientras_se_juega(db):
    assert "semilla" not in BatallaService.vista(db, 77, JUGADOR)["estado"]
