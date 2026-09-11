import random
from typing import List, Tuple

from model.foundation import Subject, ProblemContext, Individual
from engine.operators import REVERSE, SHIFT, SWAP, apply_move, clone_individual


def generate_neighbours(
    individual: Individual,
    context: ProblemContext,
    n_candidates: int = 40,
) -> List[Tuple[Tuple[int, int, int, int], List[List[Subject | None]]]]:
    """
    Randomly sample n_candidates (move, neighbour) pairs.
    """
    neighbours = []
    n_rows = len(individual.timetable)

    for _ in range(n_candidates):
        r = random.random()

        mtype = SWAP

        # if r < 0.40:
        #     mtype = SWAP
        # elif r < 0.80:
        #     mtype = SHIFT
        # else:
        #     mtype = REVERSE

        row_idx = random.randrange(n_rows)
        a, b = random.sample(range(context.slots), 2)

        move = (mtype, row_idx, a, b)
        neighbour = clone_individual(individual)
        apply_move(neighbour, move, context)
        neighbours.append((move, neighbour))

    return neighbours
