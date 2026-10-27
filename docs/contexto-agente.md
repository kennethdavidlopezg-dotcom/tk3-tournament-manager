# Contexto para el siguiente agente

Estado a 2026-10-27. Léelo junto con `docs/plan-warhammer-40k.md` (plan por bloques) y los `README.md`.

## Qué es el proyecto

TK3 Cruzada: gestor de torneos de Warhammer 40K (10ª edición). Los jugadores montan listas de ejército validadas, se inscriben con ellas en torneos, reportan resultados y el rival o el organizador los confirman. La partida se juega en mesa; la app no simula combate. Empezó como torneo con juego de cartas de Dragon Ball y se está reconvirtiendo.

## Stack

- **Backend:** FastAPI + capa SQL propia con `text()` de SQLAlchemy (`backend/app/database.py`: `db.todos/uno/ejecutar`), sin ORM. Motor en AUTOCOMMIT (pymysql). Auth propia: bcrypt + JWT 1 h + refresh tokens rotados en `tk3tm_sesiones`. Python 3.14 en `backend/.venv`.
- **BD:** MariaDB remota **compartida** con otras apps de clase. Solo se tocan tablas con prefijo `tk3tm_`. Credenciales solo en `backend/.env` (nunca commitear). Si la API da 503 "base de datos no disponible", comprobar que `.env` no tenga los valores de `.env.example`.
- **Esquema:** `database/schema.sql` (completo) + migraciones en `database/migraciones/01-unidades.sql`, `02-listas.sql`, `03-torneos-40k.sql`, ya aplicadas a la BD compartida.
- **Datos 40K:** submódulo git `database/openhammer` (OpenHammer, commit fijado). Se importa con `python -m app.scripts.importar_unidades` a `tk3tm_unidades`. Decisión del usuario: usar el clon, **nunca su API**.
- **Frontend:** Angular 21, componentes standalone, signals, zoneless, Vitest, Prettier, `withComponentInputBinding`.
- **Arranque:** `iniciar.bat` en la raíz (backend :8000, frontend :4200). `uvicorn --reload` a veces no detecta cambios: reiniciar el servidor.

## Hecho (todo en `main`, sin push)

1. **Catálogo de unidades** (`unidad_service.py`, `GET /unidades`, `GET /unidades/facciones`). Las variantes de puntos de BSData son umbrales ("desde N miniaturas"), guardados como `tamanos`; algunas unidades no tienen `min_models` (se usa 1).
2. **Listas de ejército** (`lista_service.py`, CRUD `/listas`). Puntos y validez se calculan al leer (`evaluar`); se pueden guardar borradores. No se edita una lista inscrita en un torneo sin terminar, ni se borra si está inscrita en alguno (409).
3. **Torneos 40K con inscripción por lista** (`POST/DELETE /torneos/{id}/inscripcion`). Estados `inscripcion → en_curso → finalizado`. El organizador genera el cuadro (≥2 inscritos).
4. **Reporte y confirmación** (`/combates/{id}/resultado|reporte|confirmar|rechazar`). Combate `pendiente → reportado → finalizado` (finalizado = confirmado). Si reporta el organizador, queda confirmado. El cuadro solo avanza con resultados confirmados.
5. **Rediseño "Imperio gótico"** (rama `feat/interfaz-imperio-gotico`): Grenze Gotisch + Alegreya Sans; en `styles.scss`, tokens y clases `.placa`, `.sello`, `.boton`, `.opciones`. Tamaños de batalla fijos (`TAMANOS_BATALLA` en `models/lista.ts`: 1000/2000/3000), formularios mínimos, cuadro animado, y el juego de cartas eliminado **del frontend**. La página de Jugadores se mantiene a propósito.

Tests: 105 del backend (`pytest`) y 8 del frontend (`ng test`) pasan; el build compila.

## Pendiente (en este orden)

- **Bloque 6, parte backend:** quitar el juego de cartas. Hay que borrar `tk3tm_partidas`, `tk3tm_manos`, `tk3tm_cartas_partida`, `tk3tm_personajes` y la columna `modo_juego`, y también la ruta `/combates/{id}/partida`, sus servicios, esquemas y tests. **El usuario aún NO ha confirmado el borrado de tablas: pedir confirmación antes de ejecutar cualquier DROP.** Hay que actualizar `schema.sql` y añadir la migración `04-...sql`.
- **Bloque 5:** sistema suizo y clasificación: rondas configurables (por defecto ⌈log2 n⌉), emparejamiento por victorias sin repetir rival, bye al impar, empates; clasificación por victorias, puntos de torneo, Buchholz y diferencia de puntos de batalla. El formato `suizo` se añade al enum `Formato`, y el frontend necesita un selector de formato mínimo en `torneo-form`.
- **Bloque 7:** ranking global y estadísticas por jugador (V/D/E, winrate, torneos, mejor posición), solo con resultados confirmados. Sustituye a la página Informes.
- **Bloque 8 (opcional):** doble eliminación.
- Antes del 2026-12-02 el usuario debe entregar un vídeo de al menos 5 minutos (eso lo hace el usuario).

## Normas de trabajo

- Responder al usuario en español y de forma concisa; código, comentarios y commits en inglés.
- El usuario quiere que el agente haga el trabajo él mismo, gastando pocos tokens pero bien usados, y ejecutando los bloques de dos en dos.
- Git: rama `feat/<nombre-funcional>` (sin "fase N"), Conventional Commits, merge `--no-ff` a `main`, sin push salvo que se pida. Commits con el trailer `Co-Authored-By` que indique el entorno.
- Al cerrar un bloque: tests del backend, y build y tests del frontend.
- Pruebas E2E: scripts temporales con datos prefijados `zz` (usuarios `zz...@test.com`, torneos `zz ...`), que se borran al terminar. No se commitean.
- Windows: Avast intercepta TLS, así que `gh` y HTTPS desde Python fallan. Git funciona con `-c http.sslBackend=schannel`. No escribir ficheros desde PowerShell (problemas de codificación): usar herramientas de edición.
