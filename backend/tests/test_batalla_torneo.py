import pytest

from app.motor import crear_batalla
from app.services import batalla_service as servicio
from app.services.errores import Conflicto
from app.services.torneo_service import TorneoService
from tests.test_motor import perfil


class DbFalsa:
    def __init__(self, formato="eliminacion"):
        self.formato = formato

    def uno(self, sql, params=None):
        return {"id": params["id"], "torneo_id": 9, "estado": "pendiente", "formato": self.formato}


@pytest.fixture
def llamadas(monkeypatch):
    registro = []
    monkeypatch.setattr(servicio, "_bandos", lambda db, i: [{"bando": 1, "participante_id": 10}, {"bando": 2, "participante_id": 20}])
    monkeypatch.setattr(TorneoService, "resolver_combate", staticmethod(lambda db, c, g, d: registro.append(("confirmado", g, d))))
    monkeypatch.setattr(TorneoService, "reportar_resultado", staticmethod(lambda db, c, g, d: registro.append(("reportado", g, d))))
    return registro


def final(ganador, motivo, puntos=(20, 20)):
    estado = crear_batalla(3, [perfil()], [perfil()])
    estado.update(estado="finalizada", ganador=ganador, motivo_fin=motivo, puntos=list(puntos))
    return estado


def test_victoria_por_puntos_confirma_el_combate(llamadas):
    servicio._cerrar_combate(DbFalsa(), {"id": 1, "combate_id": 5}, final(2, "rondas", (15, 30)), "u1")
    tipo, ganador, detalles = llamadas[0]
    assert (tipo, ganador) == ("confirmado", 20)
    assert (detalles["puntos_batalla1"], detalles["puntos_batalla2"], detalles["reportado_por"]) == (15, 30, None)


def test_empate_se_desempata_porque_el_ko_necesita_ganador(llamadas):
    servicio._cerrar_combate(DbFalsa(), {"id": 1, "combate_id": 5}, final(None, "rondas"), "u1")
    tipo, ganador, detalles = llamadas[0]
    assert tipo == "confirmado" and ganador in (10, 20) and "desempate" in detalles["notas"]


def test_empate_en_suizo_se_queda_en_empate(llamadas):
    servicio._cerrar_combate(DbFalsa("suizo"), {"id": 1, "combate_id": 5}, final(None, "rondas"), "u1")
    tipo, ganador, detalles = llamadas[0]
    assert (tipo, ganador) == ("confirmado", None) and "desempate" not in detalles["notas"]


def test_victoria_por_desconexion_solo_se_reporta(llamadas):
    servicio._cerrar_combate(DbFalsa(), {"id": 1, "combate_id": 5}, final(1, "desconexion"), "u1")
    assert llamadas[0][:2] == ("reportado", 10) and llamadas[0][2]["reportado_por"] == "u1"


def test_combate_ya_decidido_por_el_organizador_no_falla(monkeypatch, llamadas):
    def ya_decidido(db, c, g, d):
        raise Conflicto("Este combate ya tiene ganador")

    monkeypatch.setattr(TorneoService, "resolver_combate", staticmethod(ya_decidido))
    servicio._cerrar_combate(DbFalsa(), {"id": 1, "combate_id": 5}, final(1, "abandono"), "u1")
