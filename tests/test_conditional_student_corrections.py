"""A reviewed correction cannot silently discard newly sourced lab membership."""
import collections
import copy
import hashlib
import json
from types import SimpleNamespace

import pytest

import atlas_paths as P
from pihier import students


def member(name='Jingyi Chen'):
    return dict(person='ext:example:jingyi-chen', name=name, roles=['phd'], relations=[dict(
        type='researched_advising', role='phd', years=[2026], sources=[dict(
            url='https://example.edu/collective', sha256='1' * 64, quote='Jingyi Chen; advisers A and B')])])


def digest(row):
    return hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def apply(root, stu, corrections):
    P.data_w('student-corrections.json', root=root).write_text(json.dumps(corrections))
    ctx = SimpleNamespace(here=root, school='example', n=collections.Counter())
    students.corrections(ctx, stu)
    return ctx


def decision(row, **extra):
    return dict(school='example', pi='One PI', student=row['person'], action='drop',
                reason='Exact collective roster claim lacks this PI-specific source.',
                expected_member_sha256=digest(row), **extra)


def test_exact_correction_preserves_other_labs_and_replays(tmp_path):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}, 'Other PI': {row['person']: copy.deepcopy(row)}}
    other = copy.deepcopy(stu['Other PI'])
    ctx = apply(tmp_path, stu, [decision(row)])
    assert not stu['One PI'] and stu['Other PI'] == other
    assert ctx.n['student_corrections_drop'] == 1
    assert apply(tmp_path, stu, [decision(row)]).n['student_corrections_drop'] == 0


@pytest.mark.parametrize('change', ['name', 'role', 'year', 'source_url', 'source_hash', 'source_quote', 'alias', 'new_relation'])
def test_new_or_changed_member_evidence_holds_before_any_mutation(tmp_path, change):
    row = member()
    current = copy.deepcopy(row)
    if change == 'name': current['name'] = 'Jingyi Chen New'
    elif change == 'role': current['roles'].append('postdoc')
    elif change == 'year': current['relations'][0]['years'].append(2025)
    elif change == 'source_url': current['relations'][0]['sources'][0]['url'] += '/new'
    elif change == 'source_hash': current['relations'][0]['sources'][0]['sha256'] = '2' * 64
    elif change == 'source_quote': current['relations'][0]['sources'][0]['quote'] += '; new source'
    elif change == 'alias': current['aliases'] = ['Jingyi Chen Alias']
    elif change == 'new_relation': current['relations'].append(dict(type='direct_lab_membership', years=[2026], sources=[]))
    stu = {'One PI': {row['person']: current}}
    before = copy.deepcopy(stu)
    with pytest.raises(ValueError, match='preimage changed'):
        apply(tmp_path, stu, [decision(row)])
    assert stu == before


def test_later_stale_guard_prevents_earlier_correction_mutation(tmp_path):
    row = member()
    other = member('Other Student')
    other['person'] = 'ext:example:other'
    stu = {'One PI': {row['person']: copy.deepcopy(row), other['person']: copy.deepcopy(other)}}
    bad = decision(other)
    bad['expected_member_sha256'] = '0' * 64
    before = copy.deepcopy(stu)
    with pytest.raises(ValueError, match='preimage changed'):
        apply(tmp_path, stu, [decision(row), bad])
    assert stu == before


def test_legacy_unconditional_correction_keeps_existing_contract(tmp_path):
    row = member()
    d = decision(row)
    d.pop('expected_member_sha256')
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    assert apply(tmp_path, stu, [d]).n['student_corrections_drop'] == 1


@pytest.mark.parametrize('invalid', ['bad', None, 0, ''])
def test_malformed_applicable_guard_holds(tmp_path, invalid):
    row = member()
    d = decision(row)
    d['expected_member_sha256'] = invalid
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    with pytest.raises(ValueError, match='valid expected_member_sha256'):
        apply(tmp_path, stu, [d])
    assert stu['One PI'][row['person']] == row


def test_prior_in_batch_evidence_change_cannot_be_silently_dropped(tmp_path):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    new_source = dict(url='https://example.edu/independent', sha256='2' * 64, quote='Independent lab source')
    replace = dict(school='example', pi='One PI', student=row['person'], action='replace_sources',
                   reason='Separately reviewed new source.', years=[2026], sources=[new_source])
    with pytest.raises(ValueError, match='preimage changed'):
        apply(tmp_path, stu, [replace, decision(row)])
    assert row['person'] in stu['One PI']
    assert stu['One PI'][row['person']]['relations'][0]['sources'] == [new_source]


def test_rename_keeps_the_old_form_and_the_reviewed_extra_aliases(tmp_path):
    row = member('Tigkas Panagiotis')
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    d = dict(decision(row), action='rename', name='Panagiotis Tigas', person='ext:example:panagiotis-tigas', aliases=['Panos Tigas'])
    ctx = apply(tmp_path, stu, [d])
    rec = stu['One PI']['ext:example:panagiotis-tigas']
    assert rec['name'] == 'Panagiotis Tigas' and rec['aliases'] == ['Tigkas Panagiotis', 'Panos Tigas']
    assert ctx.n['student_corrections_rename'] == 1


def test_guarded_source_correction_removes_the_unsupported_displayed_degree(tmp_path):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    source = dict(url='https://example.edu/profile', sha256='2' * 64,
                  quote='Visiting researcher; doctorate awarded by another university.')
    d = dict(decision(row), action='replace_sources', roles=['visiting'], role='visiting',
             type='researched_membership', years=[2026], sources=[source])
    apply(tmp_path, stu, [d])
    corrected = stu['One PI'][row['person']]
    assert corrected['roles'] == ['visiting']
    assert corrected['relations'] == [dict(type='researched_membership', years=[2026],
                                         role='visiting', sources=[source])]
    assert row['roles'] == ['phd']


@pytest.mark.parametrize('roles,guarded', [(['visiting'], False), ([], True), ('visiting', True), ([None], True)])
def test_invalid_role_replacement_fails_before_any_mutation(tmp_path, roles, guarded):
    row = member()
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    d = dict(decision(row), action='replace_sources', roles=roles, years=[2026], sources=[])
    if not guarded:
        d.pop('expected_member_sha256')
    with pytest.raises(ValueError, match='roles require guarded'):
        apply(tmp_path, stu, [d])
    assert stu['One PI'][row['person']] == row


def test_multiple_reviewed_episodes_preserve_later_membership_and_other_lab(tmp_path):
    row = member()
    later = dict(type='direct_lab_membership', role='postdoc', years=[2025], sources=[dict(
        url='https://example.edu/team', sha256='3' * 64, quote='Jingyi Chen, Postdoctoral researcher')])
    row['relations'].append(later)
    row['roles'].append('postdoc')
    stu = {'One PI': {row['person']: copy.deepcopy(row)}, 'Other PI': {row['person']: copy.deepcopy(row)}}
    other = copy.deepcopy(stu['Other PI'])
    degree = dict(type='researched_membership', role='phd_alumnus', years=[2016], sources=[dict(
        url='https://example.edu/profile', sha256='2' * 64, quote='Past PhD students: Jingyi Chen (2016)')])
    d = dict(decision(row), action='replace_relations', relations=[degree, later], roles=['phd_alumnus', 'postdoc'])
    ctx = apply(tmp_path, stu, [d])
    result = stu['One PI'][row['person']]
    assert result['relations'] == [degree, later]
    assert result['roles'] == ['phd_alumnus', 'postdoc']
    assert stu['Other PI'] == other
    assert ctx.n['student_corrections_replace_relations'] == 1
    d['relations'][0]['years'].append(2026)
    assert result['relations'][0]['years'] == [2016]


def test_unknown_time_visitor_preserves_identity_without_student_paper_links(tmp_path):
    from pathlib import Path
    from pihier import links
    from schema_check import validate
    import student_recall as recall
    row = member('Known Visitor')
    row['roles'] = ['visitor']
    row['relations'][0].update(type='researched_membership', role='visitor', years=[2021, 2026])
    relation = dict(type='researched_membership', role='visitor', years=[], sources=[dict(
        url='https://example.edu/team', sha256='2' * 64, quote='Visitors: Known Visitor')])
    d = dict(decision(row), action='replace_relations', relations=[relation], roles=['visitor'])
    schema = json.loads((Path(__file__).parents[1] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([d], schema)
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    apply(tmp_path, stu, [d])
    result = stu['One PI'][row['person']]
    assert result['person'] == row['person'] and result['relations'] == [relation]
    assert not links.student_role_ok(result)
    assert recall.role_class(result) != 'phd'
    assert not recall.is_current_phd(result) and not recall.is_current_phd_undated(result)
    ctx = SimpleNamespace(school='example', here=tmp_path, n=collections.Counter(), pls=collections.defaultdict(list),
        stu=stu, rows=[dict(pi='One PI', work='work', oa='W1', year=2026,
                          byline=['One PI', 'Known Visitor'], _bylines=[(['One PI', 'Known Visitor'], ['Known Visitor'])])])
    links.link_students(ctx)
    assert ctx.sp == []


@pytest.mark.parametrize('invalid', ['phd', 'advising', 'member', 'unguarded', 'source', 'hash', 'quote'])
def test_undated_correction_keeps_role_guard_and_source_requirements(tmp_path, invalid):
    from pathlib import Path
    from schema_check import validate
    row = member('Known Visitor')
    relation = dict(type='researched_membership', role='visitor', years=[], sources=[dict(
        url='https://example.edu/team', sha256='2' * 64, quote='Visitors: Known Visitor')])
    d = dict(decision(row), action='replace_relations', relations=[relation], roles=['visitor'])
    if invalid in ('phd', 'member'): relation['role'] = invalid
    elif invalid == 'advising': relation['type'] = 'researched_advising'
    elif invalid == 'unguarded': d.pop('expected_member_sha256')
    elif invalid == 'source': relation['sources'] = []
    elif invalid == 'hash': relation['sources'][0]['sha256'] = 'bad'
    elif invalid == 'quote': relation['sources'][0]['quote'] = ''
    schema = json.loads((Path(__file__).parents[1] / 'schemas/student-corrections.schema.json').read_text())
    assert validate([d], schema)
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    before = copy.deepcopy(stu)
    with pytest.raises(ValueError, match='replace_relations'):
        apply(tmp_path, stu, [d])
    assert stu == before


@pytest.mark.parametrize('invalid', ['unguarded', 'empty', 'year', 'bool_year', 'source', 'quote', 'hash', 'type'])
def test_malformed_episode_replacement_stops_before_earlier_mutation(tmp_path, invalid):
    row = member()
    relations = copy.deepcopy(row['relations'])
    d = dict(decision(row), action='replace_relations', relations=relations)
    if invalid == 'unguarded': d.pop('expected_member_sha256')
    elif invalid == 'empty': d['relations'] = []
    elif invalid == 'year': relations[0]['years'] = []
    elif invalid == 'bool_year': relations[0]['years'] = [True]
    elif invalid == 'source': relations[0]['sources'] = []
    elif invalid == 'quote': relations[0]['sources'][0]['quote'] = ' '
    elif invalid == 'hash': relations[0]['sources'][0]['sha256'] = 'not a hash'
    elif invalid == 'type': relations[0]['type'] = 'unrelated_event'
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    before = copy.deepcopy(stu)
    with pytest.raises(ValueError, match='replace_relations'):
        apply(tmp_path, stu, [decision(row), d])
    assert stu == before


def test_episode_schema_supports_runtime_validation_contract():
    from pathlib import Path
    from schema_check import validate
    schema = json.loads((Path(__file__).parents[1] / 'schemas/student-corrections.schema.json').read_text())
    row = member()
    d = dict(decision(row), action='replace_relations', relations=row['relations'])
    assert validate([d], schema) == []
    for key in ['relations', 'expected_member_sha256']:
        invalid = dict(d)
        invalid.pop(key)
        assert validate([invalid], schema)
    invalid = copy.deepcopy(d)
    invalid['relations'][0]['sources'][0].pop('quote')
    assert validate([invalid], schema)


def test_reviewed_within_lab_identity_keeps_both_degree_and_staff_roles(tmp_path):
    degree = member('Formal Student Name')
    degree['person'] = 'original:student'
    degree['roles'] = ['phd_alumnus']
    degree['relations'][0].update(role='phd_alumnus', years=[2017])
    staff = member('Short Student Name')
    staff['roles'] = ['postdoc', 'phd_alumnus']
    staff['relations'][0].update(type='researched_membership', role='postdoc')
    stu = {'One PI': {degree['person']: copy.deepcopy(degree), staff['person']: copy.deepcopy(staff)},
           'Other PI': {staff['person']: copy.deepcopy(staff)}}
    other = copy.deepcopy(stu['Other PI'])
    review = dict(school='example', pi='One PI', scope='within_lab', verdict='same_person',
                  a=[degree['person'], degree['name']], b=[staff['person'], staff['name']],
                  reason='Same thesis and primary person pointer, independently verified.')
    P.data_w('student-identity-review.json', root=tmp_path).write_text(json.dumps([review]))
    assert students.identity_review(SimpleNamespace(here=tmp_path, school='example'), stu) == 1
    result = stu['One PI'][degree['person']]
    assert result['roles'] == ['phd_alumnus', 'postdoc']
    assert result['relations'] == degree['relations'] + staff['relations']
    assert result['aliases'] == [staff['name']]
    assert result['merged'] == [staff['person']]
    assert stu['Other PI'] == other


@pytest.mark.parametrize('flag,role', [('yes', 'member'), (True, 'phd')])
def test_student_period_hold_requires_explicit_generic_membership(tmp_path, flag, role):
    row = member()
    relations = copy.deepcopy(row['relations'])
    relations[0].update(student_period_unproven=flag, role=role)
    d = dict(decision(row), action='replace_relations', relations=relations)
    stu = {'One PI': {row['person']: copy.deepcopy(row)}}
    with pytest.raises(ValueError, match='student-period hold'):
        apply(tmp_path, stu, [d])
    assert stu['One PI'][row['person']] == row
