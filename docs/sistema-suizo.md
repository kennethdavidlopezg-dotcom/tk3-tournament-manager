# Sistema suizo

Formato de torneo alternativo a la eliminación directa: todos juegan todas las rondas y gana quien más puntos suma. Código: `backend/app/services/suizo.py` (funciones puras) y `torneo_service.py` (rondas).

## Rondas

- El organizador elige el número de rondas al convocar o lo deja en automático: `ceil(log2(inscritos))` (2 → 1, 4 → 2, 8 → 3, 9 → 4).
- Nunca más rondas que las posibles sin repetir rival: `n − 1` con inscritos pares, `n` con impares. Se fija al cerrar la inscripción.
- La primera ronda se sortea. Cada ronda siguiente se empareja cuando todos los combates de la anterior están confirmados; tras la última, el torneo se cierra y el primero de la clasificación es el campeón.

## Puntos

| Resultado | Puntos de torneo |
|-----------|------------------|
| Victoria  | 3 |
| Empate    | 1 |
| Derrota   | 0 |
| Descanso (BYE) | 3 |

- Con inscritos impares descansa cada ronda el peor clasificado que aún no haya descansado. El descanso no suma Buchholz ni puntos de batalla.
- En suizo un combate puede acabar en empate (ganador nulo), tanto al registrar el resultado a mano como al terminar empatada una batalla de la Mesa de Guerra. En eliminación directa el empate sigue necesitando ganador (desempate de la batalla).

## Clasificación

Solo cuentan los combates confirmados. Orden:

1. Puntos de torneo.
2. Buchholz: suma de los puntos de torneo de los rivales a los que se ha enfrentado.
3. Diferencia de puntos de batalla (a favor menos en contra; sin puntos anotados cuenta 0).
4. Nick (orden alfabético), para que el orden sea estable.

## Emparejamiento

En orden de clasificación, cada jugador se enfrenta al mejor clasificado con quien no haya jugado (búsqueda con vuelta atrás). Si no existe un emparejamiento completo sin repetir, se permiten revanchas antes que dejar a alguien sin jugar; con el número de rondas por defecto no ocurre (probado de 2 a 32 jugadores).
