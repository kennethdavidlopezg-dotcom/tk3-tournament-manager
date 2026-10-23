import json

from app.services.partida_service import construir_vista


def _personaje(id_):
    return {
        "id": id_,
        "nombre": f"Guerrero{id_}",
        "imagen": f"img{id_}",
        "raza": "Saiyan",
        "ki": float(id_),
        "ki_texto": str(id_),
        "nivel": 1,
        "transformacion_nombre": None,
        "transformacion_imagen": None,
        "transformacion_ki": None,
        "transformacion_ki_texto": None,
    }


def _datos(carta2_elegida=None):
    personajes = {p: _personaje(p) for p in range(101, 111)}
    cartas = [
        {"id": i + 1, "lado": 1 if i < 5 else 2, "personaje_id": 101 + i, "usada": False} for i in range(10)
    ]
    manos = [
        {
            "numero": 1,
            "carta1_id": 1,
            "carta2_id": 6,
            "transforma1": False,
            "transforma2": False,
            "ki1": 101.0,
            "ki2": 106.0,
            "ganador_lado": 2,
            "estado": "resuelta",
        },
        {
            "numero": 2,
            "carta1_id": None,
            "carta2_id": carta2_elegida,
            "transforma1": False,
            "transforma2": False,
            "ki1": None,
            "ki2": 110.0 if carta2_elegida else None,
            "ganador_lado": None,
            "estado": "pendiente",
        },
    ]
    for c in cartas:
        c["usada"] = c["id"] in (1, 6, carta2_elegida)
    partida = {
        "id": 1,
        "combate_id": 3,
        "torneo_id": 2,
        "estado": "en_juego",
        "mano_actual": 2,
        "puntos1": 0,
        "puntos2": 1,
        "transformacion_usada1": False,
        "transformacion_usada2": False,
        "ganador_lado": None,
        "motivo_fin": None,
    }
    participantes = [{"id": 11, "nick": "A", "logo": None}, {"id": 12, "nick": "B", "logo": None}]
    return partida, cartas, manos, personajes, participantes


def test_espectador_no_ve_mazos():
    vista = construir_vista(*_datos(), mis_lados=[])
    assert vista["lados"][0]["mazo"] is None
    assert vista["lados"][1]["mazo"] is None


def test_jugador_ve_solo_su_mazo():
    vista = construir_vista(*_datos(), mis_lados=[1])
    assert len(vista["lados"][0]["mazo"]) == 5
    assert vista["lados"][1]["mazo"] is None


def test_carta_pendiente_oculta():
    vista = construir_vista(*_datos(carta2_elegida=10), mis_lados=[1])
    assert vista["lados"][1]["ha_elegido"] is True
    assert vista["lados"][0]["ha_elegido"] is False
    assert [m["numero"] for m in vista["manos"]] == [1]
    serializada = json.dumps(vista)
    assert "Guerrero110" not in serializada
    assert "110" not in serializada


def test_hot_seat_ve_ambos():
    vista = construir_vista(*_datos(), mis_lados=[1, 2])
    assert len(vista["lados"][0]["mazo"]) == 5
    assert len(vista["lados"][1]["mazo"]) == 5
    assert vista["mis_lados"] == [1, 2]
