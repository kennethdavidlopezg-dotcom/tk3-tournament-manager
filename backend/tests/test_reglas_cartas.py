import random

import pytest

from app.services.reglas_cartas import (
    CARTAS_POR_MAZO,
    ganador_mano,
    ki_efectivo,
    repartir_mazos,
    resultado_partida,
)


def _por_nivel():
    return {n: [n * 100 + i for i in range(8)] for n in range(1, 6)}


def test_reparto_cinco_por_lado_una_por_nivel():
    mazo1, mazo2 = repartir_mazos(_por_nivel(), random.Random(1))
    assert len(mazo1) == len(mazo2) == CARTAS_POR_MAZO
    assert not set(mazo1) & set(mazo2)
    for i in range(CARTAS_POR_MAZO):
        assert mazo1[i] // 100 == i + 1
        assert mazo2[i] // 100 == i + 1


def test_reparto_nivel_con_un_personaje_falla():
    por_nivel = _por_nivel()
    por_nivel[3] = [300]
    with pytest.raises(ValueError):
        repartir_mazos(por_nivel, random.Random(1))


def test_ki_efectivo():
    assert ki_efectivo({"ki": 10, "transformacion_ki": 50}, False) == 10
    assert ki_efectivo({"ki": 10, "transformacion_ki": 50}, True) == 50
    with pytest.raises(ValueError):
        ki_efectivo({"ki": 10, "transformacion_ki": None}, True)


def test_ganador_mano():
    assert ganador_mano(5, 3) == 1
    assert ganador_mano(3, 5) == 2
    assert ganador_mano(4, 4) is None


def _mano(ki1, ki2):
    return {"ki1": ki1, "ki2": ki2, "ganador_lado": ganador_mano(ki1, ki2)}


def test_fin_por_tres_manos():
    assert resultado_partida([_mano(1, 2)] * 3, random.Random(0)) == (2, "manos")


def test_sigue_en_juego():
    assert resultado_partida([_mano(2, 1), _mano(2, 1), _mano(1, 2)], random.Random(0)) is None


def test_cinco_manos_mas_puntos():
    manos = [_mano(2, 1), _mano(2, 1), _mano(1, 2), _mano(3, 3), _mano(3, 3)]
    assert resultado_partida(manos, random.Random(0)) == (1, "manos")


def test_desempate_por_ki():
    manos = [_mano(2, 1), _mano(2, 1), _mano(1, 9), _mano(1, 9), _mano(3, 3)]
    assert resultado_partida(manos, random.Random(0)) == (2, "desempate")


def test_desempate_sorteo():
    manos = [_mano(3, 3)] * 5
    esperado = random.Random(0).choice([1, 2])
    assert resultado_partida(manos, random.Random(0)) == (esperado, "desempate")
