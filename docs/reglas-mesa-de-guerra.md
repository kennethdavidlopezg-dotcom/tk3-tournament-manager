# Mesa de Guerra — Reglas v1

> Reglamento táctico **simplificado** inspirado en Warhammer 40,000 (10ª edición). **No** es una reproducción oficial ni completa de las reglas de Games Workshop. Implementación: `backend/app/motor/` (sin dependencias de FastAPI, Angular ni la base de datos). Tests: `backend/tests/test_motor.py`.

## Tablero

- Hexágonos de 13 × 11 en coordenadas `[col, fila]` (filas impares desplazadas medio hexágono). 1 hexágono = 3″; pulgadas → hexágonos redondeando: 6″ = 2, 12″ = 4, 24″ = 8 (mínimo 1).
- Zonas de despliegue: filas 0–1 (bando 1) y 9–10 (bando 2). Las unidades se despliegan solas, primero en la fila delantera y desde el centro.
- Cinco objetivos fijos: `[6,5]`, `[2,5]`, `[10,5]`, `[6,2]`, `[6,8]`.
- Terreno generado con la semilla de la batalla, simétrico entre los dos bandos y solo en tierra de nadie:
  - **Ruinas**: cobertura contra disparos.
  - **Muros**: infranqueables y bloquean la línea de visión. Nunca aíslan ninguna casilla.

## Unidades

Perfil sacado del catálogo de OpenHammer: Movimiento, Resistencia, Salvación, Invulnerable, Heridas por miniatura, nº de miniaturas, Control (OC) y armas (alcance, ataques, HP/HA, Fuerza, FP, Daño). Una unidad ocupa un hexágono, sea cual sea su número de miniaturas.

- Las armas con perfiles alternativos (➤) usan solo el primero.
- Las armas sin HP (lanzallamas) impactan automáticamente.
- Una unidad sin arma cuerpo a cuerpo usa *Combate cuerpo a cuerpo*: A1, HA4+, F3, FP0, D1.
- Se ignoran las palabras clave de armas y habilidades (Sustained Hits, Devastating Wounds, etc.).

## Turnos

5 rondas; en cada ronda juega el bando 1 y luego el bando 2. En su turno, cada unidad puede, en este orden:

1. **Mover** una vez, hasta su Movimiento en hexágonos.
2. **Atacar** una vez: disparar o combatir.

Después de atacar ya no puede moverse. El jugador termina el turno cuando quiera.

### Movimiento

- No atraviesa muros ni unidades enemigas. Puede cruzar unidades propias, pero no acabar en su casilla.
- **Zona de control**: al entrar en un hexágono adyacente a un enemigo, el movimiento se detiene (así se carga).
- **Retirada**: una unidad trabada (adyacente a un enemigo) puede alejarse, pero pierde su ataque del turno.

### Disparo

- No se puede disparar estando trabado.
- Hace falta línea de visión: la recta entre los centros no cruza ningún muro. Las unidades y las ruinas no la bloquean.
- Disparan contra el objetivo todas las armas a distancia que lleguen a él.
- Objetivo en ruinas: +1 a la salvación de armadura, salvo una salvación de 3+ o mejor contra FP 0.

### Combate cuerpo a cuerpo

Contra una unidad adyacente, con todas las armas cuerpo a cuerpo.

### Resolución de un arma

1. **Ataques** = ataques del arma por cada miniatura viva (los valores con dados, como D6, se tiran por miniatura).
2. **Impactar**: D6 ≥ HP/HA.
3. **Herir**: F ≥ 2×R → 2+; F > R → 3+; F = R → 4+; 2×F ≤ R → 6+; en otro caso, 5+.
4. **Salvar**: D6 ≥ Salvación + FP (con la cobertura), o la invulnerable si es mejor. La invulnerable no se modifica. Si hace falta más de 6, no hay salvación.
5. **Daño**: se aplica a la miniatura en curso. El daño que sobra al matarla se pierde.

En cualquier tirada un 1 falla siempre y un 6 acierta siempre, salvo si no hay salvación posible.

## Objetivos y puntos

- Un bando controla un objetivo si la suma de Control × miniaturas vivas de sus unidades a 1 hexágono o menos supera la del rival (si empatan, no lo controla nadie).
- Al terminar su turno, desde la ronda 2, el bando gana 5 PV por objetivo controlado, con un máximo de 15 PV por turno (máximo 60 por partida, dentro de los 0–100 de los puntos de batalla del torneo).

## Final

| Motivo | Cuándo | Ganador |
|---|---|---|
| `rondas` | El bando 2 termina la ronda 5 | Más PV; con los mismos PV, empate |
| `aniquilacion` | Un bando se queda sin unidades | El otro |
| `abandono` | Un jugador se rinde (en cualquier momento) | El rival |
| `desconexion` | El servidor da por perdido a un jugador tras el tiempo de espera (bloque J5) | El rival |

En un torneo KO hace falta un ganador. Si la batalla acaba en empate, se desempata en este orden: gana el bando que conserva mayor proporción de las heridas de su ejército; si siguen iguales, el que controla más objetivos al final; y si aún empatan, un sorteo reproducible a partir de la semilla de la batalla.

## IA de entrenamiento

`backend/app/motor/ia.py` juega un turno completo con acciones legales: cada unidad reclama el objetivo libre más cercano (o, si no quedan, va a por el enemigo más cercano), prefiere acabar en ruinas, no se mueve si está trabada y ataca a la unidad enemiga con menos heridas restantes, primero cuerpo a cuerpo y si no, disparando. Es determinista y sirve para entrenar y para probar el motor, no como rival exigente.

## Autoridad y reproducibilidad

- El cliente solo envía acciones: `mover {unidad, destino}`, `disparar|combatir {unidad, objetivo}`, `terminar_turno` y `rendirse`. El servidor las valida (`AccionInvalida` con un mensaje para el jugador), tira los dados y devuelve el nuevo estado y los eventos.
- Las tiradas de cada acción salen de `Random("<semilla>:<secuencia>")`: con la misma semilla y las mismas acciones, el resultado es idéntico (repeticiones y tests).
- El estado es un objeto JSON. Cada evento lleva una `secuencia` creciente, que es la que se guarda en `tk3tm_batalla_eventos`.
