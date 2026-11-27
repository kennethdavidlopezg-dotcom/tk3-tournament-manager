import json
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.unidad_service import UnidadService, construir_filas, miniaturas_en_mesa

client = TestClient(app)


def _unidad(id_, base, variantes=(), minimo=5):
    return {
        "id": id_,
        "name": f"Unidad {id_}",
        "type": "unit",
        "faction": "Necrons",
        "faction_type": "Xenos",
        "points": {"base": base, "variants": [{"models": m, "points": p} for m, p in variantes]},
        "composition": {"min_models": minimo, "max_models": 10},
        "stats": {"M": "5\"", "T": "4", "SV": "4+", "W": "1", "LD": "7+", "OC": "2"},
    }


def test_filas_omiten_unidades_sin_puntos():
    filas = construir_filas([_unidad("a", 90), _unidad("b", None), _unidad("c", 0)], "10e")
    assert [f["id"] for f in filas] == ["10e-a"]


def test_tamanos_ordenados_sin_repetir_el_minimo():
    fila = construir_filas([_unidad("a", 90, [(10, 180), (5, 95)])], "10e")[0]
    assert json.loads(fila["tamanos"]) == [{"miniaturas": 5, "puntos": 90}, {"miniaturas": 10, "puntos": 180}]


def test_unidad_repetida_entre_archivos_cuenta_una_vez():
    assert len(construir_filas([_unidad("a", 90), _unidad("a", 90)], "10e")) == 1


def test_importar_sin_submodulo_no_escribe(tmp_path):
    db = MagicMock()
    with pytest.raises(FileNotFoundError):
        UnidadService.importar(db, "10e", tmp_path)
    db.ejecutar.assert_not_called()


def test_importar_lee_los_archivos_de_la_edicion(tmp_path):
    (tmp_path / "10e").mkdir()
    (tmp_path / "10e" / "Xenos_-_Necrons.json").write_text(json.dumps([_unidad("a", 90)]), encoding="utf-8")
    db = MagicMock()
    assert UnidadService.importar(db, "10e", tmp_path) == 1
    assert db.ejecutar.call_count == 3


def test_api_edicion_no_soportada_422():
    assert client.get("/unidades?edicion=9e").status_code == 422


def test_unidad_sin_minimo_empieza_en_una_miniatura():
    fila = construir_filas([_unidad("a", 90, minimo=None)], "10e")[0]
    assert json.loads(fila["tamanos"])[0]["miniaturas"] == 1


def test_miniaturas_en_mesa_por_tramo():
    guerreros = [{"miniaturas": 1, "puntos": 90}, {"miniaturas": 11, "puntos": 200}]
    assert [miniaturas_en_mesa(guerreros, i) for i in (0, 1)] == [10, 20]
    assert miniaturas_en_mesa([{"miniaturas": 5, "puntos": 100}, {"miniaturas": 10, "puntos": 200}], 0) == 9
    assert miniaturas_en_mesa([{"miniaturas": 1, "puntos": 55}], 0) == 1


def test_filas_guardan_palabras_clave_y_habilidades():
    unidad = {
        **_unidad("a", 90),
        "keywords": ["Infantry", "Grenades"],
        "abilities": [{"name": "Objective Secured", "description": "Keeps the marker."}],
        "special_rules": ["Oath of Moment"],
    }
    fila = construir_filas([unidad], "10e")[0]
    assert json.loads(fila["palabras_clave"]) == ["Infantry", "Grenades"]
    assert json.loads(fila["habilidades"]) == [
        {"nombre": "Objective Secured", "descripcion": "Keeps the marker."},
        {"nombre": "Oath of Moment", "descripcion": None},
    ]
