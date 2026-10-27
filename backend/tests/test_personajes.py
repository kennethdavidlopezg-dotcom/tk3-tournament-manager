from unittest.mock import MagicMock

import httpx
import pytest

from app.services.errores import ServicioNoDisponible
from app.services.personaje_service import PersonajeService, construir_filas


def _detalle(id_, ki, transformaciones=()):
    return {
        "id": id_,
        "name": f"P{id_}",
        "image": f"img{id_}",
        "race": "Saiyan",
        "ki": ki,
        "transformations": [{"name": n, "image": f"t{n}", "ki": k} for n, k in transformaciones],
    }


def test_filas_excluyen_no_jugables():
    filas = construir_filas([_detalle(1, "100"), _detalle(2, "unknown"), _detalle(3, "0")])
    assert [f["id"] for f in filas] == [1]


def test_fila_usa_la_transformacion_mas_fuerte():
    filas = construir_filas([_detalle(1, "100", [("SSJ", "1.000"), ("SSJ3", "3 Billion"), ("Rara", "unknown")])])
    fila = filas[0]
    assert fila["transformacion_nombre"] == "SSJ3"
    assert fila["transformacion_ki"] == 3e9
    assert fila["transformacion_ki_texto"] == "3 Billion"
    assert fila["ki_texto"] == "100"


def test_fila_sin_transformacion_jugable():
    fila = construir_filas([_detalle(1, "100", [("Rara", "unknown")])])[0]
    assert fila["transformacion_nombre"] is None and fila["transformacion_ki"] is None


def test_api_caida_no_escribe_nada(monkeypatch):
    def caida(self, url, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx.Client, "get", caida)
    db = MagicMock()
    with pytest.raises(ServicioNoDisponible):
        PersonajeService.sincronizar(db)
    db.ejecutar.assert_not_called()
