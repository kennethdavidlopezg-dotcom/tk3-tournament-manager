import copy
import json

import pytest

from app.motor import AccionInvalida, acciones_disponibles, aplicar, crear_batalla, desempate, finalizar_por_desconexion, repetir
from app.motor import hexes, ia
from app.motor.perfiles import hexes as a_hexes
from app.motor.perfiles import perfil_desde_catalogo, tirar
from app.motor.reglas import linea_de_vision, objetivos_controlados, tirada_herir, tirada_salvacion

RIFLE = {"nombre": "Rifle", "tipo": "distancia", "alcance": 8, "ataques": "2", "habilidad": 3, "fuerza": 4, "fp": 0, "dano": "1"}
ESPADA = {"nombre": "Espada", "tipo": "cuerpo", "alcance": 1, "ataques": "3", "habilidad": 3, "fuerza": 5, "fp": 1, "dano": "1"}


def perfil(**cambios) -> dict:
    base = {
        "nombre": "Escuadra",
        "movimiento": 2,
        "resistencia": 4,
        "salvacion": 3,
        "invulnerable": None,
        "heridas": 2,
        "miniaturas": 5,
        "control": 2,
        "armas": [RIFLE, ESPADA],
    }
    return {**base, **cambios}


def batalla(semilla=7, n=3) -> dict:
    return crear_batalla(semilla, [perfil() for _ in range(n)], [perfil() for _ in range(n)])


def colocar(estado, unidad_id, posicion):
    """Test helper: put a unit somewhere, clearing the hex terrain."""
    estado["tablero"]["terreno"].pop(hexes.clave(posicion), None)
    next(u for u in estado["unidades"] if u["id"] == unidad_id)["posicion"] = posicion


def unidad(estado, unidad_id):
    return next(u for u in estado["unidades"] if u["id"] == unidad_id)


# --- board -----------------------------------------------------------------------------------


def test_distancia_y_vecinos():
    assert hexes.distancia([0, 0], [0, 0]) == 0
    assert hexes.distancia([3, 3], [4, 3]) == 1
    assert hexes.distancia([0, 0], [12, 0]) == 12
    assert all(hexes.distancia([5, 5], v) == 1 for v in hexes.vecinos([5, 5]))
    assert len(hexes.vecinos([5, 5])) == 6
    assert len(hexes.vecinos([0, 0])) < 6


def test_linea_une_los_extremos_paso_a_paso():
    trazo = hexes.linea([1, 1], [9, 7])
    assert trazo[0] == [1, 1] and trazo[-1] == [9, 7]
    assert all(hexes.distancia(a, b) == 1 for a, b in zip(trazo, trazo[1:]))


@pytest.mark.parametrize("semilla", range(20))
def test_terreno_reproducible_simetrico_y_sin_bloqueos(semilla):
    terreno = hexes.generar_terreno(semilla)
    assert terreno == hexes.generar_terreno(semilla)
    for k, tipo in terreno.items():
        c, f = map(int, k.split(","))
        assert terreno[hexes.clave(hexes.espejo([c, f]))] == tipo
        assert hexes.FILAS_DESPLIEGUE <= f < hexes.ALTO - hexes.FILAS_DESPLIEGUE
    assert not any(hexes.clave(o) in terreno for o in hexes.OBJETIVOS)
    assert hexes._todo_alcanzable(terreno)


def test_muro_corta_la_linea_de_vision():
    estado = batalla()
    estado["tablero"]["terreno"] = {"6,5": hexes.MURO}
    assert not linea_de_vision(estado, [6, 3], [6, 7])
    # Rules 3: ruins in between block too, except for tall models; rules 2 saw through them
    estado["tablero"]["terreno"] = {"6,5": hexes.RUINAS}
    assert not linea_de_vision(estado, [6, 3], [6, 7])
    assert linea_de_vision(estado, [6, 3], [6, 7], alto=True)
    estado["version_reglas"] = 2
    assert linea_de_vision(estado, [6, 3], [6, 7])


# --- profiles --------------------------------------------------------------------------------


def test_perfil_desde_catalogo_openhammer():
    unidad_catalogo = {
        "name": "Blade Champion",
        "stats": {"M": '6"', "T": "6", "SV": "2+", "W": "6", "LD": "6+", "OC": "2"},
        "invuln_save": "4+",
        "composition": {"min_models": 1, "max_models": 1},
        "weapons": {
            "ranged": [{"name": "Flamer", "Range": '12"', "A": "D6", "BS": "N/A", "S": "4", "AP": "0", "D": "1"}],
            "melee": [
                {"name": "➤ Vaultswords - Behemor", "Range": "Melee", "A": "6", "WS": "2+", "S": "7", "AP": "-2", "D": "2"},
                {"name": "➤ Vaultswords - Victus", "Range": "Melee", "A": "5", "WS": "2+", "S": "6", "AP": "-3", "D": "3"},
            ],
        },
    }
    p = perfil_desde_catalogo(unidad_catalogo)
    assert (p["movimiento"], p["resistencia"], p["salvacion"], p["invulnerable"]) == (2, 6, 2, 4)
    assert (p["heridas"], p["miniaturas"], p["control"]) == (6, 1, 2)
    assert [a["nombre"] for a in p["armas"]] == ["Flamer", "Vaultswords - Behemor"]
    lanzallamas, espada = p["armas"]
    assert lanzallamas["habilidad"] is None and lanzallamas["alcance"] == 4 and lanzallamas["ataques"] == "D6"
    assert (espada["habilidad"], espada["fp"], espada["dano"]) == (2, 2, "2")


def test_pulgadas_a_hexes_y_dados():
    assert [a_hexes(p) for p in (1, 5, 6, 8, 12, 24)] == [1, 2, 2, 3, 4, 8]
    import random

    rng = random.Random(1)
    assert tirar("3", rng) == 3
    assert all(1 <= tirar("D6", rng) <= 6 for _ in range(50))
    assert all(3 <= tirar("D6+2", rng) <= 8 for _ in range(50))
    assert all(2 <= tirar("2D3", rng) <= 6 for _ in range(50))


# --- rules -----------------------------------------------------------------------------------


@pytest.mark.parametrize("fuerza, resistencia, tirada", [(8, 4, 2), (5, 4, 3), (4, 4, 4), (3, 4, 5), (2, 4, 6), (4, 9, 6)])
def test_tabla_de_herir(fuerza, resistencia, tirada):
    assert tirada_herir(fuerza, resistencia) == tirada


def test_salvacion_con_fp_cobertura_e_invulnerable():
    objetivo = {"salvacion": 3, "invulnerable": None}
    assert tirada_salvacion(objetivo, 0, False) == 3
    assert tirada_salvacion(objetivo, 2, False) == 5
    assert tirada_salvacion(objetivo, 1, True) == 3
    assert tirada_salvacion(objetivo, 0, True) == 3  # 3+ gets no cover against AP 0
    assert tirada_salvacion({"salvacion": 4, "invulnerable": None}, 0, True) == 3
    assert tirada_salvacion({"salvacion": 3, "invulnerable": None}, 4, False) == 7
    assert tirada_salvacion({"salvacion": 2, "invulnerable": 4}, 3, True) == 4


def test_despliegue_en_cada_zona():
    estado = batalla(n=4)
    for u in estado["unidades"]:
        assert u["posicion"] in hexes.zona_despliegue(u["bando"])
    assert len({hexes.clave(u["posicion"]) for u in estado["unidades"]}) == 8
    assert estado == batalla(n=4)


def test_estado_serializable_en_json():
    estado = batalla()
    assert json.loads(json.dumps(estado)) == estado


def test_mover_valida_turno_propiedad_y_alcance():
    estado = batalla()
    with pytest.raises(AccionInvalida, match="turno"):
        aplicar(estado, 2, {"tipo": "mover", "unidad": "2-1", "destino": [6, 8]})
    with pytest.raises(AccionInvalida, match="no es tuya"):
        aplicar(estado, 1, {"tipo": "mover", "unidad": "2-1", "destino": [6, 8]})
    with pytest.raises(AccionInvalida, match="llegar"):
        aplicar(estado, 1, {"tipo": "mover", "unidad": "1-1", "destino": [6, 9]})

    destino = acciones_disponibles(estado, "1-1")["mover"][0]
    original = copy.deepcopy(estado)
    nuevo, eventos = aplicar(estado, 1, {"tipo": "mover", "unidad": "1-1", "destino": destino})
    assert estado == original  # pure: the input state is untouched
    assert unidad(nuevo, "1-1")["posicion"] == destino
    assert eventos[0]["tipo"] == "movimiento" and eventos[0]["secuencia"] == 1
    with pytest.raises(AccionInvalida, match="ya no puede moverse"):
        aplicar(nuevo, 1, {"tipo": "mover", "unidad": "1-1", "destino": destino})


def test_movimiento_respeta_muros_enemigos_y_zona_de_control():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {"5,5": hexes.MURO}
    colocar(estado, "1-1", [4, 5])
    colocar(estado, "2-1", [8, 5])
    destinos = acciones_disponibles(estado, "1-1")["mover"]
    assert [5, 5] not in destinos
    assert all(hexes.distancia([4, 5], d) <= 2 for d in destinos)

    colocar(estado, "2-1", [6, 5])
    estado["tablero"]["terreno"] = {}
    # Rules 2: a normal move never ends or passes next to an enemy (only charges get there)
    destinos = acciones_disponibles(estado, "1-1")["mover"]
    assert destinos and all(hexes.distancia(d, [6, 5]) > 1 for d in destinos)
    # Rules 1: [5, 5] touches the enemy: the unit can step in but not go past it
    estado["version_reglas"] = 1
    destinos = acciones_disponibles(estado, "1-1")["mover"]
    assert [5, 5] in destinos and [6, 5] not in destinos and [7, 5] not in destinos


def test_disparo_resuelve_tiradas_en_servidor_y_es_reproducible():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 7])
    assert acciones_disponibles(estado, "1-1")["disparar"] == ["2-1"]
    accion = {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"}
    nuevo, eventos = aplicar(estado, 1, accion)
    assert (nuevo, eventos) == aplicar(estado, 1, accion)
    ataque = eventos[0]
    assert ataque["tipo"] == "ataque" and ataque["armas"][0]["arma"] == "Rifle"
    assert ataque["armas"][0]["ataques"] == 10
    assert unidad(nuevo, "1-1")["ha_atacado"]
    with pytest.raises(AccionInvalida):
        aplicar(nuevo, 1, accion)


def test_fuera_de_alcance_o_sin_vision_no_dispara():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [0, 0])
    colocar(estado, "2-1", [12, 10])
    assert acciones_disponibles(estado, "1-1")["disparar"] == []
    colocar(estado, "2-1", [6, 6])
    colocar(estado, "1-1", [6, 2])
    estado["tablero"]["terreno"] = {"6,4": hexes.MURO}
    with pytest.raises(AccionInvalida, match="disparar"):
        aplicar(estado, 1, {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"})


def test_unidad_trabada_combate_pero_no_dispara_y_retirarse_gasta_el_ataque():
    estado = batalla(n=1)
    colocar(estado, "1-1", [5, 5])
    colocar(estado, "2-1", [6, 5])
    disponibles = acciones_disponibles(estado, "1-1")
    assert disponibles["disparar"] == [] and disponibles["combatir"] == ["2-1"]
    _, eventos = aplicar(estado, 1, {"tipo": "combatir", "unidad": "1-1", "objetivo": "2-1"})
    assert eventos[0]["cuerpo_a_cuerpo"] and eventos[0]["armas"][0]["arma"] == "Espada"

    destino = next(d for d in disponibles["mover"] if hexes.distancia(d, [6, 5]) > 1)
    nuevo, eventos = aplicar(estado, 1, {"tipo": "mover", "unidad": "1-1", "destino": destino})
    disponibles = acciones_disponibles(nuevo, "1-1")
    assert eventos[0]["retirada"] and not disponibles["avanzar"]
    assert disponibles["mover"] == disponibles["disparar"] == disponibles["combatir"] == disponibles["cargar"] == []


def test_dano_sobrante_se_pierde_y_las_bajas_cuentan():
    estado = batalla(n=1)
    colocar(estado, "1-1", [5, 5])
    colocar(estado, "2-1", [6, 5])
    martillo = {**ESPADA, "nombre": "Martillo", "ataques": "20", "habilidad": 2, "fuerza": 10, "fp": 4, "dano": "6"}
    unidad(estado, "1-1")["armas"] = [martillo]
    unidad(estado, "1-1")["miniaturas"] = unidad(estado, "1-1")["miniaturas_vivas"] = 1
    nuevo, eventos = aplicar(estado, 1, {"tipo": "combatir", "unidad": "1-1", "objetivo": "2-1"})
    ataque = eventos[0]
    # 2-wound models: each failed save kills one model and wastes 4 damage
    assert ataque["armas"][0]["dano"] == 2 * ataque["bajas"]
    assert unidad(nuevo, "2-1")["miniaturas_vivas"] == 5 - ataque["bajas"] or ataque["destruida"]


def test_aniquilacion_termina_la_batalla():
    estado = batalla(n=1)
    colocar(estado, "1-1", [5, 5])
    colocar(estado, "2-1", [6, 5])
    unidad(estado, "2-1").update(miniaturas_vivas=1, herida_actual=1, salvacion=7)
    unidad(estado, "1-1")["armas"] = [{**ESPADA, "ataques": "30", "habilidad": 2, "fuerza": 10}]
    nuevo, eventos = aplicar(estado, 1, {"tipo": "combatir", "unidad": "1-1", "objetivo": "2-1"})
    assert [e["tipo"] for e in eventos] == ["ataque", "fin_batalla"]
    assert (nuevo["estado"], nuevo["ganador"], nuevo["motivo_fin"]) == ("finalizada", 1, "aniquilacion")
    with pytest.raises(AccionInvalida, match="terminado"):
        aplicar(nuevo, 2, {"tipo": "terminar_turno"})


def test_objetivos_y_puntuacion_desde_la_segunda_ronda():
    estado = batalla(n=2)
    colocar(estado, "1-1", [6, 5])
    colocar(estado, "1-2", [2, 4])
    assert objetivos_controlados(estado, 1) == [[6, 5], [2, 5]]
    colocar(estado, "2-1", [7, 5])  # same OC on the centre: nobody controls it
    assert objetivos_controlados(estado, 1) == [[2, 5]]

    estado, eventos = aplicar(estado, 1, {"tipo": "terminar_turno"})
    assert eventos[0]["puntos_obtenidos"] == 0 and estado["bando_activo"] == 2
    estado, _ = aplicar(estado, 2, {"tipo": "terminar_turno"})
    assert estado["ronda"] == 2
    estado, eventos = aplicar(estado, 1, {"tipo": "terminar_turno"})
    assert eventos[0]["puntos_obtenidos"] == 5 and estado["puntos"] == [5, 0]


def test_tope_de_puntos_por_turno():
    estado = batalla(n=4)
    estado["ronda"] = 2
    for unidad_id, objetivo in zip(("1-1", "1-2", "1-3", "1-4"), hexes.OBJETIVOS):
        colocar(estado, unidad_id, list(objetivo))
    _, eventos = aplicar(estado, 1, {"tipo": "terminar_turno"})
    assert eventos[0]["puntos_obtenidos"] == 15


def test_fin_por_rondas_con_empate():
    estado = batalla()
    for _ in range(10):
        estado, eventos = aplicar(estado, estado["bando_activo"], {"tipo": "terminar_turno"})
    assert eventos[-1] == {**eventos[-1], "tipo": "fin_batalla", "ganador": None, "motivo": "rondas"}
    assert estado["ronda"] == 5 and estado["estado"] == "finalizada"


def test_rendirse_y_desconexion_dan_la_victoria_al_rival():
    estado = batalla()
    nuevo, _ = aplicar(estado, 2, {"tipo": "rendirse"})
    assert (nuevo["ganador"], nuevo["motivo_fin"]) == (1, "abandono")
    nuevo, _ = finalizar_por_desconexion(estado, 1)
    assert (nuevo["ganador"], nuevo["motivo_fin"]) == (2, "desconexion")
    with pytest.raises(AccionInvalida):
        finalizar_por_desconexion(nuevo, 2)
    with pytest.raises(AccionInvalida, match="desconocida"):
        aplicar(estado, 1, {"tipo": "teletransportar"})


# --- full battle -----------------------------------------------------------------------------


@pytest.mark.parametrize("semilla", [1, 2, 3, 42])
def test_batalla_completa_simulada(semilla):
    def simular():
        estado = crear_batalla(
            semilla,
            [perfil(), perfil(miniaturas=10, heridas=1, salvacion=4), perfil(nombre="Tanque", miniaturas=1, heridas=12, resistencia=10)],
            [perfil(), perfil(miniaturas=10, heridas=1, salvacion=4), perfil(nombre="Tanque", miniaturas=1, heridas=12, resistencia=10)],
        )
        turnos = 0
        while estado["estado"] == "en_juego":
            estado, _ = ia.jugar_turno(estado)
            turnos += 1
            assert turnos <= 10
        return estado

    final = simular()
    assert final == simular()
    assert final["motivo_fin"] in ("rondas", "aniquilacion")
    p1, p2 = final["puntos"]
    if final["motivo_fin"] == "rondas":
        assert final["ganador"] == (None if p1 == p2 else (1 if p1 > p2 else 2))
    assert all(0 <= p <= 60 for p in final["puntos"])


@pytest.mark.parametrize("semilla", [1, 2, 42])
def test_repeticion_reproduce_la_batalla(semilla):
    estado = batalla(semilla)
    eventos = []
    while estado["estado"] == "en_juego" and estado["ronda"] < 3:
        estado, nuevos = ia.jugar_turno(estado)
        eventos += nuevos
    estado, nuevos = aplicar(estado, 2, {"tipo": "rendirse"})
    eventos += nuevos

    fotogramas = repetir(estado, eventos)
    assert [f["secuencia"] for f in fotogramas] == [0] + [e["secuencia"] for e in eventos]
    assert fotogramas[0]["unidades"] == [
        {"id": u["id"], "posicion": u["posicion"], "miniaturas_vivas": u["miniaturas"], "herida_actual": u["heridas"]}
        for u in batalla(semilla)["unidades"]
    ]
    final = fotogramas[-1]
    assert final["puntos"] == estado["puntos"]
    assert final["unidades"] == [
        {k: u[k] for k in ("id", "posicion", "miniaturas_vivas", "herida_actual")} for u in estado["unidades"]
    ]


def test_repeticion_de_una_desconexion():
    estado, eventos = finalizar_por_desconexion(batalla(), 1)
    assert len(repetir(estado, eventos)) == 2


def test_ia_avanza_hacia_los_objetivos_y_termina_su_turno():
    estado = batalla(semilla=5)
    nuevo, eventos = ia.jugar_turno(estado)
    # The turn ends and side 2 starts with its command phase
    assert [e["tipo"] for e in eventos[-2:]] == ["fin_turno", "mando"] and nuevo["bando_activo"] == 2
    movidas = [e for e in eventos if e["tipo"] == "movimiento"]
    assert movidas
    # Every move closes in on some objective (each unit claims its own)
    for e in movidas:
        assert any(hexes.distancia(e["hasta"], o) < hexes.distancia(e["desde"], o) for o in hexes.OBJETIVOS)


def test_ia_prefiere_combatir_al_mas_debil():
    estado = batalla(n=2)
    colocar(estado, "1-1", [5, 5])
    colocar(estado, "2-1", [6, 5])
    colocar(estado, "2-2", [4, 5])
    unidad(estado, "2-2")["miniaturas_vivas"] = 1
    _, eventos = ia.jugar_turno(estado)
    ataque = next(e for e in eventos if e["tipo"] == "ataque" and e["unidad"] == "1-1")
    assert ataque["cuerpo_a_cuerpo"] and ataque["objetivo"] == "2-2"


def test_desempate_por_heridas_objetivos_y_sorteo():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [0, 0])
    colocar(estado, "2-1", [12, 10])
    unidad(estado, "1-1")["herida_actual"] = 1
    assert desempate(estado) == 2
    unidad(estado, "1-1")["herida_actual"] = 2
    colocar(estado, "1-1", [6, 5])
    assert desempate(estado) == 1
    colocar(estado, "1-1", [0, 0])
    assert desempate(estado) in (1, 2) and desempate(estado) == desempate(copy.deepcopy(estado))


# --- rules 2 -----------------------------------------------------------------------------------


def test_claves_de_arma_y_perfil_con_liderazgo_y_palabras_clave():
    from app.motor.perfiles import claves_arma

    claves = claves_arma("Rapid Fire 1, Anti-Infantry 4+, Devastating Wounds, Melta D3, Blast, Precision")
    assert claves == {"fuego_rapido": "1", "anti": [["infantry", 4]], "heridas_devastadoras": True, "fusion": "D3", "area": True}
    unidad_catalogo = {
        "name": "Squad",
        "stats": {"M": '6"', "T": "4", "SV": "3+", "W": "2", "LD": "6+", "OC": "2"},
        "keywords": ["Infantry", "Grenades", "Faction: Adeptus Astartes"],
        "weapons": {
            "ranged": [
                {"name": "Bolt rifle", "Range": '24"', "A": "2", "BS": "3+", "S": "4", "AP": "-1", "D": "1", "Keywords": "Assault, Heavy"}
            ]
        },
    }
    p = perfil_desde_catalogo(unidad_catalogo)
    assert p["liderazgo"] == 6 and p["palabras_clave"] == ["grenades", "infantry"]
    assert p["armas"][0]["claves"] == {"asalto": True, "pesada": True}


def test_la_v2_guarda_cada_dado_para_la_bandeja():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 7])
    _, eventos = aplicar(estado, 1, {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"})
    arma = eventos[0]["armas"][0]
    assert len(arma["dados"]["impactar"]) == arma["ataques"] == 10
    assert len(arma["dados"]["herir"]) == arma["impactos"]
    assert arma["dados"]["necesaria_impactar"] == 3 and arma["dados"]["necesaria_herir"] == 4


def test_fuego_rapido_a_media_distancia_y_torrente_impacta_solo():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 6])
    unidad(estado, "1-1")["armas"] = [
        {**RIFLE, "claves": {"fuego_rapido": "1"}},
        {**RIFLE, "nombre": "Llamas", "claves": {"torrente": True}},
    ]
    _, eventos = aplicar(estado, 1, {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"})
    rapido, llamas = eventos[0]["armas"]
    assert rapido["ataques"] == 15 and any("Fuego rápido" in e for e in rapido["efectos"])
    assert llamas["dados"]["impactar"] == [] and llamas["impactos"] == llamas["ataques"]


def test_anti_y_heridas_devastadoras_hieren_sin_salvacion():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 6])
    unidad(estado, "2-1")["palabras_clave"] = ["infantry"]
    unidad(estado, "2-1")["salvacion"] = 2
    claves = {"anti": [["infantry", 2]], "heridas_devastadoras": True}
    unidad(estado, "1-1")["armas"] = [{**RIFLE, "ataques": "10", "habilidad": 2, "fuerza": 1, "claves": claves}]
    _, eventos = aplicar(estado, 1, {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"})
    resultado = eventos[0]["armas"][0]
    # Every wound is a critical: no save is rolled and the damage goes through
    assert resultado["dados"]["salvar"] == [] and resultado["dano"] == min(10, resultado["heridas"]) > 0


def test_avanzar_suma_casillas_y_solo_dispara_con_armas_de_asalto():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 2])
    colocar(estado, "2-1", [6, 9])
    nuevo, eventos = aplicar(estado, 1, {"tipo": "avanzar", "unidad": "1-1"})
    assert eventos[0]["tipo"] == "avance" and eventos[0]["hexes"] in (1, 2)
    alcance = max(hexes.distancia([6, 2], d) for d in acciones_disponibles(nuevo, "1-1")["mover"])
    assert alcance == 2 + eventos[0]["hexes"]
    colocar(nuevo, "2-1", [6, 5])
    disponibles = acciones_disponibles(nuevo, "1-1")
    assert disponibles["disparar"] == [] and disponibles["cargar"] == []
    unidad(nuevo, "1-1")["armas"][0] = {**RIFLE, "claves": {"asalto": True}}
    assert acciones_disponibles(nuevo, "1-1")["disparar"] == ["2-1"]


def test_carga_con_2d6_y_respuesta_del_defensor():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 5])
    assert acciones_disponibles(estado, "1-1")["cargar"] == ["2-1"]
    nuevo, eventos = aplicar(estado, 1, {"tipo": "cargar", "unidad": "1-1", "objetivo": "2-1"})
    carga = eventos[-1]
    assert carga["tipo"] == "carga" and len(carga["dados"]) == 2 and carga["necesaria"] == 2
    # One hex away a 2 is enough: the charge always gets in
    assert carga["exito"] and hexes.distancia(unidad(nuevo, "1-1")["posicion"], [6, 5]) == 1
    assert acciones_disponibles(nuevo, "1-1")["mover"] == []
    nuevo, eventos = aplicar(nuevo, 1, {"tipo": "combatir", "unidad": "1-1", "objetivo": "2-1"})
    respuestas = [e for e in eventos if e["tipo"] == "ataque" and e.get("respuesta")]
    assert eventos[0]["unidad"] == "1-1" and (respuestas[0]["unidad"] == "2-1" or eventos[0]["destruida"])
    assert acciones_disponibles(nuevo, "1-1")["combatir"] == []


def test_fuego_defensivo_dispara_al_que_carga_con_seises():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 6])
    unidad(estado, "2-1")["en_guardia"] = True
    nuevo, eventos = aplicar(estado, 1, {"tipo": "cargar", "unidad": "1-1", "objetivo": "2-1"})
    defensa = eventos[0]
    assert defensa["tipo"] == "ataque" and defensa["fuego_defensivo"] and defensa["unidad"] == "2-1"
    dados = defensa["armas"][0]["dados"]["impactar"]
    assert defensa["armas"][0]["impactos"] == sum(1 for d in dados if d == 6)
    assert not unidad(nuevo, "2-1")["en_guardia"] and eventos[-1]["tipo"] == "carga"


def test_puntos_de_mando_estratagemas_y_granadas():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 5])
    assert estado["puntos_mando"] == [1, 0]
    assert acciones_disponibles(estado, "1-1")["granada"] == []
    unidad(estado, "1-1")["palabras_clave"] = ["grenades", "infantry"]
    disponibles = acciones_disponibles(estado, "1-1")
    assert disponibles["granada"] == ["2-1"] and disponibles["estratagemas"] == ["fuego_defensivo", "cuerpo_a_tierra"]
    nuevo, eventos = aplicar(estado, 1, {"tipo": "granada", "unidad": "1-1", "objetivo": "2-1"})
    granada = eventos[0]
    assert len(granada["dados"]) == 6 and granada["mortales"] == min(10, sum(1 for d in granada["dados"] if d >= 4))
    assert nuevo["puntos_mando"] == [0, 0] and acciones_disponibles(nuevo, "1-1")["disparar"] == []
    with pytest.raises(AccionInvalida):
        aplicar(nuevo, 1, {"tipo": "estratagema", "nombre": "cuerpo_a_tierra", "unidad": "1-1"})
    nuevo, eventos = aplicar(nuevo, 1, {"tipo": "terminar_turno"})
    assert eventos[-1]["tipo"] == "mando" and nuevo["puntos_mando"] == [0, 1]


def test_cuerpo_a_tierra_da_salvacion_invulnerable():
    objetivo = unidad(batalla(n=1), "2-1")
    assert tirada_salvacion({**objetivo, "salvacion": 7}, 3, False) == 7
    assert tirada_salvacion({**objetivo, "salvacion": 7, "cuerpo_a_tierra": True}, 3, False) == 6


def test_moral_de_las_unidades_diezmadas():
    estado = batalla(n=1)
    unidad(estado, "2-1")["miniaturas_vivas"] = 2
    unidad(estado, "2-1")["liderazgo"] = 13
    nuevo, eventos = aplicar(estado, 1, {"tipo": "terminar_turno"})
    mando = eventos[-1]
    assert mando["pruebas"][0]["unidad"] == "2-1" and not mando["pruebas"][0]["superada"]
    assert unidad(nuevo, "2-1")["acobardada"]
    # Battle-shocked: no stratagems on it and it controls nothing
    assert acciones_disponibles(nuevo, "2-1")["estratagemas"] == []
    colocar(nuevo, "2-1", list(hexes.OBJETIVOS[0]))
    assert objetivos_controlados(nuevo, 2) == []


def test_una_batalla_de_reglas_1_sigue_con_sus_reglas():
    estado = batalla(n=1)
    estado["version_reglas"] = 1
    for u in estado["unidades"]:
        for clave in ("ha_disparado", "ha_cargado", "ha_combatido", "ha_respondido", "avance", "retirada", "cargo"):
            u.pop(clave)
    for clave in ("puntos_mando", "estratagemas_turno"):
        estado.pop(clave)
    assert set(acciones_disponibles(estado, "1-1")) >= {"mover", "disparar", "combatir"}
    with pytest.raises(AccionInvalida):
        aplicar(estado, 1, {"tipo": "cargar", "unidad": "1-1", "objetivo": "2-1"})
    nuevo, eventos = ia.jugar_turno(estado)
    assert eventos[-1]["tipo"] == "fin_turno" and nuevo["bando_activo"] == 2


# --- rules 3: line of sight and the player's throw -------------------------------------------


def test_ruinas_y_vehiculos_tapan_salvo_a_las_piezas_altas():
    estado = batalla(n=2)
    estado["tablero"]["terreno"] = {"6,5": hexes.RUINAS}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 7])
    colocar(estado, "1-2", [0, 0])
    colocar(estado, "2-2", [12, 10])
    acciones = acciones_disponibles(estado, "1-1")
    assert "2-1" not in acciones["disparar"]
    assert acciones["sin_disparo"]["2-1"] == "Sin línea de visión: lo tapa unas ruinas"
    assert acciones["sin_disparo"]["2-2"].startswith("Fuera de alcance")
    # A towering model sees over the ruins
    unidad(estado, "1-1")["palabras_clave"] = ["towering", "vehicle"]
    assert "2-1" in acciones_disponibles(estado, "1-1")["disparar"]

    estado["tablero"]["terreno"] = {}
    unidad(estado, "1-1")["palabras_clave"] = ["infantry"]
    colocar(estado, "1-2", [6, 5])
    unidad(estado, "1-2")["palabras_clave"] = ["vehicle"]
    unidad(estado, "1-2")["nombre"] = "Rhino"
    assert acciones_disponibles(estado, "1-1")["sin_disparo"]["2-1"] == "Sin línea de visión: lo tapa Rhino"
    # Infantry in between does not block
    unidad(estado, "1-2")["palabras_clave"] = ["infantry"]
    assert "2-1" in acciones_disponibles(estado, "1-1")["disparar"]


def test_cada_arma_mira_su_alcance():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 1])
    colocar(estado, "2-1", [6, 7])
    corta = {**RIFLE, "nombre": "Pistola", "alcance": 4}
    larga = {**RIFLE, "nombre": "Cañón", "alcance": 8}
    unidad(estado, "1-1")["armas"] = [corta, larga]
    _, eventos = aplicar(estado, 1, {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"})
    assert [a["arma"] for a in eventos[0]["armas"]] == ["Cañón"]


def test_el_lanzamiento_del_jugador_cambia_los_dados_y_la_repeticion_lo_respeta():
    estado = batalla(n=1)
    estado["tablero"]["terreno"] = {}
    colocar(estado, "1-1", [6, 3])
    colocar(estado, "2-1", [6, 7])
    accion = {"tipo": "disparar", "unidad": "1-1", "objetivo": "2-1"}
    tiradas = {
        tuple(aplicar(estado, 1, {**accion, "lanzamiento": f"t{i}"})[1][0]["armas"][0]["dados"]["impactar"])
        for i in range(5)
    }
    assert len(tiradas) > 1
    _, eventos = aplicar(estado, 1, {**accion, "lanzamiento": "abc123"})
    assert eventos[0]["lanzamiento"] == "abc123"
    assert "_lanzamiento" not in aplicar(estado, 1, {**accion, "lanzamiento": "abc123"})[0]


def test_repeticion_con_lanzamientos():
    estado = batalla(semilla=4)
    eventos = []
    for i in range(6):
        bando = estado["bando_activo"]
        for u in [u for u in estado["unidades"] if u["bando"] == bando and u["miniaturas_vivas"]]:
            acciones = acciones_disponibles(estado, u["id"])
            if acciones["mover"]:
                estado, nuevos = aplicar(estado, bando, {"tipo": "mover", "unidad": u["id"], "destino": acciones["mover"][-1]})
                eventos += nuevos
            acciones = acciones_disponibles(estado, u["id"])
            for tipo in ("disparar", "cargar"):
                if acciones[tipo] and estado["estado"] == "en_juego":
                    accion = {"tipo": tipo, "unidad": u["id"], "objetivo": acciones[tipo][0], "lanzamiento": f"x{i}{u['id']}"}
                    estado, nuevos = aplicar(estado, bando, accion)
                    eventos += nuevos
                    break
        if estado["estado"] != "en_juego":
            break
        estado, nuevos = aplicar(estado, bando, {"tipo": "terminar_turno"})
        eventos += nuevos
    assert any("lanzamiento" in e for e in eventos)
    final = repetir(estado, eventos)[-1]
    assert final["unidades"] == [
        {k: u[k] for k in ("id", "posicion", "miniaturas_vivas", "herida_actual")} for u in estado["unidades"]
    ]
