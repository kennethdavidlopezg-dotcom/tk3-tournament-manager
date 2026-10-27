# TK3 Cruzada — Plan de juego online

> **Estado:** propuesta de implementación  
> **Objetivo:** jugar los combates de torneos de Warhammer 40,000 desde la web, con dos jugadores conectados y resultados integrados en el torneo.  
> **Dirección visual:** Imperio Gótico; interfaz sobria, legible y temática, con una mesa táctica holográfica durante las batallas.

## 1. Objetivo y alcance

TK3 Cruzada ya dispone de gestión de participantes, torneos KO, cuadros, BYEs, resultados, persistencia y una base de listas de ejército y unidades de Warhammer 40K. El juego online debe **ampliar ese proyecto**, no reemplazar las funciones existentes.

El objetivo funcional es completar este recorrido:

1. Crear y validar una lista de ejército.
2. Inscribirse en un torneo con esa lista.
3. Generar o consultar el emparejamiento.
4. Abrir el combate correspondiente y jugar online contra el rival.
5. Calcular y guardar el resultado de forma segura.
6. Actualizar el cuadro o la clasificación solo cuando el resultado cumpla las reglas de confirmación del torneo.

La primera versión debe permitir terminar una partida entre dos usuarios reales. La IA, los efectos avanzados y otros modos son secundarios.

## 2. Arquitectura vigente

- **Backend:** FastAPI, Python y capa SQL existente mediante `db.todos`, `db.uno` y `db.ejecutar`.
- **Base de datos:** MariaDB remota compartida. Solo modificar tablas con prefijo `tk3tm_`.
- **Frontend:** Angular 21, componentes standalone, signals, zoneless y Vitest.
- **Datos de unidades:** submódulo local `database/openhammer`. Importar desde el clon; no utilizar la API de OpenHammer.
- **Renderizado de batalla:** empezar con una representación 2D eficiente. Incorporar Three.js para profundidad 3D cuando las interacciones estén estables.
- **Autenticación:** mantener el sistema existente de bcrypt, JWT y refresh tokens rotados.
- **Autoridad:** el servidor valida turnos, permisos, movimiento, combate, tiradas, puntuación y resultado. El cliente representa el estado y reproduce animaciones; nunca decide el resultado.

No migrar a Supabase ni reintroducir las tablas o reglas del juego de cartas de Dragon Ball. La documentación antigua que describa Supabase o ese juego queda obsoleta para este desarrollo.

## 3. Dirección visual y UX

### Identidad Imperio Gótico

- Hierro y carbón oscuros, latón envejecido, rojo lacre y luces holográficas ámbar/verde.
- Mantener Grenze Gotisch para títulos y Alegreya Sans para textos e interfaz.
- Bordes finos, placas, sellos y ornamentación imperial moderada.
- Tomar como referencia de calidad la coherencia y personalidad visual de interfaces como Cyberpunk, sin copiar sus elementos ni convertir la web en una pantalla recargada.

### Interfaz general

- Inicio: próximos torneos, próximos combates y acciones pendientes.
- Ejércitos: listas, puntos, facción, validación y edición.
- Torneos: inscripción, participantes, cuadro, rondas y clasificación.
- Perfil/ranking: historial y estadísticas basadas en resultados confirmados.

### Interfaz de batalla

- Tablero central y amplio; panel lateral para unidad seleccionada, integridad, acciones y habilidades.
- Panel rival compacto, marcador, objetivos, turno y registro reciente de acciones.
- Mostrar únicamente acciones disponibles para la unidad y el turno actuales.
- Resaltar movimiento, alcance, línea de visión y objetivos de forma comprensible.
- Mensajes claros cuando una acción no sea válida.
- Animaciones breves y omisibles; respetar `prefers-reduced-motion`.
- Adaptar calidad gráfica y controles a pantallas y equipos menos potentes.

La estética nunca debe ocultar información ni dificultar la selección de unidades.

## 4. Plan de implementación

Los bloques son hitos funcionales, no fechas garantizadas. Ajustar las estimaciones tras revisar el repositorio y cerrar cada bloque con pruebas. Trabajar de dos bloques en dos cuando sus dependencias lo permitan.

### J1 — Retirar el juego de cartas y preparar el modelo de batalla

- Eliminar rutas, servicios, esquemas y tests exclusivos de Dragon Ball.
- Retirar la ruta `/combates/{id}/partida` y sus dependencias.
- Preparar el esquema y las migraciones para batallas, unidades desplegadas, estado de partida y eventos.
- Actualizar `database/schema.sql` y la documentación.
- Mantener intactos torneos, participantes, listas, inscripciones, cuadros y confirmación de resultados.

**Protección obligatoria de datos:** no ejecutar ningún `DROP TABLE` sobre `tk3tm_partidas`, `tk3tm_manos`, `tk3tm_cartas_partida` o `tk3tm_personajes`, ni eliminar `modo_juego`, hasta recibir autorización explícita del usuario. La base es compartida: hacer copia/inspección previa y limitar todas las operaciones a `tk3tm_*`.

**Aceptación:** backend sin rutas de cartas y migración revisada, sin cambios destructivos no autorizados.

### J2 — Motor de reglas independiente

Crear un módulo de reglas separado de FastAPI y Angular. Definir antes de implementar cada regla una especificación breve y verificable.

- Estado de batalla, bandos, unidades, terreno, objetivos, turno y puntuación.
- Movimiento, alcance, línea de visión, cobertura, ataques, daño y final de turno.
- Acciones disponibles por unidad y restricciones por turno.
- Tiradas y modificadores calculados en servidor.
- Condiciones de victoria, empate, abandono y desconexión.
- Semillas reproducibles para pruebas y registro de eventos.
- Tests unitarios de reglas, casos límite y una batalla completa simulada.

No afirmar que las reglas son una reproducción oficial completa de Warhammer 40K si se está implementando un reglamento táctico simplificado. Documentar claramente el alcance y las diferencias.

**Aceptación:** el motor resuelve una batalla completa mediante tests, sin depender del frontend.

### J3 — Tablero e interfaz jugable

- Crear un tablero hexagonal inicial con terreno y objetivos.
- Usar una generación de terreno reproducible o un mapa definido para la primera versión.
- Cargar las unidades permitidas a partir de las listas asociadas al combate.
- Seleccionar unidades, mostrar movimientos legales y enviar acciones al backend.
- Mostrar integridad, acciones restantes, turno, objetivos, puntuación y registro de eventos.
- Usar 2D/SVG/Canvas si permite iterar más rápido; no hacer depender la jugabilidad de Three.js.
- Aplicar el tema Imperio Gótico y probar la interfaz en escritorio y móvil.

**Aceptación:** un jugador puede navegar el tablero, seleccionar unidades y ejecutar acciones legales contra el motor.

### J4 — Partida completa de entrenamiento

- Conectar todos los controles de interfaz al motor real.
- Implementar una IA sencilla que priorice objetivos y ejecute acciones legales.
- Mostrar el resultado de movimiento y combate con animaciones básicas.
- Añadir una pantalla clara de victoria, derrota o empate.
- Probar partidas completas, abandono y estados terminales.

**Aceptación:** una persona puede terminar una partida desde el navegador contra la IA. La IA es una herramienta de prueba y entrenamiento; no debe retrasar el multijugador.

### J5 — Multijugador online

Prioridad funcional central.

- Conectar a los dos participantes a la misma batalla mediante WebSockets.
- Comprobar en cada acción identidad, pertenencia al combate, bando, turno y permisos.
- Sincronizar eventos y estado autoritativo entre los dos clientes.
- Recuperar el estado persistido tras recarga o reconexión.
- Evitar acciones duplicadas y resolver de forma segura mensajes repetidos o simultáneos.
- Definir qué ocurre con desconexiones, abandono y tiempo de espera sin conceder victorias incorrectas.
- Guardar eventos suficientes para reconstruir el estado y preparar futuras repeticiones.
- Probar con dos cuentas y navegadores independientes, además de desconexiones simuladas.

**Aceptación:** dos usuarios reales pueden completar una batalla sincronizada y reconectarse sin perder el estado.

### J6 — Integración con torneos

- Abrir la batalla desde el combate existente del cuadro.
- Vincular cada bando al participante y a la lista inscrita.
- Impedir cambios de lista no permitidos y controlar qué unidades pertenecen a cada jugador.
- Calcular el resultado en el servidor y vincularlo al combate del torneo.
- Respetar los estados actuales del torneo y del combate.
- Mantener la confirmación del resultado y permitir que el cuadro avance solo cuando corresponda.
- Gestionar abandonos, errores y partidas interrumpidas sin registrar resultados falsos.
- Añadir pruebas de integración desde la inscripción hasta el resultado y el avance del cuadro.

**Aceptación:** un torneo puede disputarse dentro de la web y los resultados de las batallas actualizan el torneo de forma segura.

### J7 — Sistema suizo y clasificación

- Añadir el formato suizo al modelo `Formato` y un selector mínimo en el formulario de torneo.
- Configurar el número de rondas; por defecto, `ceil(log2(n))` si se valida como decisión adecuada.
- Emparejar por resultados, evitar repetir rivales y asignar bye cuando haya un número impar.
- Definir los empates y los desempates antes de implementarlos: victorias, puntos de torneo, Buchholz y diferencia de puntos de batalla.
- Calcular clasificación por ronda y final exclusivamente con resultados confirmados.
- Probar casos pares/impares, byes, empates y rondas posteriores.

**Aceptación:** torneos suizos funcionales además del formato KO existente.

### J8 — Ranking y estadísticas

- Sustituir la página Informes por ranking global y estadísticas por jugador.
- Mostrar victorias, derrotas, empates, porcentaje de victorias, torneos disputados y mejor posición.
- Basar los cálculos exclusivamente en resultados confirmados.
- Mantener filtros útiles, estados vacíos y una presentación sencilla.

**Aceptación:** ranking y estadísticas coherentes con los datos de torneos.

### J9 — Pulido visual y extras

- Añadir progresivamente Three.js, profundidad 3D, iluminación holográfica y partículas.
- Incorporar animaciones de despliegue, disparos, impactos y victoria.
- Añadir efectos de sonido opcionales y control de volumen.
- Crear repetición de partidas a partir del historial de eventos.
- Valorar después IA avanzada, eventos especiales, reglas adicionales y doble eliminación.
- Optimizar rendimiento y accesibilidad.

**Aceptación:** acabado visual distintivo sin comprometer el rendimiento ni la legibilidad.

## 5. Orden recomendado

1. **J1 + J2:** limpieza y motor de reglas.
2. **J3 + J4:** tablero funcional y partida de entrenamiento.
3. **J5 + J6:** multijugador e integración con torneos. Si el calendario aprieta, reducir el alcance de la IA y adelantar el prototipo online tras validar el motor.
4. **J7 + J8:** sistema suizo y ranking.
5. **J9:** 3D avanzado, efectos y extras.

El hito principal no es «tener una mesa 3D»: es que dos jugadores puedan terminar una batalla online y que el resultado actualice correctamente el torneo.

## 6. Criterios técnicos y de seguridad

- El motor de reglas no depende de FastAPI, Angular ni de la base de datos.
- El servidor es la autoridad sobre el estado y las tiradas.
- No aceptar del navegador vida, puntuación, ganador o estado final como valores autoritativos.
- Validar cada acción según usuario, combate, bando, turno y reglas.
- Persistir las transiciones importantes de estado de forma consistente.
- Diseñar reconexión e idempotencia desde el multijugador inicial.
- No modificar tablas ajenas a `tk3tm_*`.
- No almacenar credenciales en el repositorio ni en el frontend.
- No cambiar el stack vigente ni migrar a Supabase.
- No usar la API de OpenHammer; trabajar con el submódulo local fijado en Git.

## 7. Cierre de cada bloque

Antes de dar un bloque por terminado:

- Ejecutar `pytest` en el backend.
- Ejecutar el build del frontend.
- Ejecutar los tests del frontend (`ng test`).
- Añadir pruebas de integración cuando cambie el flujo torneo-batalla.
- Revisar permisos, acciones inválidas y reconexión en las partes online.
- Actualizar README y `database/schema.sql` cuando corresponda.
- Usar ramas `feat/<nombre-funcional>`, commits Conventional Commits en inglés y merge `--no-ff` a `main`.
- No hacer `push` salvo petición expresa.
- No dejar scripts E2E temporales ni datos de prueba en el repositorio.

## 8. Hitos de aceptación global

- [ ] Se pueden crear y validar listas con los datos locales de OpenHammer.
- [ ] Una batalla completa pasa los tests del motor.
- [ ] Un usuario puede jugar contra la IA.
- [ ] Dos usuarios en navegadores distintos pueden jugar una batalla sincronizada.
- [ ] La batalla usa los participantes y las listas correctas del combate del torneo.
- [ ] El resultado se registra en el servidor y actualiza el torneo conforme a sus estados y confirmaciones.
- [ ] Las desconexiones y acciones duplicadas no corrompen el resultado.
- [ ] El sistema suizo y el ranking usan solo resultados confirmados.
- [ ] La interfaz mantiene el tema Imperio Gótico y sigue siendo limpia, clara y usable.
- [ ] Backend, build y tests del frontend pasan al cerrar cada bloque.

## 9. Decisiones que requieren confirmación

1. Aprobación del concepto Mesa de Guerra como juego táctico online simplificado integrado en TK3 Cruzada.
2. Autorización expresa para borrar las cuatro tablas antiguas del juego de cartas y eliminar `modo_juego`.
3. Confirmación de las reglas concretas de la primera versión antes de implementar daño, movimiento, línea de visión y victoria.
