from fastapi.testclient import TestClient

from app.main import app
import pytest

from app.services.errores import Conflicto
from app.services.lista_service import PREDEFINIDAS, _modificable, evaluar

client = TestClient(app)

LISTA = {"id": 1, "faccion": "Necrons", "edicion": "10e", "limite_puntos": 500}
TRAMOS = [{"miniaturas": 10, "puntos": 90}, {"miniaturas": 11, "puntos": 200}]


def _entrada(tamano=0, cantidad=1, **cambios):
    base = {"unidad_id": "10e-a", "nombre": "Necron Warriors", "faccion": "Necrons", "edicion": "10e"}
    return {**base, "vigente": True, "tamanos": TRAMOS, "tamano": tamano, "cantidad": cantidad, **cambios}


def test_lista_valida_suma_puntos_por_tramo_y_cantidad():
    r = evaluar(LISTA, [_entrada(1, 2)])
    assert (r["puntos"], r["es_valida"], r["errores"]) == (400, True, [])
    assert r["unidades"][0]["miniaturas"] == 11


def test_lista_que_supera_el_limite_no_es_valida():
    r = evaluar(LISTA, [_entrada(1, 3)])
    assert not r["es_valida"]
    assert r["errores"] == ["La lista suma 600 puntos y el límite es 500"]


def test_unidad_de_otra_faccion_o_desactualizada():
    r = evaluar(LISTA, [_entrada(faccion="Orks", vigente=False)])
    assert r["errores"] == ["Necron Warriors no es de la facción Necrons", "Necron Warriors ya no está en el catálogo"]


def test_tramo_inexistente_no_suma():
    r = evaluar(LISTA, [_entrada(5)])
    assert r["puntos"] == 0
    assert "el tamaño elegido ya no existe" in r["errores"][0]


def test_lista_vacia_no_es_valida():
    assert evaluar(LISTA, [])["errores"] == ["La lista no tiene unidades"]


def test_listas_sin_sesion_401():
    assert client.get("/listas").status_code == 401
    assert client.post("/listas", json={"nombre": "x", "faccion": "Necrons"}).status_code == 401


def test_los_ejercitos_predefinidos_caben_en_la_zona_de_despliegue():
    assert [p["nivel"] for p in PREDEFINIDAS] == [1, 2, 3]
    assert all(sum(p["unidades"].values()) <= 25 for p in PREDEFINIDAS)


def test_un_ejercito_predefinido_no_se_cambia():
    with pytest.raises(Conflicto):
        _modificable({"nivel": 2})
    _modificable({"nivel": None})
