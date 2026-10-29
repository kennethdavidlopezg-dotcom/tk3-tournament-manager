import pytest

from app.services.errores import Conflicto
from app.services.participante_service import ParticipanteService
from app.services.permisos import lados_controlados, puede_editar_participante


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
        self.borrado = False

    def uno(self, sql, params=None):
        if "FROM tk3tm_participantes" in sql:
            return self.participante
        return {"id": 1} if any(t in sql for t in self.referencias) else None

    def ejecutar(self, sql, params=None):
        self.borrado = True


def test_el_jugador_de_una_cuenta_no_se_borra():
    db = DbJugador({"id": 1, "usuario_id": "u1"})
    with pytest.raises(Conflicto):
        ParticipanteService.eliminar_participante(db, 1)
    assert not db.borrado


@pytest.mark.parametrize("tabla", ["tk3tm_participante_torneo", "tk3tm_batalla_bandos"])
def test_un_jugador_con_historial_no_se_borra(tabla):
    db = DbJugador({"id": 1, "usuario_id": None}, (tabla,))
    with pytest.raises(Conflicto):
        ParticipanteService.eliminar_participante(db, 1)


def test_un_jugador_local_sin_historial_se_borra():
    db = DbJugador({"id": 1, "usuario_id": None})
    assert ParticipanteService.eliminar_participante(db, 1)
    assert db.borrado
