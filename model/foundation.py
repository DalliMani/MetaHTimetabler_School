import string
from dataclasses import dataclass, field
from typing import List, Set, Union, Tuple, Dict


# Let all the timetables be represented as:
#   The timetable is a list of lists. 
#   Each sublist is the timetable of each class. 
#   Each sublist is a single list of "Subject" objects each corresponding to a period of the week.
#   Therefore if a school has 48 periods in a week, each sublist will be of the length 48.

# As said in the problem statement, the subject is defined as follows
@dataclass(frozen=True)
class Subject:
    """
    Represents a subject to be scheduled.
    Uses frozen=True to ensure hashability and immutability.
    """
    subject_type: str
    classes: Tuple[str, ...]
    teachers: Tuple[str, ...]
    room_id: str
    periods_per_week: int

    def __post_init__(self):
        # Ensure classes and teachers are tuples even if single values provided
        # Since it's frozen, we use object.__setattr__ for post-init conversion
        if not isinstance(self.classes, tuple):
            if isinstance(self.classes, list):
                object.__setattr__(self, 'classes', tuple(self.classes))
            else:
                object.__setattr__(self, 'classes', (self.classes,))
        if not isinstance(self.teachers, tuple):
            if isinstance(self.teachers, list):
                object.__setattr__(self, 'teachers', tuple(self.teachers))
            else:
                object.__setattr__(self, 'teachers', (self.teachers,))

    def __repr__(self) -> str:
        return f"{self.subject_type}_{self.classes}"


@dataclass
# TODO : Have to include custom constraints addition with helpers. Like as a timetabler, I want to add easily constraints for making certain subjects be in certain intervals of periods etc.
# I think the easiest UX would be something like a regex or sql, to match subjects matching certain conditions and penalty condition like what would give penalty or lack of what will give penalty.

class ProblemContext:
    """
    A container for all pre-computed data and lookup tables required for 
    evaluation and optimization.
    Also, contains all of the given problem information from the input.
    """
    subjects: List[Subject]
    class_list: List[str]
    class_id_map: Dict[str, int]
    class_teachers: Dict[str, str]
    core_subjects: Dict[str, List[str]]
    curriculum: Dict[str, List[Subject]]

    #Timetable structure
    days_per_week: int
    periods_per_day: int
    slots: int

    #Constraints info
    max_consecutive_periods: int
    max_subj_periods_per_day: int
    
    # Lookup maps for optimization performance
    set_subject_types: List[str]
    set_teachers: List[str]
    set_rooms: List[str]
    
    t_map: Dict[str, int]
    s_type_map: Dict[str, int]
    r_map: Dict[str, int]
    
    num_teachers: int
    num_s_types: int
    num_rooms: int

@dataclass
class Individual:
    """
    Represents one candidate timetable along with its maintained bookkeeping.
    """
    timetable: List[List[Subject | None]]
    locked_schedule: List[List[bool]]

    teacher_schedule: List[List[Set[Subject]]]
    room_schedule: List[List[Set[Subject]]]
    class_period_load: Dict[Subject, Tuple[List[int], List[int]]]

    evaluation: Tuple[float, ...] | None = None