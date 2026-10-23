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
