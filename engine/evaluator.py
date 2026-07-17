import numpy as np
from typing import Tuple, Dict, Set, List
from model.foundation import Subject, ProblemContext

# Penalty weights (corresponds to the original script)
# (teacher_clash_penalty, room_clash_penalty, 
# class_teacher_penalty, student_load_penalty, 
# consecutiveness_penalty, period_deviation_penalty, 
# custom_penalty)
WEIGHTS = (10000.0, 10000.0, 1000.0, 2000.0, 100.0, 1500.0, 1)

def weighted_cost(penalties: Tuple[float, ...]) -> float:
    """Scalar cost (lower is better) from the penalties tuple."""
    return sum(w * p for w, p in zip(WEIGHTS, penalties))

# TODO: To make a partial evaluator since much of the run of the code happens in evaluation, I should be able to create a partial evaluation function which takes an individual and a move as input and returns the new evaluation
# The best part is, for cases where evaluation is too complex to maintain, we can switch back to the normal full evaluation. For a swap, for example, we shouldn't have to re-evaluate the whole individual.

def eval_timetable(individual: List[List[Subject | None]], context: ProblemContext) -> Tuple[float, ...]:
    """
    Evaluates a candidate timetable based on various constraints and penalties.
    """
    num_classes = len(context.class_list)
    context.days_per_week

    teacher_schedule  = np.full((context.num_teachers, context.slots), -1, dtype=object)
    room_schedule     = np.full((context.num_rooms,    context.slots), -1, dtype=object)
    class_period_load = np.zeros(
        (num_classes, context.num_s_types, context.days_per_week, context.periods_per_day), dtype=np.int32)

    teacher_clash_penalty = 0.0
    room_clash_penalty    = 0.0
    custom_penalty        = 0.0

    # ---- First pass: fill schedules and class_period_load ----
    for c_idx, class_schedule in enumerate(individual):
        for slot_idx, subject in enumerate(class_schedule):
            if subject is None:
                continue

            s_type_idx = context.s_type_map[subject.subject_type]
            day        = slot_idx // context.periods_per_day
            period     = slot_idx  % context.periods_per_day
            class_period_load[c_idx, s_type_idx, day, period] += 1

            for teacher in subject.teachers:
                ti = context.t_map[teacher]
                existing = teacher_schedule[ti, slot_idx]
                if existing == -1:
                    teacher_schedule[ti, slot_idx] = id(subject)
                elif existing != id(subject):
                    teacher_clash_penalty += 1

            ri = context.r_map[subject.room_id]
            existing = room_schedule[ri, slot_idx]
            if existing == -1:
                room_schedule[ri, slot_idx] = id(subject)
            elif existing != id(subject):
                room_clash_penalty += 1

    # ---- Soft: class teacher (homeroom) first period each day ----
    class_teacher_penalty = 0.0
    for c_idx, c_name in enumerate(context.class_list):
        ct = context.class_teachers.get(c_name)
        if ct is None:
            continue
        for day in range(context.days_per_week):
            subject = individual[c_idx][day * context.periods_per_day]
            if subject is None or ct not in subject.teachers:
                class_teacher_penalty += 1

    # ---- Soft: daily load (max 2 periods per day per class) ----
    daily_load           = class_period_load.sum(axis=3)
    excess               = np.maximum(daily_load - context.max_subj_periods_per_day, 0)
    student_load_penalty = float(excess.sum())

    # ---- Soft: teacher consecutive periods ----
    teacher_active = (teacher_schedule != -1).astype(np.int32)
    teacher_daily  = teacher_active.reshape(context.num_teachers, context.days_per_week, context.periods_per_day)
    consecutiveness_penalty = 0.0
    for t_idx in range(context.num_teachers):
        for d in range(context.days_per_week):
            row     = teacher_daily[t_idx, d]
            changes = np.where(np.diff(np.concatenate([[0], row, [0]])))[0]
            run_lens = changes[1::2] - changes[::2]
            excess_c = run_lens[run_lens > context.max_consecutive_periods] - context.max_consecutive_periods
            consecutiveness_penalty += float(excess_c.sum())

    # ---- Soft: Core subjects – same period every day (mode deviation) ----
    period_deviation_penalty = 0.0
    from collections import Counter
    for c_idx, c_name in enumerate(context.class_list):
        core_set = context.core_subjects.get(c_name)
        if core_set is None:
            continue
        for s_type_name in core_set:
            if s_type_name not in context.s_type_map:
                continue   # subject not present for this class
            s_type_idx = context.s_type_map[s_type_name]
            
            periods_list = []
            for day in range(context.days_per_week):
                for period in range(context.periods_per_day):
                    count = class_period_load[c_idx, s_type_idx, day, period]
                    periods_list.extend([period] * count)
            
            if not periods_list:
                continue
            
            counter = Counter(periods_list)
            mode_period = counter.most_common(1)[0][0]
            misplaced = sum(1 for p in periods_list if p != mode_period)
            period_deviation_penalty += float(misplaced)

    # ---- Custom penalty: Maths in last 4 periods ----
    maths_idx = context.s_type_map.get('Maths', None)
    if maths_idx is not None:
        # maths_counts shape: (num_classes, num_s_types, period)
        maths_counts = class_period_load.sum(axis=2)   
        maths_penalty = maths_counts[:, maths_idx, 4:8].sum()
        custom_penalty += float(maths_penalty * 100)

    return (float(teacher_clash_penalty), float(room_clash_penalty), float(class_teacher_penalty),
            student_load_penalty, consecutiveness_penalty, period_deviation_penalty, custom_penalty)
