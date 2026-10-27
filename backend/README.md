# TK3 Tournament Manager - Backend

API REST para gestión de torneos KO usando FastAPI y MariaDB.

## Configuración Inicial

### 1. Variables de entorno
Crear archivo `.env` con:
```
DB_HOST=...
DB_PORT=3306
DB_USER=...
DB_PASSWORD=...
DB_NAME=...
JWT_SECRET=...   # python -c "import secrets; print(secrets.token_urlsafe(48))"
API_PORT=8000
API_HOST=0.0.0.0
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Ejecutar servidor
```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

O bien `python -m app.main`, que usa `API_HOST` y `API_PORT` del `.env`.

El servidor estará en `http://localhost:8000`

## Documentación de API

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Endpoints

Leer es público. Crear o modificar exige `Authorization: Bearer <access_token>` (se obtiene en `/auth/login` o `/auth/registro`).

### Cuentas

- `POST /auth/registro` - `{"email", "password", "nick"}`: crea la cuenta (ya confirmada) y su participante vinculado; devuelve la sesión
- `POST /auth/login` - `{"email", "password"}`: devuelve `{access_token, refresh_token, expires_at, usuario}`
- `POST /auth/refresh` - `{"refresh_token"}`: renueva la sesión
- `GET /auth/yo` - usuario de la sesión actual

### Participantes

- `GET /participantes` - Listar todos
- `GET /participantes?solo_activos=true` - Solo activos
- `GET /participantes/{id}` - Obtener uno
- `POST /participantes` - Crear nuevo
- `PUT /participantes/{id}` - Actualizar (un participante con cuenta solo lo modifica su dueño; uno sin cuenta, cualquier usuario)
- `PATCH /participantes/{id}/activar` - Activar
- `PATCH /participantes/{id}/desactivar` - Desactivar
- `DELETE /participantes/{id}` - Eliminar (409 si ya participa en torneos: se debe desactivar)

### Torneos

- `GET /torneos` - Listar (más reciente primero)
- `POST /torneos` - Crear con inscripciones abiertas: `{"nombre": "Copa", "descripcion", "edicion": "10e", "limite_puntos": 2000, "max_jugadores": 16, "fecha_inicio": "2026-11-20", "participante_ids": [], "modo_juego": "manual" | "cartas"}`. `participante_ids` son jugadores locales sin lista. Quien lo crea es el organizador
- `GET /torneos/{id}` - Detalle con participantes (y la facción y puntos de su lista) y combates
- `POST /torneos/{id}/inscripcion` - `{"lista_id": 4}`: el usuario inscribe a su jugador con una lista propia, válida, de la edición y dentro del límite (solo con estado `inscripcion` y plazas libres)
- `DELETE /torneos/{id}/inscripcion` - Retirarse mientras sigan abiertas
- `POST /torneos/{id}/generar-cuadro` - Cerrar inscripciones y sortear la primera ronda (una sola vez, solo el organizador, mínimo 2 inscritos)

Estados del torneo: `inscripcion → en_curso → finalizado`. Una lista inscrita en un torneo sin terminar no se puede editar, y una lista inscrita en cualquier torneo no se puede borrar (409).

### Combates

Estados: `pendiente → reportado → finalizado` (finalizado = confirmado; solo entonces avanza el cuadro).

- `POST /combates/{id}/reporte` - Un jugador del combate reporta: `{"ganador_id": 3, "puntos_batalla1": 70, "puntos_batalla2": 40, "notas": "..."}` (puntos de 0 a 100, opcionales). Si lo envía el organizador queda confirmado
- `POST /combates/{id}/confirmar` - El rival o el organizador confirma el resultado reportado (quien lo reportó no puede)
- `POST /combates/{id}/rechazar` - El rival o el organizador lo descarta y el combate vuelve a `pendiente`
- `POST /combates/{id}/resultado` - El organizador registra o corrige un resultado, confirmado al momento (solo en modo `manual`)

Todas devuelven el torneo actualizado.
- `POST /combates/{id}/partida` - Empezar la partida de cartas del combate, o devolver la ya empezada

### Partidas de cartas

- `GET /partidas/{id}` - Estado de la partida. Solo incluye los mazos de los lados que controla quien pregunta; la carta elegida en la mano en curso nunca se muestra hasta que se resuelve
- `POST /partidas/{id}/jugadas` - `{"lado": 1, "carta_id": 7, "transformar": false}`
- `POST /partidas/{id}/abandonar` - `{"lado": 1}`: gana el rival

### Unidades (Warhammer 40K)

- `GET /unidades?edicion=10e&faccion=Necrons&q=warrior` - Catálogo de unidades con puntos, tramos de puntos por tamaño y atributos
- `GET /unidades/facciones?edicion=10e` - Facciones con su número de unidades

Se importan del clon de OpenHammer (`database/openhammer`) con `python -m app.scripts.importar_unidades`; para actualizar, mover el submódulo (`git submodule update --remote`) y reimportar.

### Listas de ejército (con sesión, solo las propias)

- `GET /listas` - Listas del usuario
- `GET /listas/{id}` - Una lista
- `POST /listas` - `{"nombre", "faccion", "edicion": "10e", "limite_puntos": 2000, "unidades": [{"unidad_id", "tamano": 0, "cantidad": 1}]}`
- `PUT /listas/{id}` - Reemplaza la lista entera
- `DELETE /listas/{id}`

`tamano` es la posición del tramo de puntos de la unidad. Cada respuesta trae `puntos`, `es_valida` y `errores`, calculados al leer: límite de puntos, facción y edición de cada unidad, tramo existente y unidades retiradas del catálogo (`vigente = false`). Una lista no válida se guarda igual, como borrador; una facción o unidad inexistente da 400.

### Informes

- `GET /informes/participantes` - Torneos jugados/ganados, combates, victorias y derrotas por participante (ordenado por títulos y victorias; los BYEs no cuentan)
- `GET /torneos/{id}/historial` - Combates disputados del torneo, por ronda

### Códigos de error

- `400` datos no válidos según las reglas de negocio (nick repetido, participante inactivo…)
- `401` sin sesión o sesión caducada
- `403` sesión válida pero sin permiso (no eres el creador, no controlas ese lado…)
- `404` recurso inexistente
- `409` acción no permitida en el estado actual (cuadro ya generado, combate ya resuelto, torneo finalizado…)
- `422` cuerpo de la petición con formato incorrecto (validación Pydantic)
- `503` la base de datos no responde

### Ejemplo: Crear participante
```bash
curl -X POST http://localhost:8000/participantes \
  -H "Content-Type: application/json" \
  -d '{
    "nick": "Player1",
    "activo": true,
    "logo": null
  }'
```

## Cuadro KO y BYEs

La lógica está en `app/services/bracket.py` (funciones puras, sin acceso a BD):

- El cuadro tiene tantas plazas como la potencia de 2 inmediatamente superior al número de participantes.
- Las plazas sobrantes son BYEs y se reparten de forma uniforme en la primera ronda; un combate con BYE se da por resuelto al generarse.
- El combate `k` de la ronda `r + 1` lo disputan los ganadores de los combates `2k - 1` y `2k` de la ronda `r`.
- Al registrar el último resultado de una ronda se genera la siguiente automáticamente; tras la final el torneo pasa a `finalizado`, guarda el campeón y no admite más cambios.
- La restricción única `(torneo_id, ronda, posicion)` impide rondas duplicadas.

## Juego de cartas

- **Catálogo**: `app/services/personaje_service.py` carga en la tabla `personajes` el catálogo versionado en `app/data/personajes.json`: los personajes de dragonball-api.com con ki numérico (43), con su transformación más fuerte y repartidos en 5 niveles por ki. Se carga solo la primera vez y el juego nunca llama a la API (las imágenes siguen enlazadas a ella). Para regenerar el JSON desde la API y recargarlo: `python -m app.scripts.sincronizar_personajes`.
- **Quién juega cada lado**: el usuario del participante o, si es un participante sin cuenta, el creador del torneo. Si una misma persona controla los dos lados, la partida es en el mismo dispositivo.
- **Reglas** (`app/services/reglas_cartas.py`, funciones puras):
  - Cada lado recibe 5 cartas, una por nivel, sin repetir personaje.
  - En cada mano los dos eligen carta en secreto; gana el ki mayor y con el mismo ki nadie puntúa. Cada lado puede transformar una carta una vez por partida.
  - Gana quien llega a 3 manos. Tras 5 manos gana quien tenga más puntos; si empatan, la mayor suma de ki, y si también empatan, un sorteo.
  - Al terminar, el ganador pasa de ronda en el torneo igual que con un resultado manual.
- **Concurrencia**: las jugadas usan updates condicionales y la mano se resuelve con `pendiente → resuelta`, así que si los dos jugadores envían su carta a la vez la mano se resuelve una sola vez.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Estructura del Proyecto

```
backend/
├── app/
│   ├── models/          # Enums de estado y modo de juego
│   ├── schemas/         # Esquemas Pydantic
│   ├── routers/         # Endpoints
│   ├── services/        # Lógica de negocio
│   ├── scripts/         # Regeneración del catálogo de personajes
│   ├── auth.py          # Dependencias de sesión (usuario_actual, usuario_opcional)
│   ├── database.py      # Conexión a MariaDB (pool y consultas preparadas)
│   └── main.py          # Aplicación FastAPI
├── tests/               # Tests unitarios (pytest)
├── .env                 # Variables de entorno
├── .env.example         # Template
├── requirements.txt     # Dependencias
└── requirements-dev.txt # Dependencias de desarrollo (pytest)
```

## Notas sobre MariaDB

- Toda la conexión está en `app/database.py`: pool de SQLAlchemy con PyMySQL y consultas preparadas (`:parametro`); las credenciales salen del `.env`
- Todas las tablas usan el prefijo `tk3tm_`, porque la base de datos es compartida con otras aplicaciones
- Cada sentencia se confirma sola (autocommit), así las peticiones simultáneas ven al momento lo que escriben las demás; si falla la inscripción al crear un torneo, el torneo se elimina para no dejarlo vacío
- Las fechas son `TIMESTAMP` en UTC; `fecha_actualizacion` se actualiza sola con `ON UPDATE CURRENT_TIMESTAMP`
- Cuentas propias en `tk3tm_usuarios` (contraseña con bcrypt). El access token es un JWT de 1 hora; el refresh token dura 30 días, se guarda como hash en `tk3tm_sesiones` y se rota en cada `/auth/refresh`
- Si la base de datos no responde, la API devuelve 503
