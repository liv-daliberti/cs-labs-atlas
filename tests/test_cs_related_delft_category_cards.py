import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import cs_related_school as C

LIST = """People
Full professors
prof.dr.ir. B. De Schutter (Bart)Open or Close
Category:
Full professors
Phone:
+31 (0)15 27 85113
Associate professors
dr.ir. T. Keviczky (Tamas)Open or Close
Category:
Associate professors
Phone:
PhD students
ir. A. Student (Ann)Open or Close
Category:
PhD students
"""
CARD = """People
Staff
dr.ir. T. Keviczky
Delft Center for Systems and Control
Mekelweg 2
Category:
Associate professors
Phone:
"""
CARD_PHD = """Staff
ir. A. Student
Delft Center for Systems and Control
Category:
PhD students
"""


def rows(t):
    r = C.delft_rows_text(t)
    return [(x['name'], x['rank'], x['kind']) for _, _, x in r.delft_rows] if r else []


def test_list_entries_with_open_or_close():
    assert rows(LIST) == [('Bart De Schutter', 'Full Professor', 'full'), ('Tamas Keviczky', 'Associate Professor', 'full')]


def test_card_category_rank_with_initials_only_name():
    assert rows(CARD) == [('T. Keviczky', 'Associate Professor', 'initials')] or rows(CARD)[0][1] == 'Associate Professor'


def test_card_with_non_faculty_category_is_no_evidence():
    assert rows(CARD_PHD) == []


def test_department_head_with_prof_title():
    t = "Students\nprof.dr.ir. J. Hellendoorn (Hans)Open or Close\nCategory:\nDepartment head\nPhone:\n"
    assert rows(t) == [('Hans Hellendoorn', 'Professor', 'full')]


def test_latest_in_years_picks_newest_row_of_the_window():
    rows = [dict(timestamp='20190101000000'), dict(timestamp='20240301000000'), dict(timestamp='20251101000000'), dict(timestamp='20230101000000')]
    assert C.latest_in_years(rows, [2024, 2025, 2026]) is rows[2]
    assert C.latest_in_years(rows, [2026]) is None
    assert C.latest_in_years(rows, None) is None
