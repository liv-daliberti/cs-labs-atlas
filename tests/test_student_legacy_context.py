"""Explicit provenance cannot admit student claims or evade programme rules."""
import copy
import hashlib
import json
from collections import Counter
from types import SimpleNamespace

import pytest
import schema_check

from pihier import links, students as S


def context_relation():
    return dict(type='researched_membership', role='member', years=[],
                student_period_unproven=True, unverified_legacy_context=True,
                weak='program_adviser',
                sources=[dict(url='https://example.edu/people', sha256='1' * 64,
                              quote='Example Member Program: Example Programme Email x Academic Advisor: Programme Adviser')])


def run_cleanup(relations):
    row = dict(person='member', name='Example Member', roles=['member'], relations=copy.deepcopy(relations))
    ctx = SimpleNamespace(pis=[dict(pi='Example PI', names=['Example PI'])],
                          stu={'Example PI': {'member': row}}, n=Counter())
    S.drop_weak(ctx, [])
    return ctx, row


def test_context_retains_original_flags_without_student_eligibility():
    rel = context_relation()
    ctx, row = run_cleanup([rel])
    assert ctx.stu['Example PI']['member'] is row
    assert row['relations'] == [rel]
    assert not links.student_role_ok(row)
    assert not links.student_link_role_eligible(row)
    assert links.student_relation_years(row) == []
    assert not links.near_relation(row, 2026)


@pytest.mark.parametrize('mixed', [False, True])
def test_affirmative_programme_claim_cannot_use_context_exemption(mixed):
    programme = context_relation()
    programme.pop('unverified_legacy_context')
    programme.pop('student_period_unproven')
    programme.update(role='masters', years=[2021])
    ctx, _ = run_cleanup(([context_relation()] if mixed else []) + [programme])
    assert not ctx.stu['Example PI']
    assert ctx.weak_dropped[0]['why'] == ['program_adviser']


def test_positive_undated_history_is_not_automatically_exempt():
    positive = context_relation()
    positive.pop('unverified_legacy_context')
    ctx, _ = run_cleanup([positive])
    assert not ctx.stu['Example PI']


@pytest.mark.parametrize('field,value', [
    ('unverified_legacy_context', 'yes'), ('unverified_legacy_context', False),
    ('years', [2026]), ('role', 'phd'), ('type', 'researched_advising'),
    ('student_period_unproven', False),
])
def test_malformed_marker_cannot_bypass_cleanup(field, value):
    rel = context_relation()
    rel[field] = value
    assert not S.unverified_legacy_context(rel)
    ctx, _ = run_cleanup([rel])
    assert not ctx.stu['Example PI']


@pytest.mark.parametrize('field,value', [
    ('unverified_legacy_context', 'yes'), ('years', [2026]),
    ('role', 'phd'), ('type', 'researched_advising'),
])
def test_corrections_reject_malformed_context_before_mutation(tmp_path, monkeypatch, field, value):
    before = dict(person='member', name='Example Member', roles=['masters'], relations=[])
    rel = context_relation()
    rel[field] = value
    digest = hashlib.sha256(json.dumps(before, ensure_ascii=False, sort_keys=True,
                                       separators=(',', ':')).encode()).hexdigest()
    decision = dict(school='example', pi='Example PI', student='member', action='replace_relations',
                    expected_member_sha256=digest, relations=[rel], reason='Explicit independent provenance qualification.')
    path = tmp_path / 'student-corrections.json'
    path.write_text(json.dumps([decision]))
    monkeypatch.setattr(S.P, 'data', lambda name, *a, **kw: tmp_path / name)
    stu = {'Example PI': {'member': copy.deepcopy(before)}}
    ctx = SimpleNamespace(here=tmp_path, school='example', n=Counter())
    with pytest.raises(ValueError, match='legacy context|student-period hold'):
        S.corrections(ctx, stu)
    assert stu['Example PI']['member'] == before


def test_native_schema_enforces_nonaffirmative_context_shape():
    from pathlib import Path
    root = Path(__file__).resolve().parent
    schema_path = root / 'students.schema.json'
    if not schema_path.exists():
        schema_path = Path(S.__file__).resolve().parents[2] / 'schemas' / 'students.schema.json'
    schema = json.loads(schema_path.read_text())
    contract = {'$ref': '#/$defs/relation', '$defs': schema['$defs']}
    rel = context_relation()
    assert not schema_check.validate(rel, contract)
    for field, value in [('years', [2026]), ('role', 'phd'), ('type', 'researched_advising'),
                         ('student_period_unproven', False), ('unverified_legacy_context', 'yes')]:
        bad = dict(rel, **{field: value})
        assert schema_check.validate(bad, contract)
