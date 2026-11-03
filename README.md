# TK3 Cruzada – Torneos de Warhammer 40K

Aplicación web para organizar torneos de Warhammer 40K: listas de ejército con el catálogo de 10ª edición, inscripción con lista, eliminación directa con BYEs o [sistema suizo](docs/sistema-suizo.md) con clasificación, resultados reportados y confirmados, campeón y ranking global. Incluye Mesa de Guerra, un juego táctico por turnos sobre un tablero hexagonal ([reglas](docs/reglas-mesa-de-guerra.md)); los combates de un torneo se juegan online entre los dos jugadores, sincronizados por WebSocket, y el resultado pasa solo al cuadro. También hay batallas de entrenamiento contra la IA o a dos manos, repetición de cualquier batalla terminada, mesa 3D holográfica con Three.js (cada tropa es un holograma con su número y nombre) y efectos de sonido opcionales ([plan](docs/plan-juego-tk3-cruzada-v2.md)).

| Capa          | Tecnología              | Carpeta     |
|---------------|-------------------------|-------------|
| Frontend      | Angular 21              | `frontend/` |
| Backend       | Python · FastAPI        | `backend/`  |
| Base de datos | MariaDB (remota)        | `database/` |

Flujo: Angular → HTTP/JSON → API FastAPI → MariaDB. Las cuentas las gestiona la propia API (bcrypt + JWT). Las unidades salen del clon local de OpenHammer.

## Puesta en marcha

0. **Clonar con el submódulo** de datos de Warhammer 40K: `git clone --recurse-submodules ...` (o `git submodule update --init` si ya está clonado). Trae una copia de [OpenHammer](https://github.com/EshanPrakash/openhammer-api) en `database/openhammer`; la app nunca llama a su API.
1. **Base de datos**: ejecutar `database/schema.sql` en la base MariaDB. Crea las tablas con el prefijo `tk3tm_` (la base es compartida) y no borra nada. En una base ya creada, aplicar en orden los scripts de `database/migraciones/`.
2. **Backend** (puerto 8000):
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   pip install -r requirements.txt
   cp .env.example .env            # DB_HOST, DB_USER, DB_PASSWORD, DB_NAME y JWT_SECRET
   python -m app.scripts.importar_unidades   # catálogo de unidades 10ª edición, con sus armas
   python -m uvicorn app.main:app --reload --port 8000
   ```
   Documentación interactiva: http://localhost:8000/docs
3. **Frontend** (puerto 4200):
   ```bash
   cd frontend
   npm install
   npm start
   ```
   Abrir http://localhost:4200
4. **Probar el juego online** en un solo ordenador: `probar-online.bat` arranca la app si no está en marcha, crea un torneo de 2 jugadores con su batalla entre las cuentas de prueba `zzprueba1@test.com` y `zzprueba2@test.com` (contraseña `prueba-online`) y abre una ventana de Edge por cuenta, cada una con su perfil. Al entrar se va directo a la mesa.

## Despliegue en Render

`render.yaml` es un Blueprint con dos servicios: `tk3-api` (FastAPI) y `tk3-web` (Angular estático). En Render: **New → Blueprint**, elegir este repositorio y rellenar las variables que pide:

- `tk3-api`: `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `ADMIN_EMAILS` y `CORS_ORIGINS` (URL del frontend, p. ej. `https://tk3-web.onrender.com`). `JWT_SECRET` se genera solo.
- `tk3-web`: `API_URL` (URL del backend sin `/` final, p. ej. `https://tk3-api.onrender.com`). Se incrusta al compilar: si cambia, hay que redesplegar el frontend.

La base MariaDB debe aceptar conexiones desde Render y tener aplicado `database/schema.sql`.

## Funcionalidades

- Participantes con logo, activos e inactivos.
- Torneos con cuadro KO aleatorio y BYEs, avance automático de rondas y campeón.
- Ranking global (victorias, empates, derrotas, % de victorias, torneos, títulos y mejor puesto; filtro por formato y por nick) e historial de cada torneo. Solo cuentan resultados confirmados.
- Cuentas de usuario: registro e inicio de sesión. Quien crea un torneo lo gestiona; cada jugador con cuenta controla su propio participante.
- Listas de ejército validadas por facción, edición y límite de puntos; inscripción en torneos con una lista.
- Resultados con puntos de batalla: un jugador los reporta y el rival o el organizador los confirma.

Plan original: [`Plan_TK3_Tournament_Manager_2026_2027 (1).md`](<Plan_TK3_Tournament_Manager_2026_2027 (1).md>) · Plan del juego online: [`docs/plan-juego-tk3-cruzada-v2.md`](docs/plan-juego-tk3-cruzada-v2.md)
