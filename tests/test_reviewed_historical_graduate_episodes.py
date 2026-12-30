"""Preserve undated graduate positives without ending a separate current episode."""
import collections
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import atlas_paths as P
import pi_coverage as PC
import schema_check as SC
import student_recall as R
from pihier import links as L, students as S


def episode(role, years, historical=False):
    row = dict(type='researched_membership', role=role, years=years,
               sources=[dict(url='https://lab.example/members', sha256='1' * 64,
                             quote='Alumni: Example Person, MSc researcher')],
               years_basis='literal dates only', retained_context={'unchanged': True})
    if historical:
        row.update(historical_graduate_episode=True,
                   qualification='Own Alumni category identifies this ended episode; dates remain unknown.')
    return row


def member(*relations):
    return dict(person='ext:example:person', name='Example Person', aliases=['E. Person'],
                roles=list(dict.fromkeys(r['role'] for r in relations if r['role'])), relations=list(relations))


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def correction(before, after):
    return dict(school='example', pi='One PI', student=before['person'], action='replace_relations',
                reason='Actual own alumni phase; preserve graduate facts and independent episodes.',
                expected_member_sha256=digest(before), relations=after['relations'], roles=after['roles'])


def schema_errors(decision):
    schema = json.loads((Path(__file__).resolve().parents[1] / 'schemas' /
                         'student-corrections.schema.json').read_text())
    return SC.validate([decision], schema, limit=100)


def apply(root, before, decision):
    P.data_w('student-corrections.json', root=root).write_text(json.dumps([decision]))
    other = member(episode('phd', [2026]))
    stu = {'One PI': {before['person']: copy.deepcopy(before)}, 'Other PI': {'other': copy.deepcopy(other)}}
    context = SimpleNamespace(here=root, school='example', n=collections.Counter())
    S.corrections(context, stu)
    assert stu['Other PI'] == {'other': other}
    return stu['One PI'][before['person']]


@pytest.mark.parametrize(('original', 'historical'), [('masters', 'masters_alumnus'), ('phd', 'phd_alumnus')])
@pytest.mark.parametrize('membership_type', ['researched_membership', 'direct_lab_membership'])
def test_guarded_undated_alumni_keep_positive_degree_sources_and_unknown_dates(tmp_path, original, historical, membership_type):
    before = member(episode(original, []))
    proposed = member(episode(historical, [], True))
    before['relations'][0]['type'] = proposed['relations'][0]['type'] = membership_type
    decision = correction(before, proposed)
    assert not schema_errors(decision)
    actual = apply(tmp_path, before, decision)
    assert actual['person'] == before['person'] and actual['aliases'] == before['aliases']
    for field in ['sources', 'years', 'years_basis', 'retained_context', 'type']:
        assert actual['relations'][0][field] == before['relations'][0][field]
    facts = PC.student_facts([actual])
    assert (facts['qualifying'], facts['current'], facts['alumni'], facts['dated']) == (1, 0, 1, 0)
    assert not R.is_current_phd(actual) and not R.is_current_phd_undated(actual)
    assert L.student_link_role_eligible(actual) and L.student_relation_years(actual) == []
    assert 'student_period_unproven' not in actual['relations'][0]


@pytest.mark.parametrize(('old_role', 'old_years', 'new_role', 'new_years', 'kind', 'current'), [
    ('masters_alumnus', [], 'phd', [2026], 'phd', True),
    ('masters_alumnus', [2026], 'phd', [2019], 'phd', False),
    ('phd_alumnus', [2026], 'masters', [2024], 'masters', False),
    ('phd_alumnus', [], 'masters', [2026], 'masters', True),
    ('phd_alumnus', [2020], 'phd', [2026], 'phd', True),
])
def test_actual_separate_episode_controls_current_credit_not_historical_degree(old_role, old_years, new_role, new_years, kind, current):
    row = member(episode(old_role, old_years, True), episode(new_role, new_years))
    before = copy.deepcopy(row)
    assert R.role_class(row) == kind and R.max_year(row) == max(new_years)
    facts = PC.student_facts([row])
    assert facts['qualifying'] == 1 and facts['current'] == int(current)
    assert facts['current_phd'] == int(current and kind == 'phd')
    assert R.is_current_phd(row) == (current and kind == 'phd')
    assert set(L.student_relation_years(row)) == set(old_years + new_years)
    assert row == before


def test_unknown_separate_current_phd_is_not_hidden_by_prior_masters():
    row = member(episode('masters_alumnus', [], True), episode('phd', []))
    assert R.role_class(row) == 'phd' and R.is_current_phd_undated(row)
    assert PC.student_facts([row])['current_phd'] == 1


def test_later_postdoc_does_not_create_a_second_graduate_episode():
    row = member(episode('masters_alumnus', [], True), episode('postdoc', [2026]))
    facts = PC.student_facts([row])
    assert (facts['qualifying'], facts['current'], facts['alumni']) == (1, 0, 1)
    assert not R.is_current_phd(row)


@pytest.mark.parametrize(('phd_years', 'masters_years', 'current_phd'), [
    ([2019], [2026], 0), ([2026], [2019], 1), ([], [2026], 1),
])
def test_later_masters_date_does_not_redate_a_doctoral_episode(phd_years, masters_years, current_phd):
    row = member(episode('phd', phd_years), episode('masters', masters_years))
    facts = PC.student_facts([row])
    assert facts['qualifying'] == facts['current'] == 1
    assert facts['current_phd'] == current_phd
    assert int(R.is_current_phd(row) or R.is_current_phd_undated(row)) == current_phd


@pytest.mark.parametrize(('degree', 'source_year', 'current_phd'), [
    ('phd_student', 2026, True), ('phd_student', 2019, False), ('masters', 2026, False),
])
def test_directory_umbrella_cannot_hide_specific_collection_degree_or_extend_its_date(degree, source_year, current_phd):
    context = episode(None, [source_year])
    context['type'] = 'source_advising_context'
    row = member(context, episode('Student / alumnus', [2026]))
    row['roles'].append(degree)
    before = copy.deepcopy(row)
    assert R.is_current_phd(row) == current_phd
    assert row == before


@pytest.mark.parametrize('change', ['plain_degree', 'missing_flag', 'false_flag', 'numeric_flag',
                                    'missing_qualification', 'blank_qualification', 'undated_advising',
                                    'postdoc_alumnus', 'period_unproven', 'unhashed_source'])
def test_undated_historical_path_cannot_waive_degree_source_or_phase_guards(tmp_path, change):
    before = member(episode('masters', []))
    after = member(episode('masters_alumnus', [], True))
    rel = after['relations'][0]
    if change == 'plain_degree': rel['role'] = 'masters'
    elif change == 'missing_flag': rel.pop('historical_graduate_episode')
    elif change == 'false_flag': rel['historical_graduate_episode'] = False
    elif change == 'numeric_flag': rel['historical_graduate_episode'] = 1
    elif change == 'missing_qualification': rel.pop('qualification')
    elif change == 'blank_qualification': rel['qualification'] = ' '
    elif change == 'undated_advising': rel['type'] = 'researched_advising'
    elif change == 'postdoc_alumnus': rel['role'] = 'postdoc_alumnus'
    elif change == 'period_unproven': rel['student_period_unproven'] = True
    elif change == 'unhashed_source': rel['sources'][0].pop('sha256')
    decision = correction(before, after)
    assert schema_errors(decision)
    with pytest.raises(ValueError):
        apply(tmp_path, before, decision)


def test_historical_permission_still_requires_the_exact_complete_member_guard(tmp_path):
    before = member(episode('masters', []))
    decision = correction(before, member(episode('masters_alumnus', [], True)))
    before['relations'].append(episode('phd', [2026]))
    with pytest.raises(ValueError, match='preimage changed'):
        apply(tmp_path, before, decision)


def test_unmarked_and_false_marked_records_keep_prior_classification_contract():
    before = member(episode('phd_alumnus', [2026]), episode('phd', [2026]))
    assert R.role_class(before) == 'alumni'
    after = copy.deepcopy(before)
    after['relations'][0]['historical_graduate_episode'] = False
    assert R.role_class(after) == R.role_class(before) and R.max_year(after) == R.max_year(before)
