import pytest

from app.services.ki import asignar_niveles, parsear_ki


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("60.000.000", 60_000_000),
        ("280,000,000", 280_000_000),
        ("42.000 ", 42_000),
        ("3.2 Billion", 3.2e9),
        ("15 septillion", 15e24),
        ("1.5 septllion", 1.5e24),
    ],
)
def test_parsear_ki_numerico(texto, esperado):
    assert parsear_ki(texto) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["0", "unknown", "969 Googolplex", "", None])
def test_parsear_ki_no_jugable(texto):
    assert parsear_ki(texto) is None


def _personajes(n):
    return [{"id": i, "ki": float(i)} for i in range(1, n + 1)]


def test_niveles_equilibrados():
    con_nivel = asignar_niveles(_personajes(43))
    tamanos = [sum(1 for p in con_nivel if p["nivel"] == n) for n in range(1, 6)]
    assert max(tamanos) - min(tamanos) <= 1
    assert next(p for p in con_nivel if p["ki"] == 1)["nivel"] == 1
    assert next(p for p in con_nivel if p["ki"] == 43)["nivel"] == 5


def test_niveles_monotonos():
    con_nivel = asignar_niveles(list(reversed(_personajes(43))))
    for n in range(1, 5):
        maximo = max(p["ki"] for p in con_nivel if p["nivel"] == n)
        minimo = min(p["ki"] for p in con_nivel if p["nivel"] == n + 1)
        assert maximo <= minimo
