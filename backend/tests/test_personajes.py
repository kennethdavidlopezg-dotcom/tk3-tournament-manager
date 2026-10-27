from unittest.mock import MagicMock

import httpx
import pytest

from app.services.errores import ServicioNoDisponible
from app.services import personaje_service
from app.services.personaje_service import PersonajeService, construir_filas, exportar_catalogo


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


def test_api_caida_no_toca_el_catalogo(monkeypatch, tmp_path):
    def caida(self, url, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx.Client, "get", caida)
    catalogo = tmp_path / "personajes.json"
    catalogo.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(personaje_service, "CATALOGO", catalogo)
    with pytest.raises(ServicioNoDisponible):
        exportar_catalogo()
    assert catalogo.read_text(encoding="utf-8") == "[]"


def test_sincronizar_no_usa_la_red(monkeypatch):
    def red(self, url, **kwargs):
        raise AssertionError("network used")

    monkeypatch.setattr(httpx.Client, "get", red)
    db = MagicMock()
    db.todos.return_value = []
    assert PersonajeService.sincronizar(db) == 43
    db.ejecutar.assert_called_once()
