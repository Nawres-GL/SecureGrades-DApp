import os
from pathlib import Path
DATA = Path(os.environ.get('SECUREGRADES_DATA', Path(__file__).parent / 'data'))
NODES = {
    5001: ('Teacher', 'Teacher'),
    5002: ('Nawres Ben Yahia', 'Student'),
    5003: ('Sami Demo', 'Student'),
    5004: ('Registrar', 'Registrar'),
    5005: ('Dean', 'Dean'),
}
TEACHER, REGISTRAR = 5001, 5004
STUDENTS = (5002, 5003)
DIFFICULTY = 4
COURSES = ('Blockchain', 'Artificial Intelligence', 'Data Science', 'Cloud Computing', 'Cybersecurity')
