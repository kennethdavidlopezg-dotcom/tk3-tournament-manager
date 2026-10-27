# TK3 – KO Tournament Manager

Aplicación web para crear y gestionar torneos de eliminación directa (KO): participantes, cuadro con BYEs, resultados, campeón e informes. Los combates se pueden decidir a mano o jugando una partida de cartas Dragon Ball, en el mismo dispositivo u online con cuentas de usuario.

| Capa          | Tecnología              | Carpeta     |
|---------------|-------------------------|-------------|
| Frontend      | Angular 21              | `frontend/` |
| Backend       | Python · FastAPI        | `backend/`  |
| Base de datos | Supabase (Postgres)     | `database/` |

Flujo: Angular → HTTP/JSON → API FastAPI → Supabase (Postgres + Auth). Los personajes salen de https://dragonball-api.com.

## Puesta en marcha

1. **Base de datos**: ejecutar `database/schema.sql` entero en el SQL Editor de Supabase (borra y crea todas las tablas). Las tablas quedan cerradas a las claves públicas: el backend usa la **Secret key** (`sb_secret_...`).
2. **Backend** (puerto 8000):
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   pip install -r requirements.txt
   cp .env.example .env            # SUPABASE_URL y SUPABASE_KEY (Secret key)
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

## Funcionalidades

- Participantes con logo, activos e inactivos.
- Torneos con cuadro KO aleatorio y BYEs, avance automático de rondas y campeón.
- Informes por participante e historial de cada torneo.
- Cuentas de usuario: registro e inicio de sesión. Quien crea un torneo lo gestiona; cada jugador con cuenta controla su propio participante.
- Modo cartas: cada combate se decide con una partida de cartas Dragon Ball (mazos aleatorios de 5 cartas, una por nivel de ki). Se juega en el mismo dispositivo con pantalla de "pásale el dispositivo" o online entre dos cuentas.

Plan original: [`Plan_TK3_Tournament_Manager_2026_2027 (1).md`](<Plan_TK3_Tournament_Manager_2026_2027 (1).md>) · Plan del juego de cartas: [`docs/plan-juego-cartas-online.md`](docs/plan-juego-cartas-online.md)
