"""An ambiguous directory category must not override independently typed episodes."""
import copy

import pytest

import pi_coverage as PC
import student_recall as R
from pihier import links as L


def member(role=None, year=2025, umbrella_in_roles=True):
    umbrella = 'Student / alumnus'
    relations = [dict(type='academic_advising', role=umbrella, years=[2026],
                      sources=[dict(url='https://directory.example/person', quote='Example Person')])]
    roles = [umbrella] if umbrella_in_roles else []
    if role:
        roles.append(role)
        relations.append(dict(type='researched_membership', role=role, years=[year],
                              sources=[dict(url='https://lab.example/people', quote=f'Example Person ({role})')]))
    return dict(person='person', name='Example Person', roles=roles, relations=relations)


@pytest.mark.parametrize('umbrella_in_roles', [True, False])
@pytest.mark.parametrize(('role', 'kind', 'qualifying', 'current', 'link'), [
    ('phd', 'phd', 1, 1, True),
    ('masters', 'masters', 1, 1, True),
    ('postdoc', 'postdoc', 0, 0, False),
    ('phd_alumnus', 'alumni', 1, 0, True),
    (None, 'member_other', 0, 0, False),
])
def test_specific_evidence_controls_kind_and_credit_without_mutating_source(role, kind, qualifying, current, link, umbrella_in_roles):
    row = member(role, umbrella_in_roles=umbrella_in_roles)
    before = copy.deepcopy(row)
    assert R.role_class(row) == kind
    facts = PC.student_facts([row])
    assert facts['qualifying'] == qualifying
    assert facts['current'] == current
    assert R.is_current_phd(row) == (role == 'phd')
    assert L.student_role_ok(row) == link
    assert L.student_relation_years(row) == ([2025] if link else [])
    assert row == before


def test_umbrella_observation_does_not_extend_historical_masters_episode():
    row = member('masters', year=2019)
    assert L.student_relation_years(row) == [2019]
    assert not L.near_relation(row, 2026)
    assert PC.student_facts([row])['current'] == 0
    assert PC.student_facts([row])['alumni'] == 1


@pytest.mark.parametrize('role', ['alumni', 'alumnus', 'phd_alumnus', 'masters_alumnus'])
def test_unambiguous_alumni_still_preserve_historical_student_credit(role):
    row = member(role, year=2026)
    assert R.role_class(row) == 'alumni'
    assert not R.is_current_phd(row)
    assert PC.student_facts([row])['alumni'] == 1
    assert L.student_role_ok(row)
    assert L.student_relation_years(row) == [2026]


def test_relation_specific_role_survives_umbrella_only_top_level():
    row = member('phd')
    row['roles'] = [' Student  /  alumnus ']
    assert R.role_class(row) == 'phd'
    assert L.student_role_ok(row)
    assert L.student_relation_years(row) == [2025]
