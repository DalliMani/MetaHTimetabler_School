# Files for Problem Input
The following files are used in the context of our solver to set the problem space. I like it due to their simplicity in working with and stuff.

1. The CSV with the curriculum.
    
    This uses the representation of "Subject" objects. It defines the subject as per the problem statement. Reading this csv will create the list of subjects aka the curriculum of the school. Basically tells which classes have which subjects, which classes are shared, which teachers come for a certain subject for a class, how many periods they teach, etc.

2. The TOML.

    The structure of the school provided in the ProblemStatement_KVNAD, we see that there is some data like number of classes, number of days in a week, number of periods in a day, etc, which is common for all schools but the values of the variables are different. To help in this abstraction we have a TOML to give the configuration. 

# Standards for the Files
## Problem CSV
General instructions
1. The python file reading the csv is set to **ignore any empty line or lines starting with `##`**.
2. First line is ignored and hence header row is compulsory.
3. The first field is name.
4. If the name is supposed to have comma, keep the name in double quotes (`""`), this is automatically done when you download as csv from Google Sheets or export an xlsx as csv in Excel.

Specifics

5. It is suggested to keep the first line in the CSV as follows so that it can be humanly differentiated to be a special file.

    `##This is a special CSV meant for inputting problem statement for translating the school timetabling problems. A new standard is being tested`
6. The dialect used for the special CSV files is

    `csv.register_dialect("school_timetabling_problem", delimiter=',', doublequote=True, escapechar="\\")`
7. The whitespaces in the names of classes, teacher codes, and room_ids are removed. Even if you keep them they will be removed. Hence if you face any issues, shift to a convention without spaces, this might get changed in the future.
8. There should not be any quotation marks `""` around classes or teacher names when used as part of a list.

    Following are valid subject declarations:

        HIN/SKT,"[9A,9B,9C]","[SK1,HN2,HN1]",9_HS,7
        Sanskrit,8C,SK1,8C, 3
        CS,"7B",CS2,Comp_Lab_Jr, 2
    But the following is invalid

        HIN/SKT,"[9A,"9B",9C]","["SK1",HN2,HN1]",9_HS,7
    as it used quotations marks `""` between the square brackets`[]`.
9. The format of each line representing subject is:

        subject_type, class(es list), teacher(s list), roomid, periods_per_week

An example of a working CSV file is the case of [KV NAD](/School_timetabling_problem_KVNAD.csv).

## Config TOML
Much of it is self-explanatory.

The following fields must be present:

| Field | About | Type |
| --- | --- | --- |
| DAYS | Number of days per week. | Pos. Integer |
| PERIODS | Periods per day | Pos. Integer |
| MAX_CONSECUTIVE_PERIODS | Maximum consecutive periods a teacher can teach without hating it | Pos. Integer |
| MAX_SUBJ_PERIODS_PER_DAY | Maximum number of periods of a subject in a day before students get exhausted of the subject | Pos. Integer |
| CLASS_TEACHERS | Class teachers for each class | Standard table of (class id, class teacher code) pairs |
| CORE_SUBJECTS_PER_CLASS | Core subjects list of each class | Standard table with each class id linked to a list of subject types

An example is given in [KV NAD Example](/School_timetabling_config_KVNAD.toml).

Planning to add another file which is subject/teacher/class custom preferences