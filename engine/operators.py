import copy
import random
from typing import Any, List, Tuple, Dict

from model.foundation import Subject, ProblemContext, Individual
from engine.evaluator import eval_timetable

# Move types
SWAP = 0
SHIFT = 1
REVERSE = 2


def clone_individual(ind: Individual) -> Individual:
    """Deep-copy an Individual."""
    return Individual(
        timetable=[row[:] for row in ind.timetable],
        locked_schedule=[row[:] for row in ind.locked_schedule],
        teacher_schedule=[[x.copy() for x in row] for row in ind.teacher_schedule],
        room_schedule=[[x.copy() for x in row] for row in ind.room_schedule],
        class_period_load={
            sub: (days[:], periods[:])
            for sub, (days, periods) in ind.class_period_load.items()
        },
        evaluation=ind.evaluation
    )


def create_individual(context: ProblemContext) -> Individual:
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

    timetable = [individual_dict[c] for c in context.class_list]
    locked_schedule = [[False] * context.slots for _ in context.class_list]

    teacher_schedule = [
        [set() for _ in range(context.slots)]
        for _ in range(context.num_teachers)
    ]
    room_schedule = [
        [set() for _ in range(context.slots)]
        for _ in range(context.num_rooms)
    ]
    class_period_load = {}

    # Build the maintained bookkeeping from the initial timetable
    for c_idx, class_schedule in enumerate(timetable):
        for slot_idx, sub in enumerate(class_schedule):
            if sub is None:
                continue

            day = slot_idx // context.periods_per_day
            period = slot_idx % context.periods_per_day

            if sub not in class_period_load:
                class_period_load[sub] = ([], [])

            class_period_load[sub][0].append(day)
            class_period_load[sub][1].append(period)

            for teacher in sub.teachers:
                ti = context.t_map[teacher]
                teacher_schedule[ti][slot_idx].add(sub)

            ri = context.r_map[sub.room_id]
            room_schedule[ri][slot_idx].add(sub)

    individual = Individual(
        timetable=timetable,
        locked_schedule=locked_schedule,
        teacher_schedule=teacher_schedule,
        room_schedule=room_schedule,
        class_period_load=class_period_load
    )

    # The initial individual is evaluated once. Subsequent evaluations
    # will generally be performed incrementally by the move operators.
    individual.evaluation = eval_timetable(individual, context)

    return individual


# Treat the operation as constraint propagation rather than actual recursion.
# Start with a pending logical movement:
#
#     X: 4 -> 2
#
# Put it in a worklist (stack/queue) and repeatedly process one displacement.
# When its destination is occupied, add the displaced Subject's movement to
# the worklist. For a shared Subject, the movement automatically applies to
# every class in subject.classes.
#
#     X: 4 -> 2
#       ├── P: 2 -> 4
#       ├── Q: 2 -> 4
#       │     └── Q's other class occurrences
#       └── R: 2 -> 4
#
# Do NOT mutate the timetable while discovering these dependencies. First
# resolve the complete displacement set, then apply it.
#
# This is better viewed as constraint propagation / worklist graph traversal
# than dynamic programming: the problem is not reusing solved subproblems,
# but repeatedly propagating consequences until the constraint closure is
# reached.
#
# Cycles are naturally possible:
#
#     A: 2 -> 4
#     B: 4 -> 7
#     C: 7 -> 2
#
# A worklist + visited/displacement tracking handles these without recursion.
#
# Suggested structure:
#
#     apply_move()
#         |
#         +--> resolve_move()          # no mutation
#         |        |
#         |        +--> complete set of displacements
#         |
#         +--> apply_resolved_moves() # mutate + update bookkeeping
#                  |
#                  +--> timetable
#                  +--> teacher_schedule
#                  +--> room_schedule
#                  +--> class_period_load
#
# This separation is particularly useful for delta evaluation: the complete
# set of affected Subject/slot pairs is known before mutation, so the same
# resolved move can be used to calculate the evaluation delta.
#
# locked_schedule adds one more rule: a locked destination cannot be displaced
# through. If resolution hits a lock, reject the entire move and leave the
# Individual unchanged. Thus move resolution is effectively transactional:
# either the complete displacement can be resolved, or nothing is modified.


def resolve_move(
    individual: Individual,
    move: Tuple[int, int, int, int],
    context: ProblemContext,
):
    move_type, row_idx, a, b = move

    if move_type != SWAP:
        raise NotImplementedError("Only SWAP is implemented")

    timetable = individual.timetable
    class_id_map = context.class_id_map

    subject = timetable[row_idx][a]
    if subject is None:
        return None

    pending = [(subject, a, b)]
    resolved = {}
    occupied_destinations = {}

    while pending:
        subject, source, destination = pending.pop()

        if subject in resolved:
            if resolved[subject] != (source, destination):
                return None
            continue

        resolved[subject] = (source, destination)

        for class_id in subject.classes:
            class_idx = class_id_map[class_id]

            if individual.locked_schedule[class_idx][source]:
                return None
            if individual.locked_schedule[class_idx][destination]:
                return None

            if timetable[class_idx][source] is not subject:
                return None

            destination_subject = timetable[class_idx][destination]

            if destination_subject is None or destination_subject is subject:
                continue

            destination_key = (class_idx, destination)
            if destination_key in occupied_destinations:
                if occupied_destinations[destination_key] is not destination_subject:
                    return None
            else:
                occupied_destinations[destination_key] = destination_subject
                pending.append((destination_subject, destination, source))

    return resolved

def apply_resolved_moves(
    individual: Individual,
    resolved: Dict[Subject, Tuple[int, int]],
    context: ProblemContext,
) -> bool:
    timetable = individual.timetable
    locked_schedule = individual.locked_schedule
    class_id_map = context.class_id_map
    teacher_schedule = individual.teacher_schedule
    room_schedule = individual.room_schedule
    class_period_load = individual.class_period_load

    changes = {}

    # Resolve all affected cells before modifying anything.
    for subject, (source, destination) in resolved.items():
        if source == destination:
            continue

        for class_id in subject.classes:
            class_idx = class_id_map[class_id]

            if locked_schedule[class_idx][source]:
                return False
            if locked_schedule[class_idx][destination]:
                return False

            if timetable[class_idx][source] is not subject:
                return False

            destination_subject = timetable[class_idx][destination]
            destination_key = (class_idx, destination)

            if destination_key in changes and changes[destination_key] is not subject:
                return False

            changes[(class_idx, source)] = None
            changes[destination_key] = subject

            if destination_subject is not None and destination_subject is not subject:
                if destination_subject not in resolved:
                    return False

    # Update teacher and room bookkeeping once per logical Subject movement.
    for subject, (source, destination) in resolved.items():
        if source == destination:
            continue

        source_day, source_period = divmod(source, context.periods_per_day)
        destination_day, destination_period = divmod(destination, context.periods_per_day)

        for teacher in subject.teachers:
            teacher_idx = context.t_map[teacher]
            teacher_schedule[teacher_idx][source].remove(subject)
            teacher_schedule[teacher_idx][destination].add(subject)

        room_idx = context.r_map[subject.room_id]
        room_schedule[room_idx][source].remove(subject)
        room_schedule[room_idx][destination].add(subject)

        # class_period_load stores an occurrence for each class, so this
        # bookkeeping update happens once per class.
        days, periods = class_period_load[subject]

        for _ in subject.classes:
            days.remove(source_day)
            periods.remove(source_period)
            days.append(destination_day)
            periods.append(destination_period)

    # Apply all timetable changes only after validation and bookkeeping updates.
    for (class_idx, slot), subject in changes.items():
        timetable[class_idx][slot] = subject

    individual.evaluation = None
    return True

def apply_move(
    individual: Individual,
    move: Tuple[int, int, int, int],
    context: ProblemContext,
):
    """Applies a move to an Individual."""

    resolved = resolve_move(individual, move, context)

    if resolved is None:
        return False

    return apply_resolved_moves(individual, resolved, context)

# DEPRECATED. IN OUR CURRENT ARCHITECTURE THERE IS NO RESYNC of SHARED SUBJECTS AS WE ARE DEALING WITH SHARED SUBJECTS IN THE SWAP ITSELF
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


# DEPRECATED. IN OUR CURRENT ARCHITECTURE THERE IS NO REVERSE MOVE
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

# DEPRECATED. IN OUR CURRENT ARCHITECTURE THERE IS NO HYBRID REPAIR AS WE ARE DEALING WITH SHARED SUBJECTS IN THE SWAP ITSELF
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
