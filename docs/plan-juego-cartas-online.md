# Juego de cartas Dragon Ball y juego online: plan de implementación

> **Para agentes:** usar superpowers:subagent-driven-development (recomendado) o superpowers:executing-plans para ejecutar este plan tarea a tarea. Los pasos usan casillas (`- [ ]`).

**Objetivo:** que los combates de un torneo se puedan decidir jugando una partida de cartas Dragon Ball, en el mismo dispositivo (hot-seat) o online entre dos cuentas.

**Arquitectura:** el backend FastAPI es la única puerta a Supabase (clave secreta, RLS cerrado). Supabase Auth gestiona las cuentas y FastAPI verifica el token en cada petición de escritura. Las reglas del juego son funciones puras (`reglas_cartas.py`) y un servicio (`partida_service.py`) las aplica sobre las tablas `partidas`, `cartas_partida` y `manos`. El frontend sincroniza la partida online por polling.

**Stack:** FastAPI 0.161, supabase-py 2.33 (Auth + PostgREST), httpx 0.28, Pydantic v2, pytest. Angular 21 (standalone, signals, zoneless), Vitest. Datos de personajes: <https://dragonball-api.com>.

**Esquema:** [`database/schema.sql`](../database/schema.sql), reescrito desde cero con todas las tablas.

## Pasos manuales (los hace el usuario, antes de la tarea 1)

1. Supabase → SQL Editor → pegar **entero** `database/schema.sql` → Run. Borra las tablas actuales y sus datos.
2. Supabase → Settings → API Keys → copiar la **Secret key** (`sb_secret_...`) y ponerla en `backend/.env` como `SUPABASE_KEY`. La clave pública ya no puede leer ni escribir tablas.
3. Supabase → Authentication → Sign In / Providers → Email: activado. La confirmación por correo puede quedarse como esté, porque el registro crea el usuario ya confirmado desde el backend.

## Diseño

### Cuentas y permisos

- Endpoints de autenticación: `POST /auth/registro {email, password, nick}`, `POST /auth/login {email, password}`, `POST /auth/refresh {refresh_token}` y `GET /auth/yo`. Los tres primeros devuelven `Sesion {access_token, refresh_token, expires_at, usuario: Usuario}`, y `Usuario` es `{id: uuid, email, participante_id, nick}`.
- El registro llama a `auth.admin.create_user({email, password, email_confirm: True})`, inicia sesión y crea un participante con `usuario_id`. Si el insert del participante falla, por ejemplo con un nick repetido, borra el usuario de Auth y devuelve 400.
- Cada operación de Auth usa un cliente nuevo con `ClientOptions(persist_session=False, auto_refresh_token=False)`, de modo que el cliente compartido de base de datos nunca cambia a la sesión de un usuario.
- Leer es público. Crear o editar requiere sesión:
  - Un participante vinculado solo lo edita su usuario. Uno local, sin `usuario_id`, lo edita cualquier usuario logueado.
  - El torneo guarda `creador_id`. Solo el creador genera el cuadro y registra resultados manuales.
  - En modo `cartas` el resultado manual devuelve 409, porque el ganador lo decide la partida.
- Nuevos errores HTTP: 401 sin sesión o con token inválido, 403 sin permiso y 503 si la API de Dragon Ball no responde.

### Quién juega cada lado

Cada lado lo controla el `usuario_id` de su participante o, si es local, el creador del torneo. El lado 1 es `participante1` y el lado 2 es `participante2`.

- Si un mismo usuario controla los dos lados, la partida es hot-seat en un solo dispositivo.
- Si los controlan usuarios distintos, la partida es online.
- Si se borra un usuario vinculado, su `usuario_id` pasa a null y el lado vuelve al creador.

### Reglas de las cartas

- **Catálogo.** Los personajes con ki numérico (43 de 58) se copian a `personajes`. Se ordenan por ki ascendente y se reparten en 5 niveles de tamaño casi igual.
- **Reparto.** Por cada nivel se eligen 2 personajes distintos al azar y se da uno a cada lado. Cada mazo tiene 5 cartas, una por nivel, y las 10 son distintas.
- **Mano.** Cada lado elige en secreto una carta no usada y puede activar `transformar`.
  - Transformar solo se permite una vez por partida y solo con cartas que tengan transformación. Usa el ki de la transformación más fuerte.
  - Gana la mano el ki efectivo mayor. Con el mismo ki nadie suma.
- **Fin de partida.**
  - Gana el primero que llega a 3 manos (`motivo_fin = 'manos'`).
  - Si se juegan las 5 manos, gana quien tenga más puntos (`'manos'`). Con los mismos puntos gana la mayor suma de ki efectivo (`'desempate'`), y si también coincide se sortea (`'desempate'`).
  - Abandonar da la victoria al rival (`'abandono'`).
  - Al terminar se llama a `resolver_combate`, que avanza la ronda o cierra el torneo, igual que un resultado manual.

### Formato del ki en la API

| Formato en la API | Valor |
|---|---|
| `"60.000.000"`, `"280,000,000"`, `"42.000 "` | `.` y `,` son separadores de miles: 60000000 |
| `"3.2 Billion"`, `"15 septillion"`, `"1.5 septllion"` | `.` es decimal; se multiplica por la palabra |
| `"0"`, `"unknown"`, `"969 Googolplex"` | No jugable (`None`) |

Multiplicadores: thousand 1e3, million 1e6, billion 1e9, trillion 1e12, quadrillion 1e15, quintillion 1e18, sextillion 1e21, septillion o septllion 1e24, octillion 1e27. Las transformaciones solo vienen en `GET /api/characters/{id}` como `transformations[].ki`.

### Visibilidad y concurrencia

- `GET /partidas/{id}` devuelve el mazo completo solo de los lados que controla quien pregunta, en `mis_lados`.
- Del rival se muestran sus cartas restantes, si ha elegido ya (`ha_elegido`) y las manos resueltas. La carta elegida en la mano pendiente nunca sale, ni siquiera a los espectadores.
- Una elección se guarda con updates condicionales: `carta{lado}_id is null`, carta `usada = false` y, al transformar, `transformacion_usada{lado} = false`.
- La mano se resuelve con `update ... set estado='resuelta' where id=? and estado='pendiente'`. Solo la petición que actualiza la fila continúa.
- Los puntos se recalculan a partir de las manos resueltas. La mano siguiente se protege con `unique (partida_id, numero)`.
- El frontend consulta `GET /partidas/{id}` cada 2000 ms mientras espera al rival.

## Restricciones globales

- Identificadores en español (convención del proyecto). Código, comentarios y commits en inglés. Textos de la UI en español.
- Ramas y commits por funcionalidad, nunca por "fase". Conventional Commits pequeños y merge `--no-ff` a `main` al terminar.
- La clave secreta solo vive en `backend/.env`. Nunca se sube al repositorio ni llega al frontend.
- Servicios del backend: clases con métodos estáticos que reciben `supabase: Client`. Los errores de negocio son `ValueError`, `NoEncontrado`, `Conflicto`, `NoAutenticado`, `Prohibido` y `ServicioNoDisponible`, y `main.py` los traduce a HTTP.
- Frontend: componentes standalone, signals, servicios con `inject(HttpClient)`, Prettier (`singleQuote`, `printWidth 100`) y tokens de diseño existentes (navy `#171a36`, oro `#f2b632`, rojo `#e5484d`; Chakra Petch y Barlow).
- Constantes del juego: `CARTAS_POR_MAZO = 5`, `MANOS_PARA_GANAR = 3`, `MAX_MANOS = 5`, `NIVELES = 5` e intervalo de polling de 2000 ms.
- Nueva dependencia: `httpx==0.28.1` en `backend/requirements.txt`.

## Review Focus

1. Si los dos jugadores envían su última carta a la vez, la mano se resuelve una sola vez y no hay puntos dobles ni dos manos con el mismo número.
2. El rival o un espectador nunca ve la carta elegida en la mano pendiente: ni en la vista, ni en la respuesta de su propia jugada, ni en el JSON de red.
3. Si el token caduca en mitad de una partida, el interceptor lo refresca y repite la petición sin sacar al jugador.
4. Si la API de Dragon Ball está caída y el catálogo está vacío, la respuesta es 503 y no se crea ninguna partida a medias.
5. Jugar un lado que no controlas devuelve 403. Si se borra el usuario vinculado, el creador del torneo pasa a controlar ese lado.

---

### Tarea 1: Verificar el esquema nuevo

**Archivos:**
- Modificar: `backend/.env.example` (comentario: `SUPABASE_KEY` es la Secret key `sb_secret_...`)

- [ ] **Paso 1:** comprobar que el usuario hizo los pasos manuales y que la API arranca: `cd backend && .venv/Scripts/python -m uvicorn app.main:app`, después `curl localhost:8000/participantes` (esperado `[]`) y `curl -X POST localhost:8000/participantes -H "Content-Type: application/json" -d '{"nick":"prueba"}'` (esperado 201). Borrar después ese participante.
- [ ] **Paso 2:** comprobar que la clave pública no tiene acceso: `curl "$SUPABASE_URL/rest/v1/participantes" -H "apikey: <publishable key>"`. Lo esperado es un error 401/42501 o `[]` sin filas.
- [ ] **Paso 3:** commit `chore(db): document secret key requirement for the locked-down schema` junto con `database/schema.sql`, si no se subió antes.

### Tarea 2: Autenticación en el backend

**Archivos:**
- Crear: `backend/app/auth.py` (dependencias), `backend/app/services/auth_service.py`, `backend/app/schemas/auth.py`, `backend/app/routers/auth.py`, `backend/tests/test_auth_api.py`
- Modificar: `backend/app/services/errores.py`, `backend/app/main.py`, `backend/app/database.py`

**Interfaces:**
- Produce:
  - Errores `NoAutenticado`, `Prohibido` y `ServicioNoDisponible(Exception)`.
  - `database.cliente_auth() -> Client`, un cliente nuevo sin persistencia de sesión.
  - `auth.usuario_actual(authorization: str | None = Header(None)) -> Usuario`, que lanza `NoAutenticado`.
  - `auth.usuario_opcional(...) -> Usuario | None`.
  - `Usuario(BaseModel): id: str, email: str, participante_id: int | None, nick: str | None`.
  - `Sesion(BaseModel): access_token: str, refresh_token: str, expires_at: int, usuario: Usuario`.
  - `AuthService.registrar(db, email, password, nick) -> Sesion`, `iniciar_sesion(email, password) -> Sesion`, `refrescar(refresh_token) -> Sesion` y `usuario_desde_token(db, token) -> Usuario`.

- [ ] **Paso 1:** escribir tests con `fastapi.testclient.TestClient` que sustituyen `AuthService` con `monkeypatch`:
  - `test_yo_sin_token_401`: `GET /auth/yo` responde 401.
  - `test_yo_con_token_valido`: con `usuario_desde_token` mockeado, responde 200 y el `id` esperado.
  - `test_registro_password_corta_422`: un password de menos de 6 caracteres responde 422.
  - `test_login_credenciales_malas_401`: `iniciar_sesion` lanza `NoAutenticado` y la respuesta es 401.
- [ ] **Paso 2:** `.venv/Scripts/python -m pytest tests/test_auth_api.py -v` falla porque los módulos no existen.
- [ ] **Paso 3:** implementar.
  - Schemas: `RegistroCreate` (EmailStr; `password` de 6 a 72 caracteres; `nick` con el mismo `Nick` de `schemas/participante.py`), `LoginCreate` y `RefreshCreate`. Añadir `email-validator` solo si `EmailStr` lo exige; si no, validar con `StringConstraints(pattern=...)`.
  - Servicio: los errores de `supabase_auth` con credenciales inválidas se traducen a `NoAutenticado("Email o contraseña incorrectos")`. Un email ya registrado da `Conflicto` y un nick repetido da `ValueError`. Si el insert del participante falla, se borra el usuario con `auth.admin.delete_user`.
  - `usuario_desde_token` llama a `db.auth.get_user(token)` y busca el participante por `usuario_id`.
  - Handlers en `main.py`: 401, 403 y 503.
- [ ] **Paso 4:** los tests pasan, y `pytest` completo sigue en verde (42 + nuevos).
- [ ] **Paso 5:** prueba real contra Supabase: registro, `GET /auth/yo` con el token, login, refresh y registro repetido (409). Borrar el usuario de prueba desde el panel.
- [ ] **Paso 6:** commit `feat(auth): add registration, login and token refresh via Supabase Auth`.

### Tarea 3: Permisos, modo de juego y creador del torneo

**Archivos:**
- Crear: `backend/app/services/permisos.py`, `backend/tests/test_permisos.py`
- Modificar: `backend/app/models/estados.py` (enum `ModoJuego`), `schemas/torneo.py`, `schemas/participante.py`, `services/torneo_service.py`, `services/participante_service.py`, routers `participantes.py`, `torneos.py` y `combates.py`

**Interfaces:**
- Consume: `usuario_actual`, `Usuario`, `Prohibido` (tarea 2).
- Produce:
  - `ModoJuego(str, Enum): manual, cartas`.
  - `lados_controlados(usuario_id: str, p1_usuario: str | None, p2_usuario: str | None, creador_id: str | None) -> set[int]`.
  - `puede_editar_participante(usuario_id: str, participante: dict) -> bool`.
  - `TorneoService.resolver_combate(db, combate: dict, ganador_id: int) -> None`: update condicional, avance de ronda y fin de torneo. Se extrae de `registrar_resultado`, que pasa a llamarlo.
  - `TorneoCreate.modo_juego: ModoJuego = ModoJuego.manual`.
  - `TorneoResumen` gana `modo_juego` y `creador_id: str | None`. `ParticipanteInscrito` y `ParticipanteResponse` ganan `usuario_id: str | None`.
- Firmas nuevas de servicio:
  - `crear_torneo(db, datos, creador_id)`.
  - `generar_cuadro(db, torneo_id, usuario_id)`.
  - `registrar_resultado(db, combate_id, ganador_id, usuario_id)`.
  - `actualizar/eliminar participante(db, id, ..., usuario_id)`.

- [ ] **Paso 1:** escribir los tests puros:
  - `lados_controlados("u1", "u1", "u2", "c") == {1}`
  - `lados_controlados("c", None, None, "c") == {1, 2}`
  - `lados_controlados("c", "u1", None, "c") == {2}`
  - `lados_controlados("x", "u1", "u2", "c") == set()`
  - `lados_controlados("c", None, None, None) == set()`
  - `puede_editar_participante("u1", {"usuario_id": None})` es `True`
  - `puede_editar_participante("u1", {"usuario_id": "u2"})` es `False`
- [ ] **Paso 2:** los tests fallan.
- [ ] **Paso 3:** implementar `permisos.py`. Después, en los servicios:
  - Editar o borrar un participante ajeno lanza `Prohibido("Solo su dueño puede modificar este participante")`.
  - `generar_cuadro` y `registrar_resultado` sin ser el creador lanzan `Prohibido("Solo el creador del torneo puede hacerlo")`.
  - `registrar_resultado` en modo `cartas` lanza `Conflicto("En modo cartas el ganador se decide jugando la partida")`.
  - Los routers de escritura reciben `usuario: Usuario = Depends(usuario_actual)` y los GET siguen públicos.
- [ ] **Paso 4:** `pytest` en verde. Prueba real:
  - Crear un torneo con el token de A.
  - Generar el cuadro con B devuelve 403 y con A devuelve 200.
  - Un POST sin token devuelve 401.
  - Un resultado manual en un torneo de modo `cartas` devuelve 409.
- [ ] **Paso 5:** commit `feat(torneos): add game mode, tournament ownership and write permissions`.

### Tarea 4: Catálogo de personajes

**Archivos:**
- Crear: `backend/app/services/ki.py`, `backend/app/services/personaje_service.py`, `backend/app/scripts/__init__.py`, `backend/app/scripts/sincronizar_personajes.py`, `backend/tests/test_ki.py`, `backend/tests/test_personajes.py`
- Modificar: `backend/requirements.txt` (`httpx==0.28.1`)

**Interfaces:**
- Produce:
  - `parsear_ki(texto: str | None) -> float | None`.
  - `asignar_niveles(personajes: list[dict], niveles: int = 5) -> list[dict]`, que añade la clave `nivel` 1..5 según `ki`.
  - `PersonajeService.sincronizar(db) -> int`, que devuelve el número de personajes guardados.
  - `PersonajeService.asegurar_catalogo(db) -> None`, que sincroniza si `personajes` está vacía y lanza `ServicioNoDisponible` si la API falla.
  - `PersonajeService.por_nivel(db) -> dict[int, list[dict]]`.

- [ ] **Paso 1:** escribir los tests:
  - `parsear_ki("60.000.000") == 60_000_000`, `parsear_ki("280,000,000") == 280_000_000` y `parsear_ki("42.000 ") == 42_000`.
  - `parsear_ki("3.2 Billion") == 3.2e9`, `parsear_ki("15 septillion") == 15e24` y `parsear_ki("1.5 septllion") == 1.5e24`.
  - `parsear_ki("0")`, `parsear_ki("unknown")`, `parsear_ki("969 Googolplex")`, `parsear_ki("")` y `parsear_ki(None)` son `None`.
  - `test_niveles_equilibrados`: con 43 personajes de ki 1..43, los tamaños por nivel son `[8, 9, 9, 8, 9]` u otro reparto con diferencia máxima 1. El nivel 1 contiene el ki 1 y el nivel 5 el 43.
  - `test_niveles_monotonos`: cualquier ki del nivel n es ≤ que cualquier ki del nivel n+1.
- [ ] **Paso 2:** los tests fallan.
- [ ] **Paso 3:** implementar.
  - `asignar_niveles`: ordenar por `(ki, id)` y asignar `nivel = i * niveles // len + 1`.
  - `sincronizar`:
    - Hacer `GET /api/characters?limit=1000` y luego `GET /api/characters/{id}` para cada personaje jugable, con `httpx.Client(timeout=10)`.
    - La transformación es la de mayor ki parseable; si ninguna lo tiene, queda en null.
    - Hacer upsert por `id` y borrar los personajes que ya no son jugables, salvo los que use alguna carta.
    - Si falla cualquier petición de red, se lanza `ServicioNoDisponible("No se pudo contactar con la API de Dragon Ball")` antes de escribir nada.
  - El script ejecuta `sincronizar(get_supabase())` e imprime el total.
- [ ] **Paso 4:** los tests pasan. Después, `python -m app.scripts.sincronizar_personajes` imprime `43` y la tabla tiene 43 filas con niveles del 1 al 5.
- [ ] **Paso 5:** commit `feat(cartas): sync Dragon Ball characters into a tiered catalog`.

### Tarea 5: Reglas puras del juego

**Archivos:**
- Crear: `backend/app/services/reglas_cartas.py`, `backend/tests/test_reglas_cartas.py`

**Interfaces:**
- Produce:
  - Constantes `CARTAS_POR_MAZO`, `MANOS_PARA_GANAR` y `MAX_MANOS`.
  - `repartir_mazos(por_nivel: dict[int, list[int]], rng: random.Random) -> tuple[list[int], list[int]]` (ids de personaje).
  - `ki_efectivo(personaje: dict, transforma: bool) -> float`, que lanza `ValueError` si transforma sin transformación.
  - `ganador_mano(ki1: float, ki2: float) -> int | None`.
  - `resultado_partida(manos: list[dict], rng: random.Random) -> tuple[int, str] | None`. Recibe las manos resueltas con `ki1`, `ki2` y `ganador_lado`, y devuelve `(lado, motivo)` o `None` si la partida sigue.

- [ ] **Paso 1:** escribir los tests:
  - `test_reparto_cinco_por_lado_una_por_nivel`: con 5 niveles de 8 ids, cada mazo tiene 5 cartas, sin repetidos entre los dos mazos, y la carta i de cada mazo es del nivel i+1.
  - `test_reparto_nivel_con_un_personaje_falla`: si un nivel tiene menos de 2 personajes, lanza `ValueError`.
  - `test_ki_efectivo`: `{"ki": 10, "transformacion_ki": 50}` da 10 sin transformar y 50 transformando. `{"ki": 10, "transformacion_ki": None}` con `transforma=True` lanza `ValueError`.
  - `ganador_mano(5, 3) == 1`, `ganador_mano(3, 5) == 2` y `ganador_mano(4, 4) is None`.
  - `test_fin_por_tres_manos`: tres manos ganadas por el lado 2 dan `(2, "manos")`.
  - `test_sigue_en_juego`: con 2-1 tras 3 manos, el resultado es `None`.
  - `test_cinco_manos_mas_puntos`: un 2-1 con 2 empates da `(1, "manos")`.
  - `test_desempate_por_ki`: un 2-2 con un empate, donde la suma de ki del lado 2 es mayor, da `(2, "desempate")`.
  - `test_desempate_sorteo`: un 5-5 todo empates con el mismo ki da `(rng.choice([1, 2]), "desempate")`, comprobado con `random.Random(0)`.
- [ ] **Paso 2:** los tests fallan.
- [ ] **Paso 3:** implementar. En `repartir_mazos`, para cada nivel en orden se hace `a, b = rng.sample(ids, 2)` y `a` va al lado 1.
- [ ] **Paso 4:** los tests pasan.
- [ ] **Paso 5:** commit `feat(cartas): add pure card game rules`.

### Tarea 6: Servicio y endpoints de partida

**Archivos:**
- Crear: `backend/app/services/partida_service.py`, `backend/app/schemas/partida.py`, `backend/app/routers/partidas.py`, `backend/tests/test_partida_vista.py`
- Modificar: `backend/app/routers/combates.py` (`POST /{id}/partida`), `backend/app/main.py`, `schemas/torneo.py` y `services/torneo_service.py` (`CombateResponse.partida_id: int | None`)

**Interfaces:**
- Consume: `lados_controlados`, `TorneoService.resolver_combate` (tarea 3), `PersonajeService.asegurar_catalogo/por_nivel` (tarea 4) y todo `reglas_cartas` (tarea 5).
- Produce:
  - `PartidaService.iniciar(db, combate_id, usuario) -> dict`. Es idempotente: devuelve la partida existente si ya la hay, y si el insert choca con `unique combate_id` relee la existente.
  - `PartidaService.vista(db, partida_id, usuario: Usuario | None) -> dict`.
  - `PartidaService.jugar(db, partida_id, usuario, lado, carta_id, transformar) -> dict`, que devuelve la vista.
  - `PartidaService.abandonar(db, partida_id, usuario, lado) -> dict`.
  - Función pura `construir_vista(partida, cartas, manos, personajes, participantes, mis_lados) -> dict`.
  - Schemas: `JugadaCreate {lado: Literal[1, 2], carta_id: int, transformar: bool = False}`, `AbandonoCreate {lado: Literal[1, 2]}` y `PartidaVista`:

```text
PartidaVista {
  id, combate_id, torneo_id, estado, mano_actual, ganador_lado, motivo_fin,
  mis_lados: list[int],
  lados: [LadoVista {lado, participante_id, nick, logo, puntos, transformacion_usada,
                     cartas_restantes, ha_elegido, mazo: list[CartaVista] | null}],
  manos: [ManoVista {numero, carta1: CartaVista, carta2: CartaVista,
                     transforma1, transforma2, ki1, ki2, ganador_lado}]   # solo las resueltas
}
CartaVista { id, personaje_id, nombre, imagen, raza, ki, ki_texto, nivel,
             transformacion_nombre, transformacion_imagen, transformacion_ki_texto, usada }
```

- [ ] **Paso 1:** escribir los tests de `construir_vista` con datos en memoria:
  - `test_espectador_no_ve_mazos`: con `mis_lados=[]`, los dos `mazo` son `None`.
  - `test_jugador_ve_solo_su_mazo`: con `mis_lados=[1]`, `lados[0].mazo` tiene 5 cartas y `lados[1].mazo` es `None`.
  - `test_carta_pendiente_oculta`: si en la mano pendiente el lado 2 ya eligió, para `mis_lados=[1]` se cumple `lados[1].ha_elegido is True`, ninguna clave de la vista serializada contiene el id de esa carta y `manos` solo trae las resueltas.
  - `test_hot_seat_ve_ambos`: con `mis_lados=[1, 2]`, se ven los dos mazos.
- [ ] **Paso 2:** los tests fallan.
- [ ] **Paso 3:** implementar el servicio.
  - **`iniciar`**:
    - Requiere un torneo en modo `cartas`, un combate `pendiente` con dos participantes y que el usuario controle algún lado.
    - Llama a `asegurar_catalogo` antes de insertar nada.
    - Inserta `partidas`, después 10 filas en `cartas_partida` y la `manos` número 1.
    - Si falla un insert posterior al de `partidas`, borra la partida (cascade) y relanza el error.
  - **`jugar`**:
    1. Comprueba `lado in mis_lados` (si no, `Prohibido("No controlas este lado")`) y `estado == 'en_juego'` (si no, `Conflicto`).
    2. Comprueba que la carta pertenece al lado y no está usada, y que transformar es válido (`ki_efectivo`).
    3. Si transforma, hace un update condicional de `transformacion_usada{lado}`.
    4. Marca la carta como usada (`.eq("usada", False)`) y guarda `carta{lado}_id`, `transforma{lado}` y `ki{lado}` en la mano pendiente (`.is_(f"carta{lado}_id", "null")`). Si un update condicional no devuelve filas: `Conflicto("Ya elegiste carta en esta mano")`.
    5. Si las dos cartas están puestas, intenta resolver con `update estado='resuelta', ganador_lado=... where estado='pendiente'`. Solo si devuelve fila: recalcula los puntos desde las manos resueltas y llama a `resultado_partida`.
    6. Con resultado: finaliza la partida (`estado`, `ganador_lado`, `motivo_fin`) y llama a `resolver_combate` con el participante ganador. Sin resultado: inserta la mano `numero + 1` y actualiza `mano_actual` (ignorar el duplicado de `unique`).
  - **`abandonar`**: finaliza con el lado contrario y `motivo_fin = 'abandono'`.
  - **`obtener_detalle`**: añade `partida_id` a cada combate con una sola consulta `partidas.in_("combate_id", ids)`.
  - **Routers**:
    - `POST /combates/{id}/partida` → `PartidaVista`.
    - `GET /partidas/{id}` con `usuario_opcional`.
    - `POST /partidas/{id}/jugadas` y `POST /partidas/{id}/abandonar` con `usuario_actual`.
- [ ] **Paso 4:** `pytest` en verde. Prueba real con un script temporal en el scratchpad que no se sube:
  - Partida hot-seat completa hasta que el torneo avanza de ronda.
  - Partida online con los tokens de A y B.
  - B jugando el lado de A devuelve 403.
  - Dos `jugar` simultáneos con la última carta, con `ThreadPoolExecutor`, dejan una sola mano resuelta y los puntos correctos.
  - La vista del espectador no contiene la carta pendiente.
- [ ] **Paso 5:** commit `feat(cartas): play tournament fights as card games`.

### Tarea 7: Autenticación en el frontend

**Archivos:**
- Crear:
  - `frontend/src/app/models/auth.ts`
  - `frontend/src/app/services/auth.service.ts` y `auth.service.spec.ts`
  - `frontend/src/app/auth/auth.interceptor.ts` y `auth.guard.ts`
  - Componentes `components/login/` y `components/registro/`
- Modificar: `app.config.ts` (`provideHttpClient(withInterceptors([authInterceptor]))`), `app.routes.ts`, `app.html`, `app.ts` y `app.scss`

**Interfaces:**
- Consume: `/auth/*` (tarea 2).
- Produce:
  - `Usuario {id, email, participante_id, nick}` y `Sesion {access_token, refresh_token, expires_at, usuario}`.
  - `AuthService`:
    - `usuario: Signal<Usuario | null>` y `token(): string | null`.
    - `login(email, password)`, `registro(email, password, nick)` y `refrescar()`, todas `Observable<Sesion>`.
    - `logout(): void`.
    - Guarda la sesión en `localStorage['tk3.sesion']` con try/catch.
  - `authInterceptor`:
    - Añade `Authorization: Bearer` a las peticiones a `API_URL`, salvo a `/auth/login`, `/auth/registro` y `/auth/refresh`.
    - Ante un 401 llama una vez a `refrescar()` y repite la petición. Si falla, hace `logout()` y navega a `/login?volver=<url>`.
  - `authGuard: CanActivateFn`, que sin usuario devuelve `UrlTree` a `/login?volver=...`.

- [ ] **Paso 1:** escribir el test Vitest de `AuthService` con `HttpTestingController`:
  - `login` guarda la sesión y `usuario()` deja de ser null.
  - `logout` la borra.
  - Una sesión corrupta en localStorage no rompe el arranque y deja `usuario()` en null.
- [ ] **Paso 2:** `npx ng test --watch=false` falla.
- [ ] **Paso 3:** implementar.
  - Páginas `/login` y `/registro`: formularios con validación, errores con `mensajeError` y redirección a `volver` o a `/torneos`.
  - Cabecera: "Entrar" sin sesión; nick y "Salir" con sesión.
  - Proteger con `authGuard` las rutas `participantes/nuevo`, `participantes/:id/editar` y `torneos/nuevo`.
- [ ] **Paso 4:** los tests pasan, junto con `npx prettier --check src` y `npx ng build`.
- [ ] **Paso 5:** commit `feat(frontend): add login, registration and session handling`.

### Tarea 8: Permisos y modo de juego en el frontend

**Archivos:**
- Modificar:
  - `models/torneo.ts` y `models/participante.ts` (`modo_juego`, `creador_id`, `usuario_id`, `partida_id`)
  - `components/torneo-form` (selector de modo)
  - `components/torneo-detail` y `components/cuadro`
  - `components/participante-list` (ocultar editar/borrar si no se puede)

**Interfaces:**
- Consume: `AuthService.usuario` (tarea 7) y `CombateResponse.partida_id` (tarea 6).
- Produce: `Cuadro` gana los inputs `modo: 'manual' | 'cartas'` y `puedeGestionar: boolean`, y el output `jugar: OutputEmitterRef<number>` con el id del combate.

- [ ] **Paso 1:** implementar.
  - El formulario de torneo tiene un selector "Cómo se decide cada combate": "Lo registra el organizador" (`manual`) o "Partida de cartas Dragon Ball" (`cartas`).
  - En modo manual, los botones de ganador se muestran solo si `puedeGestionar`.
  - En modo cartas, cada combate pendiente con dos rivales muestra "Jugar" si el usuario controla algún lado, o "Ver partida" si ya existe `partida_id`. El detalle llama a `POST /combates/{id}/partida` y navega a `/partidas/:id`.
  - "Generar cuadro" se muestra solo al creador.
- [ ] **Paso 2:** `npx ng test --watch=false`, `npx prettier --check src` y `npx ng build` en verde.
- [ ] **Paso 3:** commit `feat(frontend): respect ownership and game mode in tournaments`.

### Tarea 9: Página de partida y cartas

**Archivos:**
- Crear:
  - `frontend/src/app/models/partida.ts`
  - `services/partida.service.ts`
  - `components/carta/` y `components/partida/`
  - `components/partida/turno.ts` y `turno.spec.ts`
- Modificar: `app.routes.ts` (`partidas/:id`)

**Interfaces:**
- Consume: `PartidaVista` y los endpoints de la tarea 6.
- Produce:
  - Tipos TS iguales a `PartidaVista`, `LadoVista`, `ManoVista` y `CartaVista`.
  - `PartidaService`: `iniciar(combateId)`, `obtener(id)`, `jugar(id, jugada)` y `abandonar(id, lado)`, todos `Observable<PartidaVista>`.
  - `ladoEnTurno(vista: PartidaVista): 1 | 2 | null`: el primer lado de `mis_lados` que no ha elegido en la mano pendiente, o `null` si la partida terminó o ya no le toca a nadie de `mis_lados`.
  - `Carta`, un componente con los inputs `carta: CartaVista`, `oculta: boolean`, `seleccionada: boolean` y `transformada: boolean`, y el output `elegir`.

- [ ] **Paso 1:** escribir los tests de `ladoEnTurno`:
  - Con `mis_lados=[1, 2]` y nadie ha elegido, devuelve 1.
  - Si el lado 1 ya eligió, devuelve 2.
  - Con `mis_lados=[2]` y el lado 2 ya eligió, devuelve `null`.
  - Con la partida finalizada, devuelve `null`.
- [ ] **Paso 2:** los tests fallan.
- [ ] **Paso 3:** implementar la página.
  - Marcador con nicks, logos y puntos, y número de mano "Mano N de 5".
  - El mazo del lado en turno se muestra con imagen, nombre, ki (`ki_texto`) y nivel. Al seleccionar una carta con transformación disponible aparece el interruptor "Transformar en X (ki_texto)".
  - "Jugar carta" envía la jugada.
  - En hot-seat, entre un turno y otro se muestra la tapa a pantalla completa "Turno de {nick}: pásale el dispositivo" con el botón "Ver mis cartas", para que nadie vea el mazo ajeno.
  - Mientras se espera al rival online, se muestra "Esperando a {nick}…" y se hace polling cada 2000 ms con `setInterval`, limpiado en `DestroyRef`. El polling se detiene al finalizar.
  - Al resolverse una mano se revelan las dos cartas con el ganador destacado, en una única transición que respeta `prefers-reduced-motion`.
  - Al final se muestra el banner del ganador con el motivo ("por manos", "por desempate de ki", "por abandono") y un enlace "Volver al torneo".
  - "Abandonar" pide confirmación.
  - Un espectador ve el marcador y las manos resueltas, sin mazos.
- [ ] **Paso 4:** tests, Prettier y build en verde. Después, comprobación visual a 375 px y 1280 px con capturas.
- [ ] **Paso 5:** commit `feat(frontend): add card game page`.

### Tarea 10: Documentación y prueba de punta a punta

**Archivos:**
- Modificar: `README.md`, `backend/README.md` (endpoints de auth y partidas, códigos 401/403/503, reglas del juego, script de sincronización) y `frontend/README.md`

- [ ] **Paso 1:** e2e con playwright-core y Edge desde el scratchpad, sin subirlo:
  - Registro de A y B en dos contextos de navegador.
  - A crea los participantes locales X e Y y un torneo en modo cartas con A, B, X e Y.
  - A juega en hot-seat el combate X contra Y.
  - A y B juegan online su combate, cada uno en su contexto. Hay que comprobar que B nunca ve la carta de A antes de la resolución.
  - El torneo termina con campeón.
  - Recargar la página a mitad de partida mantiene el estado.
- [ ] **Paso 2:** actualizar los README.
- [ ] **Paso 3:** `pytest`, `npx ng test --watch=false`, `npx prettier --check src` y `npx ng build` en verde. Commit `docs: document accounts and card game`, y merge `--no-ff` de `feat/juego-cartas` a `main` tras la revisión final.
