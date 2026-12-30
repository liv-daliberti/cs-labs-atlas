"""A mixed MS/undergraduate category proves student dates, not a graduate degree."""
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


def episode(role='student', years=None, qualified=True):
    rel = dict(type='researched_membership', role=role, years=[2024, 2026] if years is None else years,
               sources=[dict(url='https://lab.example/members', sha256='1' * 64,
                             quote='Alumni — MS & Undergraduate: Example Person (2024–2026)')],
               source_heading='MS & Undergraduate', original_dates='2024–2026')
    if qualified:
        rel.update(graduate_level_unproven=True,
                   qualification='Known dated student episode; the combined heading does not establish individual degree level.')
    return rel


def member(*relations):
    return dict(person='ext:example:person', name='Example Person', aliases=['E. Person'],
                roles=list(dict.fromkeys(r['role'] for r in relations if r['role'])), relations=list(relations))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def decision(before, after):
    return dict(school='example', pi='One PI', student=before['person'], action='replace_relations',
                expected_member_sha256=digest(before), reason='Preserve actual student facts with unresolved degree level.',
                relations=after['relations'], roles=after['roles'])


def schema_errors(d):
    schema = json.loads((Path(__file__).resolve().parents[1] / 'schemas' /
                         'student-corrections.schema.json').read_text())
    return SC.validate([d], schema, limit=100)


def apply(root, before, after):
    d = decision(before, after)
    P.data_w('student-corrections.json', root=root).write_text(json.dumps([d]))
    stu = {'One PI': {before['person']: copy.deepcopy(before)}}
    S.corrections(SimpleNamespace(here=root, school='example', n=collections.Counter()), stu)
    return stu['One PI'][before['person']]


@pytest.mark.parametrize('kind', ['researched_membership', 'direct_lab_membership', 'researched_advising'])
def test_reviewed_known_student_keeps_period_source_and_links_without_degree_credit(tmp_path, kind):
    before = member(episode('masters', qualified=False))
    after = member(episode())
    before['relations'][0]['type'] = after['relations'][0]['type'] = kind
    assert not schema_errors(decision(before, after))
    assert PC.student_facts([before])['qualifying'] == 1
    actual = apply(tmp_path, before, after)
    snapshot = copy.deepcopy(actual)
    facts = PC.student_facts([actual])
    assert (facts['qualifying'], facts['current'], facts['alumni'], facts['phd'], facts['dated']) == (0, 0, 0, 0, 0)
    assert facts['rows'] == 1 and facts['role_mix'] == {'student_unspecified': 1}
    assert L.student_link_role_eligible(actual) == L.student_link_role_eligible(before)
    assert L.student_relation_years(actual) == L.student_relation_years(before) == [2024, 2026]
    assert R.is_current_phd(actual) == R.is_current_phd(before) == False
    assert R.is_current_phd_undated(actual) == R.is_current_phd_undated(before) == False
    assert actual['relations'][0]['sources'] == before['relations'][0]['sources']
    assert actual['relations'][0]['original_dates'] == before['relations'][0]['original_dates']
    assert 'student_period_unproven' not in actual['relations'][0]
    assert actual == snapshot


@pytest.mark.parametrize(('role', 'years', 'qualifying', 'current', 'phd'), [
    ('phd', [2026], 1, 1, 1), ('masters', [2026], 1, 1, 0),
    ('masters', [2019], 1, 0, 0), ('phd', [2019], 1, 0, 0),
    ('masters', [], 1, 1, 0), ('phd', [], 1, 1, 1),
])
def test_independent_unflagged_graduate_episode_keeps_its_credit_and_own_date(role, years, qualifying, current, phd):
    row = member(episode(), episode(role, years, qualified=False))
    before = copy.deepcopy(row)
    facts = PC.student_facts([row])
    assert (facts['qualifying'], facts['current'], facts['current_phd']) == (qualifying, current, phd)
    assert set(L.student_relation_years(row)) == {2024, 2026, *years}
    assert row == before


def test_historical_degree_keeps_alumni_credit_and_is_not_redated_by_uncertain_student_episode():
    old = episode('masters_alumnus', [], qualified=False)
    old.update(historical_graduate_episode=True, qualification='Actual Masters alumni episode; unknown dates.')
    row = member(old, episode())
    facts = PC.student_facts([row])
    assert (facts['qualifying'], facts['alumni'], facts['current'], facts['dated']) == (1, 1, 0, 0)
    assert L.student_relation_years(row) == [2024, 2026]


@pytest.mark.parametrize('kind', ['researched_membership', 'direct_lab_membership'])
def test_unknown_date_membership_does_not_fabricate_a_date_or_withhold_student_status(tmp_path, kind):
    before = member(episode('masters', [2026], qualified=False))
    after = member(episode(years=[]))
    after['relations'][0]['type'] = kind
    assert not schema_errors(decision(before, after))
    actual = apply(tmp_path, before, after)
    assert L.student_link_role_eligible(actual) and L.student_relation_years(actual) == []
    assert PC.student_facts([actual])['qualifying'] == 0


@pytest.mark.parametrize('change', ['phd', 'masters', 'phd_alumnus', 'masters_alumnus', 'undergrad',
                                   'member', 'postdoc', 'missing_qualification', 'blank_qualification',
                                   'numeric_flag', 'string_flag', 'period_unproven', 'historical',
                                   'undated_advising', 'bad_type', 'unhashed', 'legacy_context'])
def test_qualification_cannot_waive_asserted_degree_period_or_strict_source_rules(tmp_path, change):
    before = member(episode('masters', qualified=False))
    after = member(episode())
    rel = after['relations'][0]
    if change in {'phd', 'masters', 'phd_alumnus', 'masters_alumnus', 'undergrad', 'member', 'postdoc'}:
        rel['role'] = change
    elif change == 'missing_qualification': rel.pop('qualification')
    elif change == 'blank_qualification': rel['qualification'] = ' '
    elif change == 'numeric_flag': rel['graduate_level_unproven'] = 1
    elif change == 'string_flag': rel['graduate_level_unproven'] = 'true'
    elif change == 'period_unproven': rel['student_period_unproven'] = True
    elif change == 'historical': rel['historical_graduate_episode'] = True
    elif change == 'undated_advising': rel.update(type='researched_advising', years=[])
    elif change == 'bad_type': rel['type'] = 'source_advising_context'
    elif change == 'unhashed': rel['sources'][0].pop('sha256')
    elif change == 'legacy_context': rel['unverified_legacy_context'] = True
    after['roles'] = [rel['role']]
    assert not S.reviewed_graduate_level_unproven(rel)
    assert schema_errors(decision(before, after))
    with pytest.raises(ValueError):
        apply(tmp_path, before, after)


@pytest.mark.parametrize('role', ['phd', 'masters', 'student', 'postdoc', 'phd_alumnus'])
def test_unqualified_records_and_false_flags_keep_all_existing_consumer_values(role):
    row = member(episode(role, qualified=False))
    assert PC.graduate_coverage_episode_view(row) is row
    before = PC.student_facts([row])
    row['relations'][0]['graduate_level_unproven'] = False
    assert PC.graduate_coverage_episode_view(row) is row
    assert PC.student_facts([row]) == before
