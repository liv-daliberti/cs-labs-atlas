"""A faculty-discovery category cannot stand in for a reviewed academic home."""
import copy

import pytest

import home_departments_school as H
import census_overrides as C


EVIDENCE = dict(url='https://university.example/trustees.pdf', sha256='a' * 64,
                quote='Ada Example, Assistant Professor; College: Engineering')


def rows():
    return [dict(name='Ada Example', home_department='College: Engineering', also=['Mathematics'],
                 status='accepted', evidence=dict(EVIDENCE))]


def hold():
    return dict(home_department_unresolved=True, home_department_evidence=[dict(EVIDENCE)],
                why_home_department='The personnel action names only a college; no academic department is established.')


def test_sourced_unresolved_home_preserves_the_old_inference_and_real_secondary():
    result = H.apply_reviewed_homes(rows(), {'Ada Example': hold()}, lambda x: x)
    assert result[0]['status'] == 'hold' and result[0]['home_department'] is None
    assert result[0]['also'] == ['Mathematics']
    assert result[0]['unresolved_prior_home']['home_department'] == 'College: Engineering'
    assert result[0]['unresolved_prior_home']['evidence'] == EVIDENCE
    assert 'home_department_unresolved' in C.HOME_FIELDS


@pytest.mark.parametrize('change', [dict(home_department='Computer Science'), dict(primary_stated=True),
                                  dict(primary_unresolved=['Engineering', 'Mathematics']), dict(no_academic_department=True)])
def test_unresolved_home_does_not_invent_a_primary_or_claim_no_department_exists(change):
    decision = {**hold(), **change}
    with pytest.raises(SystemExit, match='unresolved home cannot assert'):
        H.apply_reviewed_homes(rows(), {'Ada Example': decision}, lambda x: x)


@pytest.mark.parametrize('field,value', [('home_department_evidence', []), ('why_home_department', ''),
                                        ('home_department_unresolved', 'yes')])
def test_unresolved_home_requires_real_source_evidence_and_a_reason(field, value):
    decision = copy.deepcopy(hold())
    decision[field] = value
    with pytest.raises(SystemExit):
        H.apply_reviewed_homes(rows(), {'Ada Example': decision}, lambda x: x)


def test_home_view_deduplication_keeps_distinct_original_evidence_and_names():
    original = rows()[0]
    other_source = dict(original, evidence=dict(EVIDENCE, sha256='b' * 64))
    other_native_name = dict(original, name='Ada Example [different native profile]')
    inputs = [original, copy.deepcopy(original), other_source, other_native_name]
    before = copy.deepcopy(inputs)
    assert H.unique_home_rows(inputs) == [original, other_source, other_native_name]
    assert inputs == before


def test_unresolved_primary_retains_a_new_source_stated_secondary():
    decision = {**hold(), 'also_home_departments': ['Software Institute']}
    row = H.apply_reviewed_homes(rows(), {'Ada Example': decision}, lambda x: x)[0]
    assert row['home_department'] is None and row['status'] == 'hold'
    assert row['also'] == ['Mathematics', 'Software Institute']
    assert row['unresolved_prior_home']['home_department'] == 'College: Engineering'
