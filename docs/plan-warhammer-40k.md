# Warhammer 40K: plan por bloques

**Objetivo:** convertir TK3 en una app de gestión de torneos de Warhammer 40K según `tk3.md`: listas de ejército validadas, inscripción con lista, resultados reportados y confirmados, sistema suizo y ranking. El combate se juega en mesa; la app no lo simula.

**Ejecución:** dos bloques cada vez. Cada bloque tiene su rama (`feat/<nombre>`), commits convencionales y merge `--no-ff` a `main`. Al cerrar un bloque pasan los tests del backend y el build/tests del frontend.

## Decisiones respecto a `tk3.md`

| `tk3.md` | Decisión | Motivo |
|---|---|---|
| Clonar OpenHammer y extraer los JSON | Submódulo git en `database/openhammer`, fijado a un commit; un script importa a MariaDB | Los datos viven en git y nunca se llama a su API. Actualizar = mover el submódulo y reimportar |
| 10ª y 11ª edición | Solo 10ª; la columna `edicion` deja preparada la 11ª | Elegido por el usuario |
| SQLAlchemy ORM + Alembic | Se mantiene la capa SQL actual (`database.py`) y `schema.sql` + scripts en `database/migraciones/` | Ya funciona en la BD compartida; un ORM sería reescribir sin ganancia |
| python-jose + passlib | Se mantiene bcrypt + PyJWT con refresh tokens | Ya está hecho y probado; passlib está sin mantenimiento |
| UUID en todo | UUID en usuarios (ya); ids de BSData en unidades; autoincrement en el resto | Coherente con el esquema actual |
| Estados en inglés (`pending`, `reported`...) | En español (`pendiente`, `reportado`, `confirmado`) | Convención del proyecto |
| Doble eliminación | Opcional, al final | Es la pieza más compleja y la menos usada |

Los cambios en la BD compartida son solo sobre tablas `tk3tm_`. Los que borran datos (bloque 6) se confirman con el usuario antes de aplicarlos.

## Bloques

### 1. Catálogo de unidades (datos auto-hospedados)
- Submódulo `database/openhammer` → `github.com/EshanPrakash/openhammer-api`.
- Tabla `tk3tm_unidades`: id BSData, edición, facción, alianza (Imperium/Chaos/Xenos/Unaligned), nombre, tipo, puntos base, variantes de puntos por tamaño, mínimo/máximo de miniaturas, atributos (M, T, SV, W, LD, OC).
- Script `python -m app.scripts.importar_unidades`: lee los JSON del submódulo, sin red; inserta/actualiza y borra las unidades que ya no existen si ninguna lista las usa. Omite las unidades sin puntos.
- API pública: `GET /unidades?edicion=&faccion=&q=` y `GET /unidades/facciones?edicion=`.

### 2. Listas de ejército (army builder)
- Tablas `tk3tm_listas` (dueño, nombre, facción, edición, límite de puntos) y `tk3tm_lista_unidades` (unidad, miniaturas, cantidad).
- Los puntos y la validez se calculan al leer, nunca se guardan: puntos ≤ límite, unidades de la facción y edición de la lista, unidades existentes, tamaño de escuadra válido. Se puede guardar una lista no válida (borrador).
- API con sesión: `GET/POST /listas`, `GET/PUT/DELETE /listas/{id}` (solo el dueño).
- Frontend: página "Mis listas" y editor con selector de facción, buscador de unidades, totales y errores de validación en vivo.

### 3. Torneos de 40K e inscripción con lista
- Torneo: descripción, edición, límite de puntos, máximo de jugadores, fecha de inicio, formato (`eliminacion` ahora, `suizo` en el bloque 5) y estado `inscripcion → en_curso → finalizado`.
- Inscripción del propio jugador eligiendo una lista válida de la edición y dentro del límite; el organizador cierra inscripciones y genera la primera ronda.

### 4. Reporte y confirmación de resultados
- Combate: `pendiente → reportado → confirmado`, quién reporta, puntos de batalla (opcionales) y notas.
- Reporta un jugador del combate; confirma el rival o el organizador, que además puede corregir. El cuadro solo avanza con resultados confirmados.

### 5. Sistema suizo y clasificación
- Rondas configurables (por defecto ⌈log2 n⌉), emparejamiento por victorias sin repetir rival, bye al impar, empates permitidos.
- Clasificación: victorias, puntos de torneo, Buchholz, diferencia de puntos de batalla.

### 6. Retirar el juego de cartas Dragon Ball y adaptar la interfaz
- Borra `tk3tm_partidas`, `tk3tm_manos`, `tk3tm_cartas_partida`, `tk3tm_personajes` y el `modo_juego` (con confirmación previa), sus servicios, componentes y tests.
- Textos y estilo de la interfaz con temática 40K.

### 7. Ranking y estadísticas
- Ranking global y por edición; por jugador: partidas, V/D/E, winrate, torneos jugados y mejor posición. Solo cuentan resultados confirmados. Sustituye a la página de informes.

### 8. (Opcional) Doble eliminación
- Cuadro de ganadores y perdedores con final.
