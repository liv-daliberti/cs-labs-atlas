"""Sparse corrections review only changed episodes without laundering legacy evidence."""
import collections
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import atlas_paths as P
import schema_check as SC
from pihier import students as S


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def relation(role='masters', years=None):
    return dict(type='researched_membership', role=role, years=[2026] if years is None else years,
                sources=[dict(url='https://lab.example/people', sha256='1' * 64,
                              quote='Example Person: former MSc researcher')],
                literal_context={'keep': ['all', 'fields']})


def member():
    return dict(person='ext:example:person', name='Example Person', aliases=['E. Person'],
                roles=['masters'], corrections=[dict(action='rename', reason='Prior actual identity review')],
                relations=[dict(type='academic_advising', role='Student / alumnus', years=[],
                                sources=[dict(url='https://directory.example/person', sha256='2' * 64,
                                              quote='Student / alumnus')], old_field={'raw': True}),
                           dict(type='source_advising_context', role=None, years=[],
                                sources=[dict(url='https://directory.example/person', sha256='2' * 64,
                                              quote='')]), relation()])


def decision(row):
    replacement = copy.deepcopy(row['relations'][2])
    replacement.update(role='masters_alumnus', historical_graduate_episode=True,
                       qualification='Own literal Alumni heading; preserve source dates.')
    return dict(school='example', pi='One PI', student=row['person'], action='replace_relations',
                reason='Qualify the actual ended Masters episode only.',
                expected_member_sha256=digest(row), relation_updates=[dict(index=2,
                    expected_relation_sha256=digest(row['relations'][2]), relation=replacement)])


def schema_errors(decisions):
    schema = json.loads((Path(__file__).resolve().parents[1] / 'schemas' /
                         'student-corrections.schema.json').read_text())
    return SC.validate(decisions, schema, limit=100)


def execute(root, stu, decisions, counter=None):
    P.data_w('student-corrections.json', root=root).write_text(json.dumps(decisions))
    context = SimpleNamespace(here=root, school='example', n=counter if counter is not None else collections.Counter())
    S.corrections(context, stu)
    return context.n


def test_sparse_revises_only_reviewed_relation_and_preserves_invalid_legacy_foreign_history(tmp_path):
    row = member()
    # Deliberately share a Python object across labs: mutation may not leak to the other PI.
    stu = {'One PI': {row['person']: row}, 'Other PI': {row['person']: row}}
    before = copy.deepcopy(stu)
    d = decision(row)
    assert not schema_errors([d])
    counts = execute(tmp_path, stu, [d, dict(school='foreign', action='replace_relations', relation_updates='invalid')])
    actual = stu['One PI'][row['person']]
    expected = copy.deepcopy(before['One PI'][row['person']])
    expected['relations'][2] = copy.deepcopy(d['relation_updates'][0]['relation'])
    expected['corrections'].append(dict(action=d['action'], reason=d['reason'], evidence=None))
    assert actual == expected and stu['Other PI'] == before['Other PI']
    assert actual['relations'][:2] == before['One PI'][row['person']]['relations'][:2]
    assert counts == {'student_corrections_replace_relations': 1}
    d['relation_updates'][0]['relation']['sources'][0]['quote'] = 'mutated input'
    assert actual == expected


def test_full_replacement_keeps_strict_validation_of_every_legacy_relation(tmp_path):
    row = member()
    d = decision(row)
    replacement = d.pop('relation_updates')[0]['relation']
    d['relations'] = copy.deepcopy(row['relations'])
    d['relations'][2] = replacement
    assert schema_errors([d])
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    with pytest.raises(ValueError):
        execute(tmp_path, stu, [d])
    assert stu == {'One PI': {row['person']: row}}


@pytest.mark.parametrize('change', ['boolean_index', 'float_index', 'negative_index', 'duplicate',
                                   'out_of_bounds', 'bad_relation_hash', 'stale_relation_hash',
                                   'bad_member_hash', 'stale_member_hash', 'missing_member_hash',
                                   'missing_member', 'both_modes', 'no_mode', 'empty_updates',
                                   'wrong_action', 'extra_update_field', 'blank_quote', 'missing_hash',
                                   'invalid_url', 'undated_advising', 'boolean_year'])
def test_all_sparse_failures_leave_entire_batch_and_counters_unchanged(tmp_path, change):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}, 'Other PI': {'foreign': copy.deepcopy(row)}}
    before = copy.deepcopy(stu)
    d = decision(row)
    update = d['relation_updates'][0]
    if change == 'boolean_index': update['index'] = True
    elif change == 'float_index': update['index'] = 2.0
    elif change == 'negative_index': update['index'] = -1
    elif change == 'duplicate': d['relation_updates'].append(copy.deepcopy(update))
    elif change == 'out_of_bounds': update['index'] = 3
    elif change == 'bad_relation_hash': update['expected_relation_sha256'] = 'not a hash'
    elif change == 'stale_relation_hash': update['expected_relation_sha256'] = '0' * 64
    elif change == 'bad_member_hash': d['expected_member_sha256'] = 'bad'
    elif change == 'stale_member_hash': d['expected_member_sha256'] = '0' * 64
    elif change == 'missing_member_hash': d.pop('expected_member_sha256')
    elif change == 'missing_member': d['student'] = 'absent'
    elif change == 'both_modes': d['relations'] = [relation()]
    elif change == 'no_mode': d.pop('relation_updates')
    elif change == 'empty_updates': d['relation_updates'] = []
    elif change == 'wrong_action': d['action'] = 'replace_sources'
    elif change == 'extra_update_field': update['accidental_field'] = 'not allowed'
    elif change == 'blank_quote': update['relation']['sources'][0]['quote'] = ' '
    elif change == 'missing_hash': update['relation']['sources'][0].pop('sha256')
    elif change == 'invalid_url': update['relation']['sources'][0]['url'] = 'file:///local'
    elif change == 'undated_advising': update['relation'].update(type='researched_advising', years=[])
    elif change == 'boolean_year': update['relation']['years'] = [True]
    counts = collections.Counter(existing=7)
    with pytest.raises(ValueError):
        execute(tmp_path, stu, [d], counts)
    assert stu == before and counts == {'existing': 7}


def test_sparse_batch_rolls_back_prior_unguarded_rename_on_application_time_guard_failure(tmp_path):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    before = copy.deepcopy(stu)
    rename = dict(school='example', pi='One PI', student=row['person'], action='rename',
                  name='Changed Name', reason='Earlier independent operation')
    counts = collections.Counter(prior=3)
    with pytest.raises(ValueError, match='preimage changed'):
        execute(tmp_path, stu, [rename, decision(row)], counts)
    assert stu == before and counts == {'prior': 3}


def test_sparse_batch_validates_all_revised_relations_before_mutation(tmp_path):
    row = member()
    d = decision(row)
    bad = relation()
    bad['sources'][0]['quote'] = ''
    d['relation_updates'].append(dict(index=0, expected_relation_sha256=digest(row['relations'][0]), relation=bad))
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    counts = collections.Counter()
    with pytest.raises(ValueError):
        execute(tmp_path, stu, [d], counts)
    assert stu['One PI'][row['person']] == row and not counts


@pytest.mark.parametrize('change', ['both_modes', 'no_mode', 'wrong_action', 'boolean_index',
                                   'negative_index', 'extra_field', 'missing_guard', 'blank_quote'])
def test_schema_enforces_sparse_shape_and_shared_strict_relation_schema(change):
    d = decision(member())
    if change == 'both_modes': d['relations'] = [relation()]
    elif change == 'no_mode': d.pop('relation_updates')
    elif change == 'wrong_action': d.update(action='replace_sources', years=[2026], sources=relation()['sources'])
    elif change == 'boolean_index': d['relation_updates'][0]['index'] = True
    elif change == 'negative_index': d['relation_updates'][0]['index'] = -1
    elif change == 'extra_field': d['relation_updates'][0]['extra'] = True
    elif change == 'missing_guard': d.pop('expected_member_sha256')
    elif change == 'blank_quote': d['relation_updates'][0]['relation']['sources'][0]['quote'] = ' '
    assert schema_errors([d])
