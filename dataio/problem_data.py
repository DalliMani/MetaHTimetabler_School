import csv
import string
import tomllib
from model.foundation import Subject, ProblemContext
from typing import List, Dict, Any

WHITESPACE_DICT = {ord(c): None for c in string.whitespace}

def remove_all_whitespaces(text: str) -> str:
    """Removes all whitespace characters from a string."""
    return text.translate(WHITESPACE_DICT)

def process_list_in_csv(text: str) -> List[str]:
    """Parses a CSV string representation of a list, e.g., '[A, B]' -> ['A', 'B']."""
    text = text.replace("[", "").replace("]", "")
    text = remove_all_whitespaces(text)
    return text.split(",")

def read_problem_csv(problem_csv_path: str) -> List[Subject]:
    """Reads the school timetabling problem from a Timetabling Problem CSV file. Returns a Subject object list"""
    subjects = []
    dialect = "school_timetabling_problem"
    try:
        csv.register_dialect(dialect, escapechar="\\")
    except csv.Error:
        pass

    with open(problem_csv_path, "r", newline="") as problem_csv:
        problem_reader = csv.reader(problem_csv, dialect=dialect)
        for row in problem_reader:
            if not row or "##" in row[0]:
                continue
            
            subject_type = row[0]

            if len(row) < 5 or not row[1] or not row[2] or not row[3] or not row[4]:
                 raise ValueError(f"Incomplete data for subject: {subject_type}. Expected 5 columns.")

            # Parse classes
            if "[" in row[1]:
                classes = process_list_in_csv(row[1])
            else:
                classes = [row[1].strip()]
            
            # Parse teachers
            if "[" in row[2]:
                teachers = process_list_in_csv(row[2])
            else:
                teachers = [row[2].strip()]
            
            room_id = row[3].strip()

            #Parse periods per week
            periods_str = remove_all_whitespaces(row[4])
            if not periods_str.isdigit():
                raise TypeError(f"Periods per week must be an integer for {subject_type}, got {periods_str}")
            periods_per_week = int(periods_str)

            subjects.append(Subject(
                subject_type=subject_type,
                classes=classes,
                teachers=teachers,
                room_id=room_id,
                periods_per_week=periods_per_week
            ))
    
    return subjects

def read_config_toml(config_toml_path: str) -> Dict[str, Any]:
    """Reads the school timetabling config from a Config TOML file. Returns a dictionary with necessary keys."""
    with open(config_toml_path, "rb") as tomlf:
        data = tomllib.load(tomlf)
    return data

def build_problem_context(sub_list: List[Subject], config: Dict[str, Any]) -> ProblemContext:
    """Takes the sub_list created by csv, and config by toml and makes a ProblemContext object"""
    class_list = []
    for sub in sub_list:
        for Class in sub.classes:
            if Class not in class_list:
                class_list.append(Class)
    
    class_id_map = {n:i for i,n in enumerate(class_list)}

    class_teachers = config["CLASS_TEACHERS"]
    core_subjects = config["CORE_SUBJECTS_PER_CLASS"]

    days_per_week = config["DAYS"]
    periods_per_day = config["PERIODS"]
    slots = days_per_week * periods_per_day

    max_consecutive_periods = config["MAX_CONSECUTIVE_PERIODS"]
    max_subj_periods_per_day = config["MAX_SUBJ_PERIODS_PER_DAY"]
    
    curriculum = {}
    for sub in sub_list:
        for _ in range(sub.periods_per_week):
            for class_name in sub.classes:
                curriculum.setdefault(class_name, []).append(sub)
    
    set_subject_types = sorted(set(sub.subject_type for sub in sub_list))
    set_teachers = sorted(set(t for sub in sub_list for t in sub.teachers))
    set_rooms = sorted(set(sub.room_id for sub in sub_list))

    t_map = {n:i for i,n in enumerate(set_teachers)}
    s_type_map = {n:i for i,n in enumerate(set_subject_types)}
    r_map = {n:i for i,n in enumerate(set_rooms)}

    return ProblemContext(
        subjects=sub_list,
        class_list=class_list,
        class_id_map=class_id_map,
        class_teachers=class_teachers,
        core_subjects=core_subjects,
        curriculum=curriculum,
        days_per_week=days_per_week,
        periods_per_day=periods_per_day,
        slots=slots,
        max_consecutive_periods=max_consecutive_periods,
        max_subj_periods_per_day=max_subj_periods_per_day,
        set_subject_types=set_subject_types,
        set_teachers=set_teachers,
        set_rooms=set_rooms,
        t_map=t_map,
        s_type_map=s_type_map,
        r_map=r_map,
        num_teachers=len(set_teachers),
        num_s_types=len(set_subject_types),
        num_rooms=len(set_rooms),
    )