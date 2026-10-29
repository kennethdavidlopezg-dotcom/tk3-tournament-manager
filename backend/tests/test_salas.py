import asyncio

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import salas as modulo
from app.services.batalla_service import BatallaService
from app.services.salas import Salas


class SocketFalso:
    def __init__(self):
        self.recibidos = []

    async def send_json(self, mensaje):
        self.recibidos.append(mensaje)


def test_presencia_y_ausencia_por_bando(monkeypatch):
    reloj = [100.0]
    monkeypatch.setattr(modulo.time, "monotonic", lambda: reloj[0])
    s = Salas()
    jugador1, jugador2 = SocketFalso(), SocketFalso()

    async def escenario():
        await s.entrar(7, jugador1, (1,))
        await s.entrar(7, jugador2, (2,))
        assert s.presentes(7) == {1, 2}
        assert s.segundos_ausente(7, 2) == 0
        await s.salir(7, jugador2)
        reloj[0] += 30
        assert s.presentes(7) == {1}
        assert s.segundos_ausente(7, 2) == 30

    asyncio.run(escenario())
    assert jugador1.recibidos[-1] == {"tipo": "presencia", "presentes": [1]}


def test_bando_nunca_visto_cuenta_desde_ahora(monkeypatch):
    reloj = [50.0]
    monkeypatch.setattr(modulo.time, "monotonic", lambda: reloj[0])
    s = Salas()
    assert s.segundos_ausente(3, 2) == 0
    reloj[0] += 10
    assert s.segundos_ausente(3, 2) == 10


@pytest.fixture
def sin_base(monkeypatch):
    monkeypatch.setattr(BatallaService, "bandos_de", staticmethod(lambda db, batalla_id, usuario: ()))


def test_websocket_avisa_de_nuevas_versiones(sin_base):
    with TestClient(app) as client, client.websocket_connect("/batallas/9/ws") as ws:
        assert ws.receive_json() == {"tipo": "presencia", "presentes": []}
        modulo.salas.avisar(9, 4)
        assert ws.receive_json() == {"tipo": "version", "version": 4}


def test_websocket_con_token_invalido_se_cierra(sin_base):
    from starlette.websockets import WebSocketDisconnect

    with TestClient(app) as client:
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect("/batallas/9/ws?token=malo") as ws:
                ws.receive_json()


def test_websocket_del_torneo_avisa_de_cambios():
    with TestClient(app) as client, client.websocket_connect("/torneos/5/ws") as ws:
        assert ws.receive_json() == {"tipo": "presencia", "presentes": []}
        modulo.avisar_torneo({"id": 5})
        assert ws.receive_json() == {"tipo": "cambio"}
