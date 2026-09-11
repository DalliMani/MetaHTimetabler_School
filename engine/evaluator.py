import numpy as np
from typing import Tuple, Dict, Set, List
from model.foundation import Subject, ProblemContext, Individual
from collections import Counter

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

def eval_timetable(individual: Individual, context: ProblemContext) -> Tuple[float, ...]:
    """
    Evaluates an already-initialized Individual using its maintained
    bookkeeping rather than rebuilding it.
    """
    timetable = individual.timetable
    teacher_schedule = individual.teacher_schedule
    room_schedule = individual.room_schedule
    class_period_load = individual.class_period_load

    # Hard: teacher clashes
    teacher_clash_penalty = 0.0
    for teacher_schedule_row in teacher_schedule:
        for occupants in teacher_schedule_row:
            if len(occupants) > 1:
                teacher_clash_penalty += len(occupants) - 1

    # Hard: room clashes
    room_clash_penalty = 0.0
    for room_schedule_row in room_schedule:
        for occupants in room_schedule_row:
            if len(occupants) > 1:
                room_clash_penalty += len(occupants) - 1

    # Soft: class teacher (homeroom) first period each day
    class_teacher_penalty = 0.0
    for c_idx, c_name in enumerate(context.class_list):
        ct = context.class_teachers.get(c_name)
        if ct is None:
            continue
        for day in range(context.days_per_week):
            subject = timetable[c_idx][day * context.periods_per_day]
            if subject is None or ct not in subject.teachers:
                class_teacher_penalty += 1

    # Soft: daily load (max 2 periods per day per class)
    student_load_penalty = 0.0
    for subject, (days, _) in class_period_load.items():
        day_counts = Counter(days)
        for count in day_counts.values():
            if count > context.max_subj_periods_per_day:
                student_load_penalty += count - context.max_subj_periods_per_day

    # Soft: teacher consecutive periods
    consecutiveness_penalty = 0.0
    for teacher_schedule_row in teacher_schedule:
        teacher_active = [bool(occupants) for occupants in teacher_schedule_row]

        for day in range(context.days_per_week):
            start = day * context.periods_per_day
            row = teacher_active[start:start + context.periods_per_day]

            run_length = 0
            for active in row:
                if active:
                    run_length += 1
                else:
                    if run_length > context.max_consecutive_periods:
                        consecutiveness_penalty += (run_length - context.max_consecutive_periods)
                    run_length = 0

            if run_length > context.max_consecutive_periods:
                consecutiveness_penalty += (run_length - context.max_consecutive_periods)

    # Soft: Core subjects – same period every day (mode deviation)
    period_deviation_penalty = 0.0
    for c_idx, c_name in enumerate(context.class_list):
        core_set = context.core_subjects.get(c_name)
        if core_set is None:
            continue

        for s_type_name in core_set:
            if s_type_name not in context.s_type_map:
                continue

            periods_list = []
            for slot_idx, subject in enumerate(timetable[c_idx]):
                if subject is not None and subject.subject_type == s_type_name:
                    periods_list.append(slot_idx % context.periods_per_day)

            if not periods_list:
                continue

            counter = Counter(periods_list)
            mode_period = counter.most_common(1)[0][0]
            period_deviation_penalty += sum(
                1 for p in periods_list if p != mode_period
            )

    # Custom penalty: Maths in last 4 periods
    custom_penalty = 0.0
    maths_idx = context.s_type_map.get('Maths', None)
    if maths_idx is not None:
        maths_penalty = 0
        for subject, (_, periods) in class_period_load.items():
            if subject.subject_type == 'Maths':
                maths_penalty += sum(1 for p in periods if 4 <= p < 8)
        custom_penalty += maths_penalty * 100

    return (
        float(teacher_clash_penalty),
        float(room_clash_penalty),
        float(class_teacher_penalty),
        float(student_load_penalty),
        float(consecutiveness_penalty),
        float(period_deviation_penalty),
        float(custom_penalty)
    )
