# Mesa de Guerra — Reglas v3

> Reglamento táctico **simplificado** inspirado en Warhammer 40,000 (10ª edición). **No** es una reproducción oficial ni completa de las reglas de Games Workshop. Implementación: `backend/app/motor/` (sin dependencias de FastAPI, Angular ni la base de datos). Tests: `backend/tests/test_motor.py`.
>
> El estado lleva `version_reglas`. Las batallas nuevas usan la v3, que solo cambia la línea de visión respecto a la v2. Las empezadas con una versión anterior se siguen jugando y repitiendo con ella: la v1 (movimiento con zona de control, un único ataque por turno, sin reglas de armas, moral ni puntos de mando) y la v2 (las ruinas y las unidades no tapan) siguen en el motor.

## Tablero

- Hexágonos de 13 × 11 en coordenadas `[col, fila]` (filas impares desplazadas medio hexágono). 1 hexágono = 3″; pulgadas → hexágonos redondeando: 6″ = 2, 12″ = 4, 24″ = 8 (mínimo 1).
- Zonas de despliegue: filas 0–1 (bando 1) y 9–10 (bando 2). Las unidades se despliegan solas, primero en la fila delantera y desde el centro.
- Cinco objetivos fijos: `[6,5]`, `[2,5]`, `[10,5]`, `[6,2]`, `[6,8]`.
- Terreno generado con la semilla de la batalla, simétrico entre los dos bandos y solo en tierra de nadie:
  - **Ruinas**: cobertura contra disparos y, desde la v3, tapan la línea de visión de lo que hay detrás.
  - **Muros**: infranqueables y bloquean la línea de visión. Nunca aíslan ninguna casilla.

## Unidades

Perfil sacado del catálogo de OpenHammer:

- Movimiento, Resistencia, Salvación, Invulnerable y Heridas por miniatura.
- Número de miniaturas, Control (OC) y Liderazgo (LD).
- Palabras clave de la unidad (Infantry, Vehicle, Grenades…).
- Armas: alcance, ataques, HP/HA, Fuerza, FP, Daño y sus habilidades.

Una unidad ocupa un hexágono, sea cual sea su número de miniaturas.

- Las armas con perfiles alternativos (➤) usan solo el primero.
- Las armas sin HP (lanzallamas) impactan automáticamente.
- Una unidad sin arma cuerpo a cuerpo usa *Combate cuerpo a cuerpo*: A1, HA4+, F3, FP0, D1.
- Las habilidades de la ficha de la unidad (no las de sus armas) se muestran en el creador de ejércitos como referencia, pero el motor no las aplica.

## Turnos

5 rondas; en cada ronda juega el bando 1 y luego el bando 2. Cada turno empieza con la **fase de mando**, y después el jugador da órdenes a sus unidades en el orden que quiera. Termina el turno cuando quiera.

### Fase de mando

Se resuelve sola al empezar el turno de un bando:

1. El bando gana **1 punto de mando (PM)**. El bando 1 empieza la batalla con 1 PM.
2. Se acaban los efectos de las estratagemas que ese bando jugó en su turno anterior, y vuelven a estar disponibles.
3. **Moral**: cada unidad del bando por debajo de la mitad de sus miniaturas (o de sus heridas, si es una sola miniatura) tira 2D6. Si no iguala o supera su Liderazgo, queda **desmoralizada** hasta su próxima fase de mando: no controla objetivos y no se le pueden aplicar estratagemas.

### Órdenes de una unidad

| Orden | Cuándo | Efecto |
|---|---|---|
| **Mover** | Si no ha movido, disparado, cargado ni combatido | Hasta su Movimiento en hexágonos |
| **Avanzar** | Antes de mover, si no está trabada | 1D6: +1 hexágono con 1–3, +2 con 4–6 al Movimiento de este turno. Después solo disparan sus armas de Asalto y no puede cargar |
| **Disparar** | Una vez por turno, si no se ha retirado | Todas sus armas a distancia que lleguen al objetivo. Después ya no puede mover |
| **Cargar** | Una vez por turno, si no está trabada, no ha avanzado ni se ha retirado | Contra un enemigo a 4 hexágonos (12″) o menos |
| **Combatir** | Una vez por turno, contra un enemigo adyacente | Todas sus armas cuerpo a cuerpo. El enemigo responde |

### Movimiento

- No atraviesa muros ni unidades enemigas. Puede cruzar unidades propias, pero no acabar en su casilla.
- Un movimiento normal no puede acabar ni pasar junto a un enemigo: solo la carga lleva al combate.
- **Retirada**: una unidad trabada (adyacente a un enemigo) puede alejarse con su movimiento, pero ese turno ya no puede disparar ni cargar.

### Carga

1. Si el objetivo tiene preparado **Fuego defensivo**, dispara primero a la unidad que carga.
2. Se busca el camino más corto hasta una casilla libre junto al objetivo. Hacen falta `3 × hexágonos − 2` en 2D6 (2 para un hexágono, 4 para dos, 7 para tres, 10 para cuatro).
3. Si la tirada llega, la unidad se coloca junto al objetivo y ese turno cuenta como que *ha cargado* (para las armas de Lanza). Si no llega, se queda donde estaba.

En ambos casos la unidad ya no puede mover ese turno.

### Disparo

- Cada arma mira su propio alcance: solo disparan las que llegan al objetivo.
- Hace falta línea de visión: la recta entre los centros no puede cruzar (sin contar las casillas de los extremos):
  - un **muro**, nunca;
  - unas **ruinas** ni un **vehículo o monstruo** (v3), salvo si el tirador o el objetivo es una pieza alta (`towering`, `aircraft`, `titanic`), que ve por encima. La infantería no tapa.
- Las armas de **Fuego indirecto** disparan sin línea de visión, con −1 para impactar y el objetivo en cobertura.
- `acciones_disponibles` devuelve `sin_disparo`: para cada enemigo al que no puede disparar, el motivo (fuera de alcance, sin línea de visión y qué la tapa, trabada, ha avanzado…). El tablero lo muestra sobre el enemigo.
- Una unidad trabada solo dispara a la unidad adyacente, y solo con sus **Pistolas**. Los vehículos y monstruos disparan todas sus armas, con −1 para impactar.
- Objetivo en ruinas: +1 a la salvación de armadura, salvo una salvación de 3+ o mejor contra FP 0.

### Combate cuerpo a cuerpo

La unidad ataca a un enemigo adyacente con todas sus armas cuerpo a cuerpo. Si el defensor sobrevive, **responde** en el acto con las suyas, una vez por turno del rival.

### Resolución de un arma

1. **Ataques** = ataques del arma por cada miniatura viva. Los valores con dados, como D6, se tiran por miniatura.
2. **Impactar**: D6 + modificador ≥ HP/HA. Los modificadores suman como mucho ±1. Un 6 sin modificar es un **impacto crítico**.
3. **Herir**: F ≥ 2×R → 2+; F > R → 3+; F = R → 4+; 2×F ≤ R → 6+; en otro caso, 5+. Un 6 sin modificar (o menos con Anti-X) es una **herida crítica**.
4. **Salvar**: D6 ≥ Salvación + FP (con la cobertura), o la invulnerable si es mejor. La invulnerable no se modifica. Si hace falta más de 6, no hay salvación.
5. **Daño**: se aplica a la miniatura en curso y el daño que sobra al matarla se pierde. Las **heridas mortales** se saltan la salvación y sí pasan de miniatura en miniatura.

Un 1 falla siempre y un 6 acierta siempre al impactar y al herir, salvo si no hay salvación posible.

Cada evento de ataque guarda todos los dados de cada paso (`dados.impactar`, `dados.herir`, `dados.salvar`, con sus umbrales) y los `efectos` de las reglas de arma. Con ellos la mesa muestra la bandeja de dados.

### Habilidades de arma

Salen del texto *Keywords* de la ficha. El resto (Precision, One Shot…) se muestra en la ficha pero no se aplica.

| Habilidad | Efecto |
|---|---|
| Assault (Asalto) | Puede disparar después de avanzar |
| Heavy (Pesada) | +1 para impactar si la unidad no ha movido |
| Pistol (Pistola) | Dispara estando trabada, a la unidad adyacente |
| Torrent (Torrente) | Impacta automáticamente |
| Blast (Área) | +1 ataque por cada 5 miniaturas del objetivo |
| Rapid Fire X (Fuego rápido) | +X ataques por miniatura a media distancia o menos |
| Sustained Hits X (Impactos sostenidos) | Cada impacto crítico suma X impactos |
| Lethal Hits (Impactos letales) | Un impacto crítico hiere automáticamente |
| Devastating Wounds (Heridas devastadoras) | Una herida crítica causa su daño como heridas mortales |
| Anti-X Y+ | Contra unidades con la palabra clave X, un Y+ para herir es crítico |
| Twin-linked (Acoplada) | Repite las tiradas para herir fallidas |
| Melta X (Fusión) | +X de daño a media distancia o menos |
| Lance (Lanza) | +1 para herir si la unidad ha cargado este turno |
| Ignores Cover (Ignora cobertura) | El objetivo no gana cobertura |
| Indirect Fire (Fuego indirecto) | Dispara sin línea de visión, con −1 para impactar y el objetivo en cobertura |
| Hazardous (Peligrosa) | Tras usarla tira 1D6: con un 1 la unidad sufre 3 heridas mortales |

## Puntos de mando y estratagemas

Cada estratagema cuesta 1 PM y cada bando la puede usar una vez por turno.

| Estratagema | Quién | Efecto |
|---|---|---|
| **Granadas** | Unidad con la palabra clave *Grenades* que no esté trabada ni haya disparado | 6D6 contra un enemigo a 3 hexágonos (8″) o menos y a la vista; cada 4+ es una herida mortal. Cuenta como su disparo |
| **Fuego defensivo** | Unidad no trabada con armas a distancia | Hasta tu próxima fase de mando, dispara a la primera unidad que la cargue, impactando solo con 6 |
| **Cuerpo a tierra** | Unidad de Infantería | Hasta tu próxima fase de mando, está en cobertura y tiene salvación invulnerable de 6+ |
| **Repetición de mando** | Cualquier unidad | Al avanzar con un 1–3 o al fallar una carga, se repite la tirada (el jugador lo marca al dar la orden) |

## Objetivos y puntos

- Un bando controla un objetivo si la suma de Control × miniaturas vivas de sus unidades no desmoralizadas a 1 hexágono o menos supera la del rival (si empatan, no lo controla nadie).
- Al terminar su turno, desde la ronda 2, el bando gana 5 PV por objetivo controlado, con un máximo de 15 PV por turno (máximo 60 por partida, dentro de los 0–100 de los puntos de batalla del torneo).

## Final

| Motivo | Cuándo | Ganador |
|---|---|---|
| `rondas` | El bando 2 termina la ronda 5 | Más PV; con los mismos PV, empate |
| `aniquilacion` | Un bando se queda sin unidades (también las del bando activo, por una respuesta o un arma peligrosa) | El otro |
| `abandono` | Un jugador se rinde (en cualquier momento) | El rival |
| `desconexion` | El servidor da por perdido a un jugador tras el tiempo de espera (bloque J5) | El rival |

En un torneo KO hace falta un ganador. Si la batalla acaba en empate, se desempata en este orden:

1. Gana el bando que conserva mayor proporción de las heridas de su ejército.
2. Si siguen iguales, gana el que controla más objetivos al final.
3. Si aún empatan, se decide con un sorteo reproducible a partir de la semilla de la batalla.

## IA de entrenamiento

`backend/app/motor/ia.py` juega un turno completo con acciones legales. Para cada unidad:

1. Si está trabada, combate con la unidad enemiga más débil.
2. Si no, reclama el objetivo libre más cercano (o, si no quedan, va a por el enemigo más cercano) y prefiere acabar en ruinas.
3. Dispara (o lanza granadas) a la unidad enemiga con menos heridas restantes.
4. Carga, usando la repetición de mando, si sus armas cuerpo a cuerpo pegan más que las de disparo, y combate si llega.

Al final del turno, si le quedan 2 PM o más, prepara Fuego defensivo y Cuerpo a tierra en las unidades más cercanas al enemigo. Siempre guarda 1 PM para repetir.

Es determinista y sirve para entrenar y para probar el motor, no como rival exigente.

## Autoridad y reproducibilidad

- El cliente solo envía acciones:
  - `mover {unidad, destino}`;
  - `avanzar {unidad, repetir?}`;
  - `disparar | combatir | granada {unidad, objetivo, lanzamiento?}`;
  - `cargar {unidad, objetivo, repetir?, lanzamiento?}`;
  - `estratagema {unidad, nombre}`;
  - `terminar_turno`;
  - `rendirse`.
- El servidor valida cada acción (`AccionInvalida` con un mensaje para el jugador), tira los dados y devuelve el nuevo estado y los eventos.
- Las tiradas de cada acción salen de `Random("<semilla>:<secuencia>:<lanzamiento>")`: con la misma semilla y las mismas acciones, el resultado es idéntico (repeticiones y tests).
- **El lanzamiento del jugador**: el jugador tira los dados en un cubilete 3D arrastrando y soltando. El gesto (recorrido y tiempos) y azar del navegador forman `lanzamiento` (hasta 64 caracteres alfanuméricos), que el servidor mezcla con la semilla. La semilla no sale del servidor mientras la batalla está en juego, así que el resultado depende del lanzamiento, pero nadie puede calcularlo de antemano. Los dados del cubilete caen en las caras que ha sacado el servidor. Cada evento guarda su `lanzamiento` y la repetición lo reutiliza.
- Una acción puede producir varios eventos: fuego defensivo y carga, ataque y respuesta, o fin de turno y fase de mando. La repetición vuelve a aplicar la acción que hay detrás del primero y se salta los demás por su secuencia.
- El estado es un objeto JSON. Cada evento lleva una `secuencia` creciente, que es la que se guarda en `tk3tm_batalla_eventos`.
