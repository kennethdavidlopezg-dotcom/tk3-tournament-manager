# TK3 Tournament Manager - Frontend

Interfaz Angular 21 (componentes standalone, signals). Consume la API de `backend/` en `http://localhost:8000` (ver `src/app/api.config.ts`).

## Comandos

```bash
npm install
npm start                    # http://localhost:4200
npm run build                # build de producción en dist/
npm test -- --watch=false    # tests unitarios (Vitest)
```

## Estructura

```
src/app/
├── components/
│   ├── participante-list/   # Roster con filtro activos/inactivos
│   ├── participante-form/   # Alta y edición, subida de logo
│   └── participante-logo/   # Logo o iniciales del participante
├── models/                  # Interfaces TypeScript
├── services/                # Comunicación HTTP con la API
├── api.config.ts            # URL base de la API
└── app.routes.ts            # Rutas
```

## Decisiones

- **Logos**: se guardan como data URL Base64 en la columna `logo` (PNG/JPG/WEBP/GIF, máx. 200 KB).
- **Filtro**: se carga la lista completa una vez y se filtra en cliente; los contadores de cada estado salen de la misma lista.
- **Errores**: `mensajeError()` convierte las respuestas de la API (400, 422, sin conexión) en un mensaje legible.
