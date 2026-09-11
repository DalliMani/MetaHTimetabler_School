Date: 2026/09/11

*** THIS MAY BE A MARKDOWN BUT IT IS SUPPOSED TO BE VIEWED AS NORMAL TEXT ***

# MY ORIGINAL PROMPT

Let's say there are subjects in our curriculum which dictates which classes
have what subjects etc. Now the shared subjects can be of any sizes 2,3,4.
Now if A shared subject is moved, the instance of subject should be swapped
on every parallel class it is occurring, same with the teachers who are
shared. Now when you're doing this, you will observe that the swap to
location is actually occupied by any combination. If I am swapping a
simultaneously 3-classes teachers subject, let's keep aside the teachers
for now. When swapping it from period 4 to period 2, for first class some
single subject may be there but for the other two classes a shared subject
may be present. Or it could be that each shared class is tangled in an
independent shared subject. Now here what I have imagined to be the solution
is akin to concept of priority inheritance in embedded systems scheduling,
and priority ceiling may also be applied. But yeah, we want the apply move to
swap the subjects in their destination, now recursively, those shared
subjects also undergo an apply move in their other locations. Now this is
where things get complicated. When you are swapping a shared subject you have
to search where its other occurrences are, which is kinda evident from the
classes involved, and they would have to be in the same period and day as the
others. So a temporal fixing and iterating across class rows can get us this.
Now this is a recursive solution. Can we use dynamic programming and do it
iteratively?



# ORIGINAL IDEA (thanks for LLM to understand my prompt and put this):


When a Subject is moved, move it in every class it belongs to. Its
destination may already contain other Subjects, which must themselves be
moved to the source position. If any of those Subjects are shared, the
same operation propagates to their other classes, and so on recursively.

Example:

       slot 4       slot 2
A        X            P
B        X            Q
C        X            R

X is shared by A,B,C. Moving X: 4 -> 2 means:

       slot 4       slot 2
A        P            X
B        Q            X
C        R            X

If Q is shared by B,D, then Q's movement must also propagate to D.
This creates a recursive chain of displacements. Shared Subjects therefore
behave like coupled objects rather than independent cells.


PROPOSED IMPLEMENTATION:

Treat the operation as constraint propagation rather than actual recursion.
Start with a pending logical movement:

    X: 4 -> 2

Put it in a worklist (stack/queue) and repeatedly process one displacement.
When its destination is occupied, add the displaced Subject's movement to
the worklist. For a shared Subject, the movement automatically applies to
every class in subject.classes.

    X: 4 -> 2
      ├── P: 2 -> 4
      ├── Q: 2 -> 4
      │     └── Q's other class occurrences
      └── R: 2 -> 4

Do NOT mutate the timetable while discovering these dependencies. First
resolve the complete displacement set, then apply it.

This is better viewed as constraint propagation / worklist graph traversal
than dynamic programming: the problem is not reusing solved subproblems,
but repeatedly propagating consequences until the constraint closure is
reached.

Cycles are naturally possible:

    A: 2 -> 4
    B: 4 -> 7
    C: 7 -> 2

A worklist + visited/displacement tracking handles these without recursion.

Suggested structure:

    apply_move()
        |
        +--> resolve_move()          # no mutation
        |        |
        |        +--> complete set of displacements
        |
        +--> apply_resolved_moves() # mutate + update bookkeeping
                 |
                 +--> timetable
                 +--> teacher_schedule
                 +--> room_schedule
                 +--> class_period_load

This separation is particularly useful for delta evaluation: the complete
set of affected Subject/slot pairs is known before mutation, so the same
resolved move can be used to calculate the evaluation delta.

locked_schedule adds one more rule: a locked destination cannot be displaced
through. If resolution hits a lock, reject the entire move and leave the
Individual unchanged. Thus move resolution is effectively transactional:
either the complete displacement can be resolved, or nothing is modified.

# ALTERNATIVE EXPLANATION 

Let's say there are subjects in our curriculum which dictates which classes
have what subjects etc. Now the shared subjects can be of any sizes 2,3,4.
Now if A shared subject is moved, the instance of subject should be swapped
on every parallel class it is occurring, same with the teachers who are
shared. Now when you're doing this, you will observe that the swap to
location is actually occupied by any combination. If I am swapping a
simultaneously 3-classes teachers subject, let's keep aside the teachers
for now. When swapping it from period 4 to period 2, for first class some
single subject may be there but for the other two classes a shared subject
may be present. Or it could be that each shared class is tangled in an
independent shared subject. Now here what I have imagined to be the solution
is akin to concept of priority inheritance in embedded systems scheduling
and priority ceiling may also be applied. But yeah, we want the apply move to
swap the subjects in its destination, now recursively, those shared subjects
also undergo an apply move in their other locations. Now this is where things
get complicated. When you are swapping a shared subject you have to search
where its other occurrences are, which is kinda evident from the classes
involved, and they would have to be in the same period and day as the others.
So a temporal fixing and iterating across class rows can get us this. Now
this is a recursive solution. Can we use dynamic programming and do it
iteratively?


# PROPOSED SOLUTION: ITERATIVE CONSTRAINT PROPAGATION

Dynamic programming is not quite the right abstraction. This is a
constraint-propagation problem with a worklist.

The fundamental operation is not "swap two cells". It is:

                MOVE SUBJECT S FROM SLOT A -> SLOT B

If S is shared, that logical movement applies simultaneously to every class
in S.classes. If any destination is occupied, that occupant is displaced,
creating another logical movement. Those consequences are put into a
worklist and processed iteratively.



# DEMONSTRATION


Suppose X is shared by A, B and C:

            slot 4       slot 2
    A          X            P
    B          X            Q
    C          X            R

We request:

                        X: 4 -> 2

Since X occurs in all three classes, the movement is simultaneously:

    A: 4 -> 2
    B: 4 -> 2
    C: 4 -> 2

But slot 2 is occupied in all three rows. Therefore the displaced subjects
acquire their own movement obligations:

                        X: 4 -> 2
                      /    |    \
                 P: 2->4 Q: 2->4 R: 2->4

Now suppose Q is itself shared by B and D:

            slot 4       slot 2
    B          X            Q
    D          Y            Q

Moving Q: 2 -> 4 requires:

    B: Q 2 -> 4
    D: Q 2 -> 4

But D/4 contains Y, so:

    Y: 4 -> 2

If Y is shared, its other classes are propagated too.

The dependency structure therefore looks like:

    X: 4 -> 2
    |
    +-- P: 2 -> 4
    |
    +-- Q: 2 -> 4
    |      |
    |      +-- Y: 4 -> 2
    |
    +-- R: 2 -> 4
           ...



# WHY A WORKLIST RATHER THAN RECURSION


The recursive formulation is conceptually:

    move(X)
      -> move(P)
      -> move(Q)
           -> move(Y)
      -> move(R)

But the dependency structure is not necessarily a tree. Different chains
can converge, and cycles are perfectly possible.

An iterative worklist represents exactly the same propagation:

    pending = [initial_move]

    while pending:
        move = pending.pop()
        resolve move
        add newly discovered displacements to pending

The algorithm terminates when there are no unresolved consequences.

A visited/displacement set prevents repeatedly processing the same logical
movement and lets us detect cycles.



# CYCLES

A valid displacement chain can form a cycle:

    A: 2 -> 4
    B: 4 -> 7
    C: 7 -> 2

Graphically:

                +------+
                |      v
    A --2-> 4--> B --7-> C
    ^                    |
    +---------2----------+

Recursion is possible here, but it is an unnecessarily awkward way of
representing the structure. A worklist naturally walks the graph and a
visited set handles the cycle.



## DO NOT MUTATE WHILE RESOLVING


There should be two distinct phases:

    1. resolve_move()
       Discover the complete displacement/permutation.
       DO NOT modify the timetable.

    2. apply_resolved_move()
       Perform the already-resolved changes.
       Update all maintained bookkeeping.

This distinction is important. If the timetable is modified while the
dependency chain is still being discovered, later lookups see a partially
modified state. That makes the result dependent on traversal order and makes
rollback much harder.

Instead, resolution produces something conceptually like:

    [
        (X, 4, 2),
        (P, 2, 4),
        (Q, 2, 4),
        (R, 2, 4),
        (Y, 4, 2),
        ...
    ]

Once this complete set is known, the actual timetable can be modified.



# LOCKED POSITIONS


locked_schedule adds a hard constraint to the propagation process.

If resolving:

    X: 4 -> 2

requires displacing a subject from a locked position, the whole proposed
move is rejected. We do not partially execute the chain.

Thus apply_move behaves transactionally:

    resolve successfully -> apply everything
    resolution fails     -> apply nothing

This is particularly important for interactive/human-edited timetables,
because a user lock is an explicit statement that the position must not be
disturbed by optimization.



# WHY THIS ARCHITECTURE IS USEFUL FOR DELTA EVALUATION


The resolver knows the complete set of changes BEFORE the Individual is
mutated. Therefore the exact affected state is available beforehand:

    Subject X: slots 4,2
    Subject P: slots 2,4
    Subject Q: slots 2,4
    ...

From this we know exactly which:

    - teacher_schedule entries change
    - room_schedule entries change
    - class_period_load entries change
    - class-teacher first-period constraints may change
    - teacher-consecutive runs may change
    - core-subject period distributions may change
    - custom penalties may change

Therefore the same resolved displacement set can later be passed to an
incremental evaluator:

                        requested move
                             |
                             v
                      resolve_move()
                             |
                             v
                 complete displacement set
                        /           \
                       /             \
                      v               v
             apply_resolved_move()  incremental_eval()
                      |               |
                      v               v
               new maintained state + evaluation delta

This is the important architectural payoff: the expensive reasoning about
WHICH things changed is performed once, and both mutation and delta
evaluation operate on the same resolved description of the move.



# CONCEPTUAL MODEL


The timetable cells are therefore not independent variables anymore.

A normal subject behaves roughly like:

    [class, slot] <-> [class, slot]

A shared subject behaves like one logical object spanning several rows:

    Subject X
       |
       +-- Class A, slot t
       +-- Class B, slot t
       +-- Class C, slot t

Moving X moves the whole coupled object. If that movement encounters another
coupled object, the constraint propagates into that object.

So the operator is better thought of as constructing a valid permutation of
coupled timetable objects than as independently swapping cells.

In short:

    apply_move(request)
        -> resolve the constraint closure iteratively
        -> obtain a complete displacement/permutation
        -> reject if locked constraints are violated
        -> apply the complete permutation
        -> update maintained bookkeeping
        -> later: calculate/update evaluation delta


# Bug issue with apply_resolved_moves

Your `clone_individual()` is fine. The problem is in the bookkeeping update I gave you.

The traceback exposes the actual issue:

```text
HIN/SKT_('9A', '9B', '9C')
teacher SK1
```

`HIN/SKT` is shared across **three classes**, but `teacher_schedule[SK1][9]` is a **set**. The Subject is stored only once in that set, regardless of whether it is taught to 1, 2, or 3 classes.

Our current code was doing this inside the class loop:

```python
for class_id in subject.classes:
    ...
    for teacher in subject.teachers:
        teacher_schedule[teacher_idx][source].remove(subject)
```

So it effectively does:

```text
class 9A:
    remove HIN/SKT from SK1 @ 9    ✓

class 9B:
    remove HIN/SKT from SK1 @ 9    ✗ already removed

class 9C:
    ...
```

That's the bug.

### Correct `apply_resolved_moves`

Teacher and room bookkeeping should be updated **once per logical Subject movement**, while `class_period_load` needs to be updated **once per class occurrence**.

```python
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
```

There is also a nice conceptual distinction here that matches your architecture:

```text
Subject movement
│
├── teacher_schedule
│      one logical Subject → one set entry
│
├── room_schedule
│      one logical Subject → one set entry
│
├── class_period_load
│      one occurrence per class → update for every class
│
└── timetable
       one occurrence per class → update for every class
```

So for:

```text
HIN/SKT ∈ ('9A', '9B', '9C')
```

moving `9 → 42`:

```text
teacher_schedule[SK1][9]
    remove HIN/SKT once

room_schedule[room][9]
    remove HIN/SKT once

class_period_load[HIN/SKT]
    remove (day, period) three times
    add    (day, period) three times

timetable
    9A: 9 → 42
    9B: 9 → 42
    9C: 9 → 42
```

That's the correct interpretation of the data structures you've designed.
