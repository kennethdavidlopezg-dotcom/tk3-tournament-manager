"""KO bracket generation.

Rules:
- The bracket size is the smallest power of 2 >= number of participants.
- Missing slots are BYEs: byes = size - participants. Since participants > size / 2,
  there are never more BYEs than first-round fights, so a fight is never BYE vs BYE.
- BYE fights are spread evenly across the first round (not stacked at the top),
  so both halves of the bracket get a similar number of free passes.
- Fight `k` of round `r + 1` is played by the winners of fights `2k - 1` and `2k`
  of round `r`, which keeps the bracket order from round to round.
"""
import math
import random

Emparejamiento = tuple[int, int | None]


def tamano_cuadro(num_participantes: int) -> int:
    tamano = 1
    while tamano < num_participantes:
        tamano *= 2
    return tamano


def total_rondas(num_participantes: int) -> int:
    return int(math.log2(tamano_cuadro(num_participantes)))


def posiciones_bye(num_combates: int, byes: int) -> set[int]:
    """0-based first-round fight indexes that get a BYE, evenly spaced."""
    return {(i * num_combates) // byes for i in range(byes)}


def generar_primera_ronda(participante_ids: list[int], rng: random.Random | None = None) -> list[Emparejamiento]:
    """Random first round. Each item is (participante1, participante2); participante2 is None for a BYE."""
    if len(participante_ids) < 2:
        raise ValueError("Se necesitan al menos 2 participantes")

    ids = list(participante_ids)
    (rng or random).shuffle(ids)

    num_combates = tamano_cuadro(len(ids)) // 2
    con_bye = posiciones_bye(num_combates, num_combates * 2 - len(ids))

    restantes = iter(ids)
    return [
        (next(restantes), None if i in con_bye else next(restantes))
        for i in range(num_combates)
    ]


def siguiente_ronda(ganadores: list[int]) -> list[Emparejamiento]:
    """Pairs winners in bracket order: (1st, 2nd), (3rd, 4th)..."""
    return [(ganadores[i], ganadores[i + 1]) for i in range(0, len(ganadores), 2)]
