import copy
import random
from typing import Any, List, Tuple

from model.foundation import Subject, ProblemContext

# Move types
SWAP = 0
SHIFT = 1
REVERSE = 2


def clone_individual(ind: List[List[Subject | None]]) -> List[List[Subject | None]]:
    """Deep-copy an individual (list of lists)."""
    return [row[:] for row in ind]


def _resync_shared(individual: List[List[Subject | None]], context: ProblemContext):
    """Re-align shared subjects after any move that could break sync."""
    cmap = context.class_id_map
    seen = set()
    shared = []
    for row in individual:
        for subj in row:
            if subj is not None and len(subj.classes) > 1 and id(subj) not in seen:
                seen.add(id(subj))
                shared.append(subj)

    for subj in shared:
        rows = [cmap[c] for c in subj.classes if c in cmap]
        if len(rows) < 2:
            continue
        ref_row = rows[0]
        ref_slots = [i for i, s in enumerate(individual[ref_row]) if s is subj]
        for other_row in rows[1:]:
            other_slots = [i for i, s in enumerate(individual[other_row]) if s is subj]
            for rs, os in zip(ref_slots, other_slots):
                if rs != os:
                    individual[other_row][os], individual[other_row][rs] = (
                        individual[other_row][rs],
                        individual[other_row][os],
                    )


def apply_move(
    individual: List[List[Subject | None]],
    move: Tuple[int, int, int, int],
    context: ProblemContext,
):
    """Applies a move (type, row_idx, a, b) to the individual."""
    move_type, row_idx, a, b = move

    row = individual[row_idx]
    if move_type == SWAP:
        row[a], row[b] = row[b], row[a]
    elif move_type == SHIFT:
        item = row.pop(a)
        row.insert(b, item)
    elif move_type == REVERSE:
        lo, hi = min(a, b), max(a, b)
        row[lo : hi + 1] = row[lo : hi + 1][::-1]
    _resync_shared(individual, context)


def reverse_move(move: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    """Return the move that undoes a given move."""
    move_type, row_idx, a, b = move
    if move_type == SWAP:
        return (SWAP, row_idx, a, b)
    elif move_type == SHIFT:
        return (SHIFT, row_idx, b, a)
    elif move_type == REVERSE:
        return (REVERSE, row_idx, a, b)
    raise ValueError(f"Unknown move type: {move_type}")


def create_individual(context: ProblemContext) -> List[List[Subject | None]]:
    """
    Permutation-based random construction respecting shared-subject sync.
    """
    individual_dict = {c: [None] * context.slots for c in context.class_list}
    processed = set()
    shared_subjects = []
    single_subjects = []

    for c in context.class_list:
        for sub in context.curriculum[c]:
            if sub in processed:
                continue
            processed.add(sub)
            (shared_subjects if len(sub.classes) > 1 else single_subjects).append(sub)

    # Anchor shared subjects first
    for sub in shared_subjects:
        assigned = 0
        while assigned < sub.periods_per_week:
            slot = random.randint(0, context.slots - 1)
            if all(individual_dict[c][slot] is None for c in sub.classes):
                for c in sub.classes:
                    individual_dict[c][slot] = sub
                assigned += 1

    # Fill single subjects
    for c in context.class_list:
        singles = [s for s in context.curriculum[c] if len(s.classes) == 1]
        empties = [i for i, x in enumerate(individual_dict[c]) if x is None]
        random.shuffle(singles)
        for i, sub in enumerate(singles):
            if i < len(empties):
                individual_dict[c][empties[i]] = sub

    return [individual_dict[c] for c in context.class_list]


def hybrid_repair(individual: List[List[Subject | None]], context: ProblemContext):
    """
    Greedy clash-removal: finds teacher/room clashes and swaps the offending
    subject to a random slot. Shared subjects are moved together.
    """
    cmap = context.class_id_map
    made_change = True
    passes = 0
    max_passes = context.slots * 2

    while made_change and passes < max_passes:
        made_change = False
        passes += 1

        for t in range(context.slots):
            occupied_teachers = {}
            occupied_rooms = {}

            for c_idx, cname in enumerate(context.class_list):
                subject = individual[c_idx][t]
                if not subject:
                    continue

                clash_found = False

                for teacher in subject.teachers:
                    if teacher in occupied_teachers and occupied_teachers[
                        teacher
                    ] != id(subject):
                        clash_found = True
                        break
                    occupied_teachers[teacher] = id(subject)

                if not clash_found:
                    room = subject.room_id
                    if room in occupied_rooms and occupied_rooms[room] != id(subject):
                        clash_found = True
                    else:
                        occupied_rooms[room] = id(subject)

                if clash_found:
                    rows_to_swap = [cmap[c] for c in subject.classes if c in cmap]
                    swap_target = random.randint(0, context.slots - 1)
                    for row in rows_to_swap:
                        individual[row][t], individual[row][swap_target] = (
                            individual[row][swap_target],
                            individual[row][t],
                        )
                    made_change = True
                    break
