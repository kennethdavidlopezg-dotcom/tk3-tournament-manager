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
│   ├── participante-logo/   # Logo o iniciales del participante
│   ├── torneo-list/         # Listado de torneos con estado y campeón
│   ├── torneo-form/         # Creación: nombre + selector de participantes activos
│   ├── torneo-detail/       # Generar cuadro, progreso de ronda y campeón
│   ├── cuadro/              # Cuadro KO por rondas; elegir ganador
│   ├── historial/           # Combates disputados de un torneo
│   └── informes/            # Clasificación por participante
├── models/                  # Interfaces TypeScript
├── services/                # Comunicación HTTP con la API
├── api.config.ts            # URL base de la API
└── app.routes.ts            # Rutas
```

## Decisiones

- **Logos**: se guardan como data URL Base64 en la columna `logo` (PNG/JPG/WEBP/GIF, máx. 200 KB).
- **Filtro**: se carga la lista completa una vez y se filtra en cliente; los contadores de cada estado salen de la misma lista.
- **Errores**: `mensajeError()` convierte las respuestas de la API (400, 404, 409, 422, sin conexión) en un mensaje legible.
- **Cuadro**: todas las rondas se dibujan desde el principio; en las que aún no existen se muestra quién ha pasado ya (por ejemplo, tras un BYE).
- **Resultados**: elegir ganador pide confirmación porque un resultado guardado no se puede cambiar. La API devuelve el torneo completo, así que la siguiente ronda o el campeón aparecen sin recargar.
