# TK3 Tournament Manager - Backend

API REST para gestión de torneos KO usando FastAPI y Supabase.

## Configuración Inicial

### 1. Variables de entorno
Crear archivo `.env` con:
```
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your-supabase-publishable-key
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

### Participantes

- `GET /participantes` - Listar todos
- `GET /participantes?solo_activos=true` - Solo activos
- `GET /participantes/{id}` - Obtener uno
- `POST /participantes` - Crear nuevo
- `PUT /participantes/{id}` - Actualizar
- `PATCH /participantes/{id}/activar` - Activar
- `PATCH /participantes/{id}/desactivar` - Desactivar
- `DELETE /participantes/{id}` - Eliminar (409 si ya participa en torneos: se debe desactivar)

### Torneos

- `GET /torneos` - Listar (más reciente primero)
- `POST /torneos` - Crear inscribiendo participantes activos: `{"nombre": "Copa", "participante_ids": [1, 2, 3]}`
- `GET /torneos/{id}` - Detalle con participantes y combates
- `POST /torneos/{id}/generar-cuadro` - Sortear la primera ronda (una sola vez)

### Combates

- `POST /combates/{id}/resultado` - Registrar ganador: `{"ganador_id": 3}`. Devuelve el torneo actualizado

### Informes

- `GET /informes/participantes` - Torneos jugados/ganados, combates, victorias y derrotas por participante (ordenado por títulos y victorias; los BYEs no cuentan)
- `GET /torneos/{id}/historial` - Combates disputados del torneo, por ronda

### Códigos de error

- `400` datos no válidos según las reglas de negocio (nick repetido, participante inactivo…)
- `404` recurso inexistente
- `409` acción no permitida en el estado actual (cuadro ya generado, combate ya resuelto, torneo finalizado…)
- `422` cuerpo de la petición con formato incorrecto (validación Pydantic)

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

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Estructura del Proyecto

```
backend/
├── app/
│   ├── models/          # Enums de estado (torneo, combate)
│   ├── schemas/         # Esquemas Pydantic
│   ├── routers/         # Endpoints
│   ├── services/        # Lógica de negocio
│   ├── database.py      # Cliente Supabase
│   └── main.py          # Aplicación FastAPI
├── tests/               # Tests unitarios (pytest)
├── .env                 # Variables de entorno
├── .env.example         # Template
├── requirements.txt     # Dependencias
└── requirements-dev.txt # Dependencias de desarrollo (pytest)
```

## Notas sobre Supabase

- Todas las operaciones van directamente a Supabase vía API REST (supabase-py)
- La API REST no ofrece transacciones: si falla la inscripción al crear un torneo, el torneo se elimina para no dejarlo vacío
- Las fechas de creación/actualización las maneja Supabase automáticamente
