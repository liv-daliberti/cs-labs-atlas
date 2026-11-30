"""Home correction history validates without weakening current home or source requirements."""
import copy
import json
from pathlib import Path

import pytest

import schema_check as S


SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'schemas' /
                     'home-department-decisions.schema.json').read_text())


def decision():
    return {'Person Example': dict(
        home_department='Learning', why_home_department='The official profile states Learning.',
        home_department_evidence=[dict(url='https://example.edu/person', sha256='a' * 64,
                                       quote='Professor, Department of Learning')],
        superseded_home_department='Media',
        why_superseded_home_department='The directory heading named a different unit.')}


def test_researched_superseded_home_history_conforms():
    assert S.validate(decision(), SCHEMA) == []


@pytest.mark.parametrize('field', ['superseded_home_department', 'why_superseded_home_department'])
@pytest.mark.parametrize('value', ['', None, 1, ['Media']])
def test_history_fields_require_nonempty_strings(field, value):
    row = decision()
    row['Person Example'][field] = value
    assert any(field in path for path, _ in S.validate(row, SCHEMA))


def test_history_cannot_replace_current_home_or_source_evidence():
    for field in ['home_department', 'why_home_department', 'home_department_evidence']:
        row = decision()
        del row['Person Example'][field]
        assert any(field in error for _, error in S.validate(row, SCHEMA))
    row = decision()
    row['Person Example']['home_department_evidence'][0]['sha256'] = ''
    assert any('sha256' in path for path, _ in S.validate(row, SCHEMA))


def test_history_does_not_admit_arbitrary_decision_fields():
    row = copy.deepcopy(decision())
    row['Person Example']['unreviewed_identity'] = 'A123'
    assert any('unreviewed_identity' in path for path, _ in S.validate(row, SCHEMA))
