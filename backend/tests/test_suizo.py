import random

import pytest

from app.services.suizo import clasificacion, emparejar, rondas_maximas, rondas_por_defecto


def combate(p1, p2, ganador, pb1=None, pb2=None):
    return {"participante1_id": p1, "participante2_id": p2, "ganador_id": ganador, "puntos_batalla1": pb1, "puntos_batalla2": pb2}


NICKS = {1: "Ana", 2: "Bea", 3: "Carl", 4: "Dani", 5: "Eva"}


@pytest.mark.parametrize("n, rondas", [(2, 1), (3, 2), (4, 2), (5, 3), (8, 3), (9, 4)])
def test_rondas_por_defecto(n, rondas):
    assert rondas_por_defecto(n) == rondas
    assert rondas <= rondas_maximas(n)


def test_puntos_victoria_empate_bye_y_desempates():
    combates = [
        combate(1, 2, 1, 60, 20),
        combate(3, 4, None, 30, 30),
        combate(5, None, 5),
        combate(1, 3, 3, 10, 50),
        combate(2, 5, 2, 45, 40),
    ]
    tabla = {f["participante_id"]: f for f in clasificacion(NICKS, combates)}
    assert (tabla[1]["puntos"], tabla[1]["victorias"], tabla[1]["derrotas"]) == (3, 1, 1)
    assert (tabla[3]["puntos"], tabla[3]["empates"]) == (4, 1)
    assert (tabla[5]["puntos"], tabla[5]["byes"]) == (3, 1)
    # Ana and Bea both have 3 points; Buchholz (rivals' points) breaks it: Ana 3+4, Bea 3+3
    assert tabla[1]["buchholz"] == 7 and tabla[2]["buchholz"] == 6
    assert tabla[1]["posicion"] < tabla[2]["posicion"]
    assert tabla[1]["diferencia"] == 0 and tabla[3]["diferencia"] == 40
    assert [f["posicion"] for f in clasificacion(NICKS, combates)] == [1, 2, 3, 4, 5]


def test_mismo_buchholz_desempata_la_diferencia_de_puntos():
    tabla = clasificacion({1: "A", 2: "B", 3: "C", 4: "D"}, [combate(1, 2, 1, 70, 10), combate(3, 4, 3, 40, 30)])
    assert [f["participante_id"] for f in tabla[:2]] == [1, 3]


def test_emparejar_sigue_la_clasificacion_y_evita_repetir():
    previos = [combate(1, 2, 1), combate(3, 4, 3)]
    assert emparejar([1, 3, 2, 4], previos) == [(1, 3), (2, 4)]
    # 1 and 2 already met: 1 takes the next one
    assert emparejar([1, 2, 3, 4], previos) == [(1, 3), (2, 4)]


def test_bye_al_ultimo_que_no_lo_ha_tenido():
    previos = [combate(5, None, 5), combate(1, 2, 1), combate(3, 4, 3)]
    parejas = emparejar([1, 3, 2, 4, 5], previos)
    assert (4, None) in parejas and len(parejas) == 3


def test_si_no_hay_emparejamiento_sin_repetir_se_repite():
    assert emparejar([1, 2], [combate(1, 2, 1)]) == [(1, 2)]


@pytest.mark.parametrize("n, semilla", [(n, s) for n in range(2, 33) for s in range(5)])
def test_rondas_por_defecto_sin_repeticiones(n, semilla):
    """Every player in every round once, and no rematch within the default number of rounds."""
    rng = random.Random(semilla)
    ids = list(range(1, n + 1))
    nicks = {i: f"J{i}" for i in ids}
    combates = []
    for _ in range(rondas_por_defecto(n)):
        orden = [f["participante_id"] for f in clasificacion(nicks, combates)]
        ronda = emparejar(orden, combates)
        assert sorted(p for par in ronda for p in par if p is not None) == ids
        for p1, p2 in ronda:
            combates.append(combate(p1, p2, p1 if p2 is None else rng.choice([p1, p2, None])))
    jugados = [frozenset((c["participante1_id"], c["participante2_id"])) for c in combates if c["participante2_id"]]
    assert len(jugados) == len(set(jugados))
    assert sum(1 for c in combates if c["participante2_id"] is None) == (n % 2) * rondas_por_defecto(n)
