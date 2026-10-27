# Propuesta de juego: «Mesa de Guerra»

Un juego táctico por turnos, original y jugable en la web, para disputar los combates de los torneos de TK3 Cruzada. No usa cartas, y su objetivo es llamar la atención desde el primer segundo.

## 1. La idea

Los generales no mueven miniaturas: dirigen la batalla desde una **mesa de guerra gótica**. Es un altar de hierro y latón con un **holograma táctico** proyectado encima: un campo de batalla en 3D, ámbar y verde fósforo, que flota sobre la mesa entre velas, pergaminos y cráneos con cables.

Esta idea tiene tres ventajas:

- **Espectacular:** hologramas con brillo, partículas, barridos de escáner, explosiones de luz y cámara cinematográfica.
- **Original:** no recrea el juego de mesa. Es una forma propia de jugar, con reglas propias.
- **Realista de construir:** las unidades se muestran como **figuras holográficas estilizadas**, siluetas de luz formadas por geometría low‑poly según su tipo (infantería, vehículo, monstruo, personaje). Así no hacen falta modelos 3D detallados ni recursos con derechos de autor.

## 2. Primeros 10 segundos (lo que se verá en el vídeo)

1. Pantalla negra. Se oye un zumbido eléctrico y se encienden las velas una a una.
2. La cámara baja sobre la mesa de guerra mientras un **barrido de escáner** dibuja el terreno línea a línea, de abajo arriba.
3. Las unidades de cada ejército **se materializan** con un parpadeo de interferencia, en el color de su bando.
4. Aparece en letra gótica el título de la batalla: «Ronda 1 · Fuerza de choque · zzGeneral1 contra zzGeneral4».
5. Suena una campana grave y empieza el primer turno.

## 3. Reglas (originales y simplificadas)

### Partida

- **Tablero:** rejilla hexagonal de 13×9 casillas con terreno generado a partir de una semilla: ruinas (dan cobertura), cráteres (frenan el avance) y tres **objetivos**.
- **Ejército:** cada jugador lleva **hasta 6 unidades** de la lista con la que se inscribió en el torneo. Si la lista tiene más, el jugador elige cuáles despliega.
- **Duración:** 5 rondas. Gana quien tenga más **Gloria** al final, o quien elimine todas las unidades enemigas.

### De las estadísticas a las piezas

El catálogo importado ya trae M, T, SV, W, LD, OC y los puntos de cada unidad. Se traducen así:

| Dato | En el juego | Fórmula |
|---|---|---|
| M (movimiento) | Casillas por movimiento | `redondear(M / 3)`, mínimo 1 |
| W × miniaturas | Integridad (vida) | Suma de heridas de la escuadra, máximo 30 |
| SV (salvación) | Blindaje | Número que hay que sacar en el dado para anular un impacto |
| T (resistencia) | Dureza | Resta 1 al daño recibido si es 8 o más |
| LD (liderazgo) | Temple | Tirada al quedar por debajo de la mitad de integridad |
| OC (control) | Peso en objetivos | Suma para ver quién controla un objetivo |
| Puntos | Potencia de fuego | `3 + puntos / 50` dados de ataque, máximo 10 |

La tabla es nuestra: los números del catálogo son solo materia prima, y la forma de jugar es distinta a la del juego de mesa.

### Turnos: activación alterna

Cada ronda, los jugadores **se turnan activando una unidad cada vez**. Esto mantiene a los dos atentos y crea tensión en cada decisión. Cada unidad activada tiene **2 acciones**, que pueden repetirse:

- **Avanzar:** moverse hasta su número de casillas.
- **Disparar:** atacar a una unidad visible a 5 casillas o menos.
- **Asaltar:** cargar contra una unidad adyacente o a una casilla. Tira el doble de dados, pero el defensor puede responder.
- **Fortificar:** gana +1 al blindaje hasta su siguiente activación.

### Combate

1. El atacante lanza tantos dados como su **potencia de fuego**. Cada 4+ es un impacto. La cobertura sube el número necesario a 5+.
2. El defensor tira un dado por impacto, y cada resultado igual o mayor que su **blindaje** lo anula.
3. Los impactos no anulados restan integridad. Si la unidad queda por debajo de la mitad, tira **Temple**: si falla, queda **quebrantada** y en su siguiente activación solo tendrá una acción.

Los dados se lanzan **en 3D sobre la mesa de guerra**, con su sonido y su rebote, y los resultados se iluminan antes de aplicarse.

### Gloria (puntuación)

- **+3** por objetivo controlado al final de cada ronda (gana quien tenga más OC en él).
- **+2** por unidad enemiga destruida.
- **+5** al final de la partida si controlas el objetivo central.

### Mecánicas que lucen

- **Fervor:** cada bando llena una barra al perder unidades y al destruir enemigas. Cuando se llena, puede hacer una **Acción heroica**: una activación con 3 acciones. La cámara se acerca a cámara lenta y el holograma se vuelve dorado.
- **Bombardeo orbital:** una vez por partida, cada general marca un área de 3 casillas. En la ronda siguiente cae una columna de luz desde el cielo, con temblor de cámara y onda expansiva. El rival lo ve venir y puede apartarse.
- **Tormenta de disformidad:** al empezar las rondas 3 y 4 ocurre un evento que afecta a todo el tablero: niebla que limita la visión a 3 casillas, un objetivo que se desplaza o terreno que se derrumba. El holograma se distorsiona mientras se anuncia.

## 4. Dirección visual

| Elemento | Tratamiento |
|---|---|
| Paleta | La de la web (hierro `#1c1d22`, oro `#b8913a`, lacre `#8f1d1d`) más **ámbar holográfico** `#ffb347` y **verde fósforo** `#7dffb0` para el holograma |
| Holograma | Shader con barridos horizontales, parpadeo leve, borde iluminado (fresnel) y brillo (bloom) |
| Bandos | Ámbar para el jugador 1 y verde para el jugador 2; el color se elige por facción cuando hay contraste |
| Tipografía | Grenze Gotisch para los anuncios y Alegreya Sans para la interfaz, como el resto de la web |
| Interfaz de partida | Placas de hierro con remaches en los bordes de la pantalla; en el centro, solo la batalla |
| Animaciones | Materialización con interferencia, trazas de disparo, chispas al anular impactos, unidades que se desintegran en partículas al ser destruidas |
| Sonido | Efectos sintetizados con Web Audio (sin archivos con derechos), con botón para silenciar |
| Accesibilidad | Respeta «reducir movimiento» (sin temblores ni cámara lenta), tiene modo de alto contraste y se juega entero con teclado |

## 5. Modos de juego

1. **Combate de torneo:** los dos jugadores del combate juegan en línea y el resultado se registra solo. El cuadro avanza sin reporte manual.
2. **Contra la IA:** para practicar, y para enseñar el juego sin necesitar un rival. La IA es sencilla: prioriza objetivos, dispara a la unidad con menos blindaje y se retira si queda quebrantada.
3. **Repetición:** cada partida guarda sus acciones y puede reproducirse entera con la cámara cinematográfica. Es ideal para el vídeo de entrega.

## 6. Arquitectura

- **Motor de reglas en el servidor** (Python, `app/juego/`). Es puro y determinista: recibe un estado, una acción y una semilla, y devuelve el nuevo estado y los eventos. El servidor valida cada acción, así que nadie puede hacer trampas desde el navegador.
- **Las tiradas las hace el servidor** con una semilla por partida. El cliente solo anima el resultado, de modo que la repetición sale idéntica.
- **Tiempo real con WebSocket** (FastAPI ya lo soporta) para que el rival vea cada acción al instante. Si la conexión falla, se recupera con una consulta periódica al servidor.
- **Render con Three.js** dentro de un componente Angular (`app-mesa-guerra`). Se usa con postprocesado (bloom) y geometría procedural; no hay modelos externos.
- **Tablas nuevas** en la base de datos compartida, con prefijo `tk3tm_`:
  - `tk3tm_batallas`: combate, semilla, estado, turno y Gloria.
  - `tk3tm_batalla_unidades`: estado de cada unidad.
  - `tk3tm_batalla_eventos`: registro de acciones, para la repetición.

  Las tablas del juego de cartas (`tk3tm_partidas`, `tk3tm_manos`, `tk3tm_cartas_partida`, `tk3tm_personajes`) se borran, previa confirmación.
- **Tests:** el motor de reglas tiene tests unitarios (movimiento, línea de visión, combate, Gloria, fin de partida) y se prueba una partida completa contra la IA de principio a fin.

## 7. Plan por bloques

Sustituye al bloque 6 del plan actual y va antes de los bloques de sistema suizo y ranking.

| Bloque | Contenido | Resultado visible |
|---|---|---|
| J1 | Retirar el juego de cartas del backend y crear las tablas nuevas | Base de datos limpia |
| J2 | Motor de reglas y tests | Partida completa simulada en los tests |
| J3 | Mesa de guerra en 3D: tablero, holograma, unidades, cámara | Se ve y se puede mover la cámara |
| J4 | Jugar contra la IA: acciones, dados 3D, efectos | Primera partida jugable |
| J5 | Partida en línea entre dos jugadores, integrada con el torneo | Los combates del torneo se juegan en la web |
| J6 | Fervor, bombardeo orbital, tormentas, sonido, introducción cinematográfica y repetición | El «efecto vídeo» |

Los bloques se harán de dos en dos, como el resto del proyecto. J1–J4 dejan algo jugable cuanto antes, y J6 se puede recortar si falta tiempo.

## 8. Riesgos

| Riesgo | Cómo se controla |
|---|---|
| Rendimiento en móviles | Calidad automática: sin bloom y con menos partículas en equipos lentos |
| Fecha de entrega (vídeo el 2026-12-02) | El juego contra la IA (J4) ya sirve para el vídeo; el modo en línea y los extras van después |
| Equilibrio entre unidades | Las fórmulas viven en una sola tabla de constantes y se ajustan jugando partidas contra la IA |
| Base de datos compartida y lenta | El estado de la partida va en memoria durante el turno y se guarda en la base de datos al final de cada acción |
| Marcas de Games Workshop | Las reglas, el arte y el sonido son originales; los nombres de facciones y unidades se usan solo como datos, igual que en el resto de la app |

## 9. Decisiones pendientes del usuario

1. Aprobar el concepto «Mesa de Guerra» (holograma táctico sobre una mesa gótica).
2. Confirmar que se pueden borrar las tablas del juego de cartas.
3. Elegir orden: el juego antes del sistema suizo y el ranking (recomendado, porque es lo que más luce en el vídeo) o después.
