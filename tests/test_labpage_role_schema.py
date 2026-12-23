"""Literal lab roles validate without changing the builder's student boundary."""
import json
from pathlib import Path

import pytest

import schema_check
from pihier.links import student_role_ok
from pihier.students import reviewed_relationship_type


def document(role):
    row = dict(name='Alex Example', pi='Pat Mentor', role=role, years=[2023],
               url='https://example.edu/people', sha256='a' * 64,
               quote=f'Alex Example ({role})', alumni=False,
               rule='LP-STU-01', auto=False, relationship='membership')
    return dict(school='fixture', generated_at='2026-12-23T00:00:00',
                rules={}, students=[row], papers=[])


def errors(doc):
    path = Path(__file__).resolve().parents[1] / 'schemas/labpage-additions.schema.json'
    return schema_check.validate(doc, json.loads(path.read_text()))


@pytest.mark.parametrize('role', ['intern', 'visitor'])
def test_literal_lab_roles_validate_and_remain_memberships(role):
    doc = document(role)
    assert errors(doc) == []
    row = doc['students'][0]
    assert reviewed_relationship_type(row, role) == 'researched_membership'
    assert reviewed_relationship_type({}, role) == 'researched_membership'
    with pytest.raises(ValueError, match='invalid reviewed relationship'):
        reviewed_relationship_type(dict(relationship='advising'), role)


def test_schema_admission_does_not_make_a_visitor_a_student():
    visitor = dict(name='Alex Example', roles=['visitor'], relations=[dict(
        role='visitor', sources=[dict(quote='Visitors: Alex Example, visiting scholar')])])
    assert not student_role_ok(visitor)
    visitor['relations'][0]['sources'][0]['quote'] = 'Alex Example (visiting PhD student)'
    assert student_role_ok(visitor)
    assert student_role_ok(dict(roles=['intern'], relations=[]))


def test_literal_role_support_retains_role_and_evidence_validation():
    doc = document('invented_degree')
    assert any('.role' in str(error) for error in errors(doc))
    doc['students'][0]['role'] = 'visitor'
    doc['students'][0]['sha256'] = 'unhashed'
    assert any('sha256' in str(error) for error in errors(doc))
    doc['students'][0]['sha256'] = 'a' * 64
    del doc['students'][0]['quote']
    assert any('quote' in str(error) for error in errors(doc))
