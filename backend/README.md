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
- `POST /torneos` - Crear con inscripciones abiertas: `{"nombre": "Copa", "descripcion", "edicion": "10e", "limite_puntos": 2000, "max_jugadores": 16, "fecha_inicio": "2026-11-20", "participante_ids": []}`. `participante_ids` son jugadores locales sin lista. Quien lo crea es el organizador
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
- `POST /combates/{id}/resultado` - El organizador registra o corrige un resultado, confirmado al momento. Si el combate se estaba jugando en la Mesa de Guerra, la batalla queda interrumpida
- `POST /combates/{id}/batalla` - Abre la batalla de la Mesa de Guerra del combate y la crea la primera vez: bando 1 = participante 1, cada uno con su lista inscrita; un participante sin cuenta lo maneja el organizador. Al acabar, el servidor pasa el resultado al combate con los PV como puntos de batalla y avanza el cuadro. Un empate se desempata (el KO necesita ganador) y una victoria por desconexión queda `reportado`, a falta de que la confirme el rival o el organizador. Mientras la batalla está en juego, los jugadores no pueden reportar a mano

Todas devuelven el torneo actualizado.

### Batallas (Mesa de Guerra)

- `GET /batallas` - Batallas del usuario, la más reciente primero
- `POST /batallas/entrenamiento` - `{"lista_id": 4, "lista_rival_id": 5, "contra_ia": true}`: batalla con listas propias (sin rival, la misma lista). Contra la IA, el servidor juega el turno del bando 2 en cuanto el jugador termina el suyo; con `contra_ia: false` el usuario maneja los dos bandos en el mismo dispositivo
- `GET /batallas/{id}` - Estado autoritativo del motor y últimos eventos; tras recargar, la partida sigue donde estaba
- `GET /batallas/{id}/repeticion` - Todos los eventos y un fotograma por evento (ronda, turno, PV y posición y heridas de cada unidad), empezando por el despliegue. El servidor vuelve a aplicar las acciones del historial con la misma semilla, así que salen las mismas tiradas
- `GET /batallas/{id}/unidades/{unidad}/acciones` - Casillas a las que puede mover y objetivos a los que puede disparar o atacar
- `POST /batallas/{id}/acciones` - `{"accion_id": "<uuid>", "version": 3, "tipo": "mover", "unidad": "1-2", "destino": [4, 3]}`; también `disparar`/`combatir` con `objetivo`, `terminar_turno` y `rendirse`. El servidor valida turno, propiedad y reglas, tira los dados y devuelve el estado. Repetir el mismo `accion_id` no repite la acción; una `version` antigua devuelve 409

- `POST /batallas/{id}/reclamar-victoria` - En una batalla online, si el rival lleva 2 minutos sin conexión durante su turno, se gana por desconexión
- `WS /batallas/{id}/ws?token=<access token>` - Sala en vivo: el servidor avisa con `{"tipo": "version", "version": 8}` cuando cambia la batalla (el cliente vuelve a leerla por HTTP) y con `{"tipo": "presencia", "presentes": [1, 2]}` cuando un jugador entra o sale. Sin token se entra como espectador. Las salas viven en la memoria del proceso: con varios procesos de la API haría falta un bus compartido

Cada unidad de la lista sale a la mesa con las miniaturas de su tramo de puntos: una menos que el siguiente umbral (o el doble del anterior si es el último), porque los datos solo dan umbrales.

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

## Mesa de Guerra (motor de reglas)

`app/motor/` resuelve las batallas tácticas con funciones puras sobre un estado JSON: tablero hexagonal, movimiento, línea de visión, disparo, cuerpo a cuerpo, objetivos y final de batalla, con tiradas reproducibles a partir de una semilla. No depende de FastAPI ni de la base de datos. `app/motor/ia.py` es la IA de entrenamiento: cada unidad va a por un objetivo libre y ataca a la unidad enemiga más débil a su alcance, solo con acciones legales. Reglas: [`docs/reglas-mesa-de-guerra.md`](../docs/reglas-mesa-de-guerra.md).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Estructura del Proyecto

```
backend/
├── app/
│   ├── models/          # Enums de estado
│   ├── schemas/         # Esquemas Pydantic
│   ├── routers/         # Endpoints
│   ├── services/        # Lógica de negocio
│   ├── motor/           # Motor de reglas de Mesa de Guerra (puro)
│   ├── scripts/         # Importación del catálogo de unidades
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
