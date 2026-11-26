import pytest

from app.services.errores import Conflicto
from app.services.participante_service import ParticipanteService
from app.services.permisos import lados_controlados, puede_editar_participante
from app.services.torneo_service import TorneoService, _ganador_directo


def test_jugador_vinculado_controla_su_lado():
    assert lados_controlados("u1", "u1", "u2", "c") == {1}


def test_creador_controla_dos_locales():
    assert lados_controlados("c", None, None, "c") == {1, 2}


def test_creador_controla_solo_el_lado_local():
    assert lados_controlados("c", "u1", None, "c") == {2}


def test_ajeno_no_controla_nada():
    assert lados_controlados("x", "u1", "u2", "c") == set()


def test_sin_creador_los_locales_no_son_de_nadie():
    assert lados_controlados("c", None, None, None) == set()


def test_participante_local_lo_edita_cualquiera():
    assert puede_editar_participante("u1", {"usuario_id": None}) is True


def test_participante_ajeno_no_se_edita():
    assert puede_editar_participante("u1", {"usuario_id": "u2"}) is False


class DbJugador:
    def __init__(self, participante, referencias=()):
        self.participante = participante
        self.referencias = referencias
        self.escrituras = []

    def uno(self, sql, params=None):
        if "FROM tk3tm_participantes" in sql:
            return self.participante
        return {"id": 1} if any(t in sql for t in self.referencias) else None

    def ejecutar(self, sql, params=None):
        self.escrituras.append(sql)

    @property
    def borrado(self):
        return any(s.startswith("DELETE FROM tk3tm_participantes") for s in self.escrituras)


def test_el_jugador_de_una_cuenta_no_se_borra():
    db = DbJugador({"id": 1, "usuario_id": "u1"})
    with pytest.raises(Conflicto):
        ParticipanteService.eliminar_participante(db, 1)
    assert not db.escrituras


@pytest.mark.parametrize("tabla", ["tk3tm_combates", "tk3tm_batalla_bandos"])
def test_un_jugador_con_historial_queda_eliminado_y_descalificado(tabla, monkeypatch):
    descalificados = []
    monkeypatch.setattr(TorneoService, "descalificar", staticmethod(lambda db, i: descalificados.append(i)))
    db = DbJugador({"id": 1, "usuario_id": None}, (tabla,))
    assert ParticipanteService.eliminar_participante(db, 1)
    assert not db.borrado
    assert any("SET eliminado = TRUE" in s for s in db.escrituras)
    assert descalificados == [1]


def test_un_jugador_local_sin_historial_se_borra():
    db = DbJugador({"id": 1, "usuario_id": None})
    assert ParticipanteService.eliminar_participante(db, 1)
    assert db.borrado


@pytest.mark.parametrize(
    ("p1", "p2", "ganador"), [(1, None, 1), (1, 2, None), (1, 2, 1), (2, 1, 1)], ids=["bye", "normal", "p2-fuera", "p1-fuera"]
)
def test_un_eliminado_pierde_al_crear_la_ronda(p1, p2, ganador):
    eliminados = {2} if ganador is not None and p2 is not None else set()
    assert _ganador_directo(p1, p2, eliminados) == ganador
