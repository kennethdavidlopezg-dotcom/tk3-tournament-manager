import random

import pytest

from app.services.bracket import (
    generar_primera_ronda,
    posiciones_bye,
    siguiente_ronda,
    tamano_cuadro,
    total_rondas,
)


@pytest.mark.parametrize("n, tamano, rondas", [(2, 2, 1), (3, 4, 2), (4, 4, 2), (5, 8, 3), (7, 8, 3), (8, 8, 3), (9, 16, 4)])
def test_tamano_y_rondas(n, tamano, rondas):
    assert tamano_cuadro(n) == tamano
    assert total_rondas(n) == rondas


@pytest.mark.parametrize("n", range(2, 33))
def test_primera_ronda_usa_a_todos_una_vez(n):
    ids = list(range(1, n + 1))
    ronda = generar_primera_ronda(ids, random.Random(n))

    usados = [p for combate in ronda for p in combate if p is not None]
    assert sorted(usados) == ids
    assert len(ronda) == tamano_cuadro(n) // 2
    assert sum(1 for _, p2 in ronda if p2 is None) == tamano_cuadro(n) - n
    assert all(p1 is not None for p1, _ in ronda)


def test_byes_repartidos_entre_mitades():
    # 5 participants in an 8 bracket: 3 BYEs over 4 fights -> both halves get BYEs
    byes = posiciones_bye(4, 3)
    assert len(byes) == 3
    assert any(i < 2 for i in byes) and any(i >= 2 for i in byes)


def test_es_aleatorio():
    ids = list(range(1, 9))
    assert generar_primera_ronda(ids, random.Random(1)) != generar_primera_ronda(ids, random.Random(2))


def test_minimo_dos_participantes():
    with pytest.raises(ValueError):
        generar_primera_ronda([1])


def test_siguiente_ronda_respeta_orden():
    assert siguiente_ronda([4, 7, 1, 3]) == [(4, 7), (1, 3)]
