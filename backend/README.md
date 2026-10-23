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

El servidor estará en `http://localhost:8000`

## Documentación de API

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Endpoints Disponibles (Fase 1)

### Participantes

- `GET /participantes` - Listar todos
- `GET /participantes?solo_activos=true` - Solo activos
- `GET /participantes/{id}` - Obtener uno
- `POST /participantes` - Crear nuevo
- `PUT /participantes/{id}` - Actualizar
- `PATCH /participantes/{id}/activar` - Activar
- `PATCH /participantes/{id}/desactivar` - Desactivar
- `DELETE /participantes/{id}` - Eliminar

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

## Estructura del Proyecto

```
backend/
├── app/
│   ├── models/          # Modelos SQLAlchemy (referencia)
│   ├── schemas/         # Esquemas Pydantic
│   ├── routers/         # Endpoints
│   ├── services/        # Lógica de negocio
│   ├── database.py      # Cliente Supabase
│   └── main.py          # Aplicación FastAPI
├── .env                 # Variables de entorno
├── .env.example         # Template
└── requirements.txt     # Dependencias
```

## Notas sobre Supabase

- Los modelos SQLAlchemy se mantienen como referencia pero no se usan
- Todas las operaciones van directamente a Supabase via API REST
- Las fechas de creación/actualización las maneja Supabase automáticamente
