# TK3 – KO Tournament Manager

Aplicación web para crear y gestionar torneos de eliminación directa (KO): participantes, cuadro con BYEs, resultados, campeón e informes.

| Capa          | Tecnología              | Carpeta     |
|---------------|-------------------------|-------------|
| Frontend      | Angular 21              | `frontend/` |
| Backend       | Python · FastAPI        | `backend/`  |
| Base de datos | Supabase (Postgres)     | `database/` |

Flujo: Angular → HTTP/JSON → API FastAPI → Supabase.

## Puesta en marcha

1. **Base de datos**: ejecutar `database/schema.sql` en el SQL Editor de Supabase.
2. **Backend** (puerto 8000):
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   pip install -r requirements.txt
   cp .env.example .env            # rellenar SUPABASE_URL y SUPABASE_KEY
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

## Estado

- [x] Fase 1 · Base del proyecto y participantes
- [x] Fase 2 · Creación de torneos y cuadro KO
- [x] Fase 3 · Resultados, avance de rondas y campeón
- [ ] Fase 4 · Informes, revisión y entrega

Plan completo: [`Plan_TK3_Tournament_Manager_2026_2027 (1).md`](<Plan_TK3_Tournament_Manager_2026_2027 (1).md>)
