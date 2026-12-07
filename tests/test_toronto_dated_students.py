"""R-STU-14a (owner 2026-12-07, D-0116): how Toronto's reviewed students without dates were dated."""
import json
from pathlib import Path

REVIEWED = Path(__file__).resolve().parents[1] / 'hierarchy' / 'toronto' / 'reviewed'   # route-ok: tracked reviewed files of the checkout under test
WINDOW = range(2016, 2027)
CAPTURED = 2026


def dated_rows():
    for name in ('few-students', 'labpage', 'roster'):
        for entry in json.loads((REVIEWED / f'{name}-evidence.json').read_text()):
            for row in entry.get('students') or []:
                if 'years_dated_2026_12_07' in row:
                    yield entry['pi'], row, row['years_dated_2026_12_07']


def test_R_STU_14a_every_dated_row_names_its_decision_basis_and_evidence():
    rows = list(dated_rows())
    assert len(rows) >= 248
    for pi, row, why in rows:
        who = (pi, row['name'])
        assert why['decision'] == 'D-0116' and why['evidence'], who
        assert row['years'] == sorted(set(row['years'])) and set(row['years']) <= set(WINDOW), who
        if row['years_basis'] == 'coauthored_lab_papers':    # the years are those of named papers
            assert isinstance(why['evidence'], list), who
        elif row['years_basis'] == 'stated':                 # the words of the source that give the date
            assert isinstance(why['evidence'], str), who
        else:                                                # a fresh current list, with or without shared papers
            assert row['years_basis'] in ('capture_date', 'capture_date and coauthored_lab_papers'), who
            assert CAPTURED in row['years'] and why['evidence']['captured'], who
            assert bool(why['evidence']['papers']) == (row['years_basis'] != 'capture_date'), who


def test_R_STU_14a_later_collaborators_of_fleet_stay_undated():
    names = {row['name'] for pi, row, _ in dated_rows() if pi == 'David Fleet'}
    assert not names & {'Marcus Brubaker', 'Mohammad Norouzi', 'Leonid Sigal'}
