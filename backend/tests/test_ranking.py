from app.services.informe_service import ranking

P = [{"id": i, "nick": n, "logo": None, "activo": True} for i, n in [(1, "Ana"), (2, "Bea"), (3, "Carl"), (4, "Dani"), (5, "Eva")]]


def combate(torneo, ronda, p1, p2, ganador):
    return {"torneo_id": torneo, "ronda": ronda, "participante1_id": p1, "participante2_id": p2, "ganador_id": ganador,
            "puntos_batalla1": None, "puntos_batalla2": None}


def inscritos(torneo, ids):
    return [{"torneo_id": torneo, "participante_id": i} for i in ids]


def por_id(filas):
    return {f["id"]: f for f in filas}


def test_eliminacion_cuenta_victorias_y_posiciones_sin_byes():
    # 3 players: Ana has a bye, Bea beats Carl, Ana wins the final
    torneos = [{"id": 1, "formato": "eliminacion", "estado": "finalizado", "ganador_id": 1}]
    combates = [combate(1, 1, 1, None, 1), combate(1, 1, 2, 3, 2), combate(1, 2, 1, 2, 1)]
    filas = ranking(P, torneos, inscritos(1, [1, 2, 3]), combates)
    t = por_id(filas)
    assert (t[1]["victorias"], t[1]["combates"], t[1]["torneos_ganados"], t[1]["mejor_posicion"]) == (1, 1, 1, 1)
    assert (t[2]["victorias"], t[2]["derrotas"], t[2]["porcentaje_victorias"], t[2]["mejor_posicion"]) == (1, 1, 50.0, 2)
    assert t[3]["mejor_posicion"] == 3
    assert t[4]["combates"] == 0 and t[4]["porcentaje_victorias"] is None and t[4]["mejor_posicion"] is None
    assert [f["id"] for f in filas][:3] == [1, 2, 3] and filas[-1]["id"] in (4, 5)


def test_suizo_cuenta_empates_y_la_clasificacion_final():
    torneos = [{"id": 2, "formato": "suizo", "estado": "finalizado", "ganador_id": 3}]
    combates = [combate(2, 1, 3, 4, None), combate(2, 1, 5, None, 5), combate(2, 2, 3, 5, 3), combate(2, 2, 4, None, 4)]
    t = por_id(ranking(P, torneos, inscritos(2, [3, 4, 5]), combates))
    assert (t[3]["victorias"], t[3]["empates"], t[3]["mejor_posicion"]) == (1, 1, 1)
    assert (t[4]["empates"], t[4]["combates"]) == (1, 1)
    assert {t[4]["mejor_posicion"], t[5]["mejor_posicion"]} == {2, 3}


def test_torneo_sin_terminar_suma_combates_pero_no_posiciones():
    torneos = [{"id": 3, "formato": "eliminacion", "estado": "en_curso", "ganador_id": None}]
    t = por_id(ranking(P, torneos, inscritos(3, [1, 2, 3, 4]), [combate(3, 1, 1, 2, 2)]))
    assert t[2]["victorias"] == 1 and t[2]["mejor_posicion"] is None and t[1]["torneos_jugados"] == 1


def test_mejor_posicion_es_la_mejor_de_varios_torneos():
    torneos = [
        {"id": 1, "formato": "eliminacion", "estado": "finalizado", "ganador_id": 1},
        {"id": 2, "formato": "eliminacion", "estado": "finalizado", "ganador_id": 2},
    ]
    combates = [combate(1, 1, 1, 2, 1), combate(2, 1, 1, 2, 2)]
    t = por_id(ranking(P, torneos, inscritos(1, [1, 2]) + inscritos(2, [1, 2]), combates))
    assert (t[1]["mejor_posicion"], t[2]["mejor_posicion"], t[1]["torneos_jugados"]) == (1, 1, 2)
