"""Unlinked source headings cannot silently become people or escape census audits."""
import copy
import gzip
import json

import pytest

import census_build as C
import excluded_audit as EA
import source_identity_groups as SIG


@pytest.fixture
def sources(tmp_path, monkeypatch):
    def path(name, school=None, **kwargs):
        return tmp_path / name

    monkeypatch.setattr(SIG.P, 'data', path)
    monkeypatch.setattr(SIG.P, 'data_w', path)
    rows = [dict(name='张三', name_listed='张三', dept='IIE', slot='Doctoral supervisors',
                 kind='main', year=year, half='H2', observed=f'{year}1201000000',
                 titles=['博导'], dept_title=['博导'], rank='other', division=None,
                 homepage=None, profile=None, capture_url=f'https://archive.example/{year}',
                 sha256=str(year % 10) * 64, quote='张三 博导') for year in (2016, 2017)]
    group = dict(kind=SIG.KIND, school='cas', unit='IIE', printed_name='张三',
                 worker='source-worker', reason_code='unresolved_source_identity',
                 reason='No common person identifier establishes the relationship between these dated headings.',
                 positive_role_evidence='D-0108: doctoral supervisor role remains established.',
                 sources_tried=[dict(url='https://archive.example/2016', sha256='6' * 64,
                                     result='The saved supervisor roster contains no person links.')],
                 observations=rows)
    group['id'] = SIG.group_id(group)
    doc = dict(school='cas', rows=[], source_identity_groups=[group])

    def write(name, value):
        path(name).write_text(json.dumps(value, ensure_ascii=False))

    write('rows.json', rows)
    write('census-name-aliases.json', doc)
    return rows, group, doc, path, write


def test_conservation_preserves_positive_roles_without_person_or_span(sources):
    rows, group, _, _, _ = sources
    retained, groups, summary = SIG.partition('cas', rows)
    assert retained == []
    assert groups[0]['observations'] == rows
    assert all(row['quote'] == '张三 博导' for row in groups[0]['observations'])
    assert summary['source_observations'] == summary['unresolved_observations'] == 2
    assert summary['retained_observations'] == 0
    candidate = SIG.candidate(group)
    decision = SIG.exclusion(candidate)
    assert decision['decision'] == 'excluded_unresolved'
    assert decision['reason_code'] == 'unresolved_source_identity'
    assert decision['years_listed'] == []
    assert decision['faculty_evidence'] == []


def test_changed_observation_and_overlapping_groups_fail_closed(sources):
    rows, group, doc, _, write = sources
    changed = copy.deepcopy(rows)
    changed[0]['quote'] = 'A changed source'
    with pytest.raises(ValueError, match='stale or invented'):
        SIG.partition('cas', changed)
    doc['source_identity_groups'].append(copy.deepcopy(group))
    doc['source_identity_groups'][-1]['reason'] += ' second review'
    doc['source_identity_groups'][-1]['id'] = SIG.group_id(doc['source_identity_groups'][-1])
    write('census-name-aliases.json', doc)
    with pytest.raises(ValueError, match='assigned more than once'):
        SIG.partition('cas', rows)


def test_missing_bibliography_does_not_hold_a_known_source_person(sources):
    rows, group, doc, _, write = sources
    rows[0]['profile'] = 'https://official.example/person/known'
    group['id'] = SIG.group_id(group)
    write('rows.json', rows)
    write('census-name-aliases.json', doc)
    with pytest.raises(ValueError, match='person pointer'):
        SIG.partition('cas', rows)


def test_singleton_display_name_requires_its_exact_typed_exclusion(sources):
    rows, group, _, _, write = sources
    _, _, summary = SIG.partition('cas', rows)
    write('census-faculty.json', dict(faculty=[], source_observation_partition=summary))
    candidate = SIG.candidate(group)
    unrelated = dict(name=candidate['name'], decision='accepted', source='dblp_affiliation',
                     source_id='https://dblp.org/pid/unrelated')
    bad, _ = SIG.gate_findings('cas', [candidate], [unrelated])
    assert any('exact typed' in item for item in bad)
    decision = SIG.exclusion(candidate)
    assert EA.source_selector(candidate) == group['id']
    assert EA.decision_covers(candidate, decision)
    assert not EA.decision_covers(candidate, unrelated)
    assert SIG.gate_findings('cas', [candidate], [decision])[0] == []
    write('census-faculty.json', dict(faculty=[]))
    assert any('partition missing or stale' in item for item in SIG.gate_findings('cas', [candidate], [decision])[0])


def test_groups_share_the_existing_independent_audit_and_staleness_rule(sources):
    _, group, _, _, write = sources
    decision = SIG.exclusion(SIG.candidate(group))
    other = dict(name='Unresolved dump person', source_id='https://dblp.org/pid/other',
                 decision='excluded_unresolved', reason='Unresolved source identity.',
                 reason_code='identity_collision', sources_tried=['actual source receipt'])
    decisions = [decision, other]
    write('cs-related-review.json', dict(decisions=decisions))
    assert any('audit missing' in item for item in EA.findings('cas', decisions)[0])
    draw = EA.draw('cas', 'source-worker')
    assert len(draw['sample']) == 2
    with pytest.raises(SystemExit, match='must not be the worker'):
        EA.record('cas', 'source-worker', [])
    EA.record('cas', 'independent-reviewer', [dict(name=name, verdict='pass',
              evidence='Synthetic fixture source review.') for name in draw['sample']])
    assert EA.findings('cas', decisions)[0] == []
    changed = copy.deepcopy(decisions)
    changed[0]['source_record']['observations'][0]['quote'] += ' changed'
    assert any('audit stale' in item for item in EA.findings('cas', changed)[0])


@pytest.mark.parametrize('payload', [
    {SIG.PREFIX + 'c' * 64: {'verified': True}},
    {'personLinks': [{'work': SIG.PREFIX + 'd' * 64}]},
    {'dblp': [SIG.PREFIX + 'a' * 64]},
    {'collection_person_id': SIG.PREFIX + 'b' * 64},
    {'name': '张三' + SIG.LABEL + 'IIE:123]'},
])
def test_source_group_ids_never_satisfy_person_or_bibliography_anchors(payload):
    with pytest.raises(ValueError, match='not a person|cannot enter'):
        SIG.reject_person_export(payload)


@pytest.mark.parametrize('observation_count', [1, 2])
def test_census_exports_only_resolved_people_and_preserves_partition(sources, monkeypatch, observation_count):
    rows, group, doc, path, write = sources
    rows = rows[:observation_count]
    group['observations'] = rows
    group['id'] = SIG.group_id(group)
    write('census-name-aliases.json', doc)
    resolved = dict(rows[0], name='Ada Example', name_listed='Ada Example',
                    titles=['Professor'], dept_title=['Professor'], rank='ladder',
                    profile='https://official.example/ada', quote='Ada Example Professor')
    rows = rows + [resolved]
    write('rows.json', rows)
    cfg = dict(key='cas', name='Test school', window=[2016, 2026], census={},
               departments=[dict(code='IIE', coverage='full', listings=[])])
    monkeypatch.setattr(C.S, 'get', lambda key: cfg)
    monkeypatch.setattr(C.CO, 'section', lambda key, *args, **kwargs: {})
    C.main('cas')
    census = json.loads(path('census-faculty.json').read_text())
    assert [record['name'] for record in census['faculty']] == ['Ada Example']
    assert census['source_observation_partition']['unresolved_observations'] == observation_count
    assert census['source_observation_partition']['retained_observations'] == 1
    collection = json.loads(gzip.decompress(path('collection.json.gz').read_bytes()))
    assert [person['name'] for person in collection['people']] == ['Ada Example']
    assert [record['pi'] for record in json.loads(path('listings.json').read_text())] == ['Ada Example']


def test_source_only_identity_cannot_gain_pi_status_from_rank_or_override(sources, monkeypatch):
    from collections import Counter
    from pihier.census import merge_census_rows
    rows, _, _, path, write = sources
    observation = dict(rows[0], name='Known Source [ECE photo abc]', name_listed='Known Source',
                       titles=['Professor Emeritus'], dept_title=['Professor Emeritus'], rank='emeritus',
                       source_identity_status='source_record_only',
                       profile=None, quote='Known Source Professor')
    write('rows.json', rows + [observation])
    write('dblp-ids.json', {observation['name']: dict(pid='https://dblp.org/pid/held',
                                                   orcid=['0000-0000-0000-0001'], basis='school_affiliation')})
    cfg = dict(key='cas', name='Test school', window=[2016, 2026], census={},
               departments=[dict(code='IIE', coverage='full', listings=[])])
    monkeypatch.setattr(C.S, 'get', lambda key: cfg)
    monkeypatch.setattr(C.CO, 'section', lambda key, *args, **kwargs: {})
    C.main('cas')
    census = json.loads(path('census-faculty.json').read_text())['faculty']
    assert len(census) == 1 and not census[0]['is_pi']
    assert census[0]['source_record_only']
    assert census[0]['dblp'] == [] and census[0]['orcid'] == []
    with pytest.raises(ValueError, match='resolved person identity'):
        merge_census_rows(census, {census[0]['name']: {'is_pi': True}}, Counter())


def test_removing_final_group_requires_census_rebuild(sources):
    rows, _, doc, _, write = sources
    _, _, summary = SIG.partition('cas', rows)
    write('census-faculty.json', dict(faculty=[], source_observation_partition=summary))
    doc['source_identity_groups'] = []
    write('census-name-aliases.json', doc)
    assert any('partition missing or stale' in x for x in SIG.gate_findings('cas', [], [])[0])


def test_orphan_and_duplicate_group_decisions_cannot_pad_audit(sources):
    rows, group, _, _, write = sources
    _, _, summary = SIG.partition('cas', rows)
    write('census-faculty.json', dict(faculty=[], source_observation_partition=summary))
    candidate = SIG.candidate(group)
    decision = SIG.exclusion(candidate)
    orphan = copy.deepcopy(group)
    orphan['reason'] += ' superseded'
    orphan['id'] = SIG.group_id(orphan)
    bad, _ = SIG.gate_findings('cas', [candidate], [decision, SIG.exclusion(SIG.candidate(orphan))])
    assert any('orphan' in x for x in bad)
    bad, _ = SIG.gate_findings('cas', [candidate], [decision, decision])
    assert any('exact typed' in x for x in bad)
    mislabeled = dict(SIG.exclusion(SIG.candidate(orphan)), source='dblp_affiliation', source_id='ordinary-id')
    bad, _ = SIG.gate_findings('cas', [candidate], [decision, mislabeled])
    assert any('orphan' in x for x in bad)
    write('faculty-periods.json', [{'id': group['id'], 'facultyStart': '2020-01-01'}])
    assert any('not a person' in x for x in SIG.gate_findings('cas', [candidate], [decision])[0])


def test_source_author_cannot_self_audit_using_another_draw_operator(sources):
    _, group, _, _, write = sources
    decisions = [SIG.exclusion(SIG.candidate(group))]
    write('cs-related-review.json', dict(decisions=decisions))
    draw = EA.draw('cas', 'coordinator')
    assert set(draw['workers']) == {'coordinator', 'source-worker'}
    with pytest.raises(SystemExit, match='must not be the worker'):
        EA.record('cas', 'source-worker', [])


@pytest.mark.parametrize('change', [
    {'is_pi': True},
    {'name': 'Another Name', 'is_pi': True, 'aliases': ['Held Name']},
    {'name': 'Another Name', 'is_pi': True, 'collection_person_id': 'held-cid'},
])
def test_source_only_identity_cannot_be_readmitted_by_an_addition(change):
    from collections import Counter
    from pihier.census import merge_census_rows
    held = dict(name='Held Name', source_record_only=True, is_pi=False, collection_person_id='held-cid')
    addition = dict(name='Held Name', is_pi=False, **{})
    addition.update(change)
    with pytest.raises(ValueError, match='resolved person identity'):
        merge_census_rows([held, addition], {}, Counter())


@pytest.mark.parametrize('field,value', [
    ('reviewed_profile_name', 'Held Name'), ('dblp', ['https://dblp.org/pid/123/456.html']),
    ('orcid', ['https://orcid.org/0000-0000-0000-0001']), ('openalex', ['https://openalex.org/A123']),
    ('profile_url', 'https://faculty.example/people/ada/'),
])
def test_source_only_strong_ids_and_reviewed_name_cannot_bridge_admissions(field, value):
    held = dict(name='Held Name', source_record_only=True, is_pi=False,
                dblp=['123/456'], orcid=['0000-0000-0000-0001'], openalex=['A123'],
                profile_url='http://faculty.example/people/ada')
    admitted = dict(name='Ada Example', is_pi=True)
    admitted[field] = value
    with pytest.raises(ValueError, match='resolved person identity'):
        SIG.reject_source_record_admission([held, admitted], {})


def test_override_alias_cannot_reintroduce_source_only_name():
    held = dict(name='Held Name', source_record_only=True, is_pi=False)
    admitted = dict(name='Ada Example', is_pi=True)
    with pytest.raises(ValueError, match='resolved person identity'):
        SIG.reject_source_record_admission([held, admitted], {'Ada Example': {'aliases': ['Held Name']}})


def test_held_override_cannot_supply_bibliography_identity_to_an_admitted_row():
    held = dict(name='Held Name', source_record_only=True, is_pi=False)
    admitted = dict(name='Ada Example', is_pi=True)
    with pytest.raises(ValueError, match='resolved person identity'):
        SIG.reject_source_record_admission([held, admitted], {
            'Held Name': {'dblp': ['12/345']},
            'Ada Example': {'dblp': ['https://dblp.org/pid/12/345']}})


@pytest.mark.parametrize('mixed', [False, True])
def test_source_only_cannot_erase_positive_basis_or_merge_resolved_rows(sources, monkeypatch, mixed):
    rows, _, _, _, write = sources
    source = dict(rows[0], name='Held Name', name_listed='Held Name',
                  source_identity_status='source_record_only',
                  titles=['Professor Emeritus'] if mixed else ['Professor'],
                  dept_title=['Professor Emeritus'] if mixed else ['Professor'],
                  rank='emeritus' if mixed else 'ladder')
    observations = [source]
    if mixed:
        observations.append(dict(source, source_identity_status='resolved'))
    write('rows.json', observations)
    write('census-name-aliases.json', dict(school='cas', rows=[], source_identity_groups=[]))
    monkeypatch.setattr(C.S, 'get', lambda key: dict(key=key, name='Test', window=[2016, 2026],
                       census={}, departments=[dict(code='IIE', coverage='full', listings=[])]))
    monkeypatch.setattr(C.CO, 'section', lambda *args, **kwargs: {})
    with pytest.raises(ValueError, match='source-only identity conflicts'):
        C.main('cas')


def test_empty_source_group_still_rejected(sources):
    rows, group, doc, _, write = sources
    group['observations'] = []
    group['id'] = SIG.group_id(group)
    write('census-name-aliases.json', doc)
    with pytest.raises(ValueError, match='at least one unresolved observation'):
        SIG.partition('cas', rows)
