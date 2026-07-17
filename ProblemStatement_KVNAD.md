# About
The problem statement has not yet been generalised for all schools through a survey. It was built for KVNAD with consideration of constraints which are applicable to a vast majority of schools. Except the structure of the school, rest may be treated as general.

# Defintions and Concepts
1. A class is defined as combination of standard and section. 6A is a class of 6th standard/grade and A section of that standard/grade. 
2. We define a subejct as a combination of a subject-type, class being taught, teacher(s), and room.
3. A subject-type is the field it teaches. In our school for example, we have, English, Science, SST (Social Studies), Maths (Mathematics), Hindi, Sanskrit. And other "subjects" like Library, Games, Art, WE (Work Experience), Telugu, and German.
4. In papers, the concept subject is expanded by defining what they call an "event". But in our case, we have a strong subject class.

    4.1. A subject is Subject(subject, classes, teachers, room_id, periods_per_week)

    4.2. A subject called shared subject exists which is explained with HIN/SKT as the prime example

        All sections 9A,9B,9C have the subject HIN/SKT which is taught by two teachers. One for HIN and ONE for SKT. Representation: 

        HIN/SKT,"[9A,9B,9C]","[SK1,HN2,HN1]",9_HS,7
        
        All sections have this subject together. Let's say Monday, 2nd period. At this period, all sections will have this subject, the students will all pool together and split themselves into students of HIN and studetns of SKT. This never clashes due to room which is handled by creating a virtual room in the subject representation called "9_HS" where both these courses take place and no other subject ever occurs here so it will never clash. Teachers for HIN/SKT both must be simultaneously occupied while teaching this subject.
    4.3. Multiple subjects are allowed to exist for the same set of (classes, subject type, room_id). 
    
    This is done when let's say out of 6 periods of maths, 3 are taken by MA1, and 3 are taken by MA2. This representation is not difficult. We create 2 subjects as follows:

        Maths,7C,MA3,7C, 3
        Maths,7C,MA1,7C, 3
    4.4. Special subjects called core subjects may have their own set of constraints. 
    
    Different classes can have different set of core subjects. 
    
    They may be represented in the CSV/Subject representation by extending it to have a boolean isCore. But an alternative has been used where we maintain a dictionary such that each class (along with section) of the school is mentioned and their core subject-types are mentioned in a set. Any subject teaching that class if its subject-type is in the corresponding list, it is a core subject. E.g. {"6A":[list of core subejct types], ...}
# Structure of the School

1. We take classes 6 to 10 into consideration for timetabling.
2. Each class has 3 sections. A,B,C.
3. The school has 4 period before lunch break, and 4 after lunch break. 8 periods. 6 days of a week. 48 periods.


# Defintion of types of constraints

1. HARD PENALTY: These are constraints with extremely high priority to resolve. As such given high weights. Usually HARD PENALTIES are given to constraint violations which directly make a timetable infeasible. HARD CONSTRAINTS are generally applicable to all timetabling problems irrespective of school specific demands. (eg. no student attends two subjects at once). Lack of a HARD PENALTY makes a solution feasible by definition.

2. SOFT PENALTY: These constraints are result of intended behavior of the timetable by the school. These vary from school to school. The weight of each penalty also varies from school to school. As some give more priority to certain penalties than others. Lesser of a SOFT PENALTY makes a feasible solution more favourable than others. As referenced in CUSTOM PENALTY, as a rule of thumb, the number and weights given to SOFT PENALTIES varies from school to school but not their definition. 

3. CUSTOM PENALTY: These are extremely specific penalties which cannot be generalised as a certain behavior. E.g. In a certain school, the maths teachers want to have their classes in the afternoon as much as possible. This constraint cannot be generalised to all subjects, or teachers, or classes. Because of its extremely specific nature, cannot be abstracted to a wide range of timetable problems either. A CUSTOM PENALTY is defined for the needs of certain schools. This is sometimes due to limitation of the simple representation structure of the timetable/subject.

# Constraints

1. No student attends two subjects at once. (According to the definition of subject above including shared subjects and split-teacher subjects). HARD PENALTY.

    1.2. This is actually prevented automatically in our solutions by representing the individual as a list of class-timetables where the each class-timetable is the days * periods length list of subjects thereby inherently preventing clash and in these cases, this penalty is not evaluated.
2. No teacher shall be engaged in more than two subjects at once. HARD PENALTY.
3. No room can engage more than one subject. HARD PENALTY.
4. Students do not like it when more than MAX_SUBJ_PERIODS_PER_DAY (=2) periods of a certain subject-type occur in a day. E.g. students hate doing 3 periods of English on any day. SOFT PENALTY.
5. Teachers do not like and avoid if possible a timetable where they have to teach more than MAX_CONSECUTIVE_PERIODS (=3) periods consecutively (on any day). SOFT PENALTY.
6. The school wants the students to have their class teachers (also known as homeroom teachers) teach the first class. SOFT PENALTY.

    6.1 In our implementations, a dictionary listing the class-teacher of each class (and section) {6A:teacher, ...} is given in the code.
7. A school has core subjects and extracurriculars (non-core). The core subjects are to fall in the same period everyday or as close as possible every day of the week. SOFT PENALTY.

    7.1 In our implementations as said earlier, it is represented as a dictionary of class as key and list of subject types as the core subjects. This basically: {"6A":[list of core subejct types], ...}
8. In a particular school, the maths teachers follow a philosphy that maths should be taught in the morning half that is in the first NUM_PERIODS/2 (first four in our specific case) of the day. CUSTOM PENALTY