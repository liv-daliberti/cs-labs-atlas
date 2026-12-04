"""Stage 2 must not resolve full-name contradictions or unmeasured scope as negatives."""
import collections
import json
from pathlib import Path
import pytest

import cs_related_school as C


@pytest.mark.parametrize(('faculty', 'aliases', 'candidate'), [
    ('Min H. Kim', ['M. Kim'], 'Minjun Kim'),
    ('Daeyoung Kim', ['D. Kim'], 'Daehyun Kim'),
    ('Tae-Kyun Kim', ['T. Kim'], 'Taewoo Kim'),
    ('Key-Sun Choi', ['K. Choi'], 'Jun Kyun Choi'),
    ('Sunghee Choi', ['S. Choi'], 'Seibum B. Choi'),
])
def test_initial_alias_cannot_resolve_a_conflicting_full_candidate(faculty, aliases, candidate):
    census = {faculty: dict(name=faculty, aliases=aliases, dblp=[])}
    assert C.census_alias(census, [candidate]) is None


def test_same_named_different_person_identifiers_stay_unresolved():
    census = {'Avery Scientist': dict(name='Avery Scientist', dblp=['https://dblp.org/pid/1'])}
    assert C.census_alias(census, ['Avery Scientist'], 'https://dblp.org/pid/2') is None
    assert C.census_alias(census, ['Different Source Spelling'], 'https://dblp.org/pid/1') == 'Avery Scientist'


@pytest.mark.parametrize(('forms', 'source'), [
    (['KeeEung Kim'], 'Kee-Eung Kim'),
    (['Kee Eung Kim'], 'Kim, Kee-Eung'),
    (['Karen Feigh'], 'Karen M Feigh'),
    (['Jong Cheol Park'], 'Jong C. Park'),
    (['Bob Smith'], 'Robert Smith'),
    (['L. Beril Toktay'], 'Toktay, L. Beril'),
    (['L. Jay Guo'], 'Jay L. Guo'),
    (['M. Frans Kaashoek'], 'Frans Kaashoek'),
    (['김현우'], '김현우'),
])
def test_supported_full_source_spellings_remain_compatible(forms, source):
    assert C.source_name_match(forms, source)


@pytest.mark.parametrize(('candidate', 'source'), [
    ('Dong Han Kim', 'Dong Ju Kim Adjunct Professor'),
    ('Hyun Uk Kim', 'Kim, Hyun Sik Position Assistant Professor'),
    ('Sejun Jeon', 'Jeon, Sanghun Position Associate Professor'),
])
def test_faculty_rank_cannot_be_borrowed_from_a_conflicting_given_name(candidate, source):
    assert C.faculty_evidence([('EE', 'source', 'sha', '20260101', source)], [candidate]) == []


def test_a_planned_arrival_is_not_a_current_appointment():
    pages = [('GSAI', 'source', 'sha', '20190101',
              'Jaegul Choo (joining in spring semester, 2020) Position : Associate Professor')]
    assert C.faculty_evidence(pages, ['Jaegul Choo']) == []
    pages.append(('GSAI', 'later', 'sha2', '20210101', 'Jaegul Choo Position : Associate Professor'))
    assert [r['observed'] for r in C.faculty_evidence(pages, ['Jaegul Choo'])] == ['20210101']


@pytest.mark.parametrize(('title', 'ladder'), [('교수', True), ('부교수', True), ('조교수', True),
                                             ('겸임교수', False), ('연구조교수', False), ('명예교수', False)])
def test_bilingual_card_latin_name_can_have_an_adjacent_korean_rank(title, ladder):
    pages = [('BIOENG', 'source', 'sha', '20190101',
              f'예종철(Jong Chul Ye) 직위 : {title} 연구분야 : 인공지능, 의료영상, 신호처리 Later Person Professor')]
    facts = C.faculty_evidence(pages, ['Jong Chul Ye'])
    assert len(facts) == 1 and facts[0]['ladder'] is ladder
    assert title in facts[0]['quote']
    assert C.faculty_evidence(pages, ['Jong Hyun Ye']) == []


def test_candidate_generation_rechecks_a_stale_weak_name_match(tmp_path, monkeypatch):
    (tmp_path / 'census-faculty.json').write_text(json.dumps({'faculty': [
        dict(name='Min H. Kim', aliases=['M. Kim'], sources=[], is_pi=True)]}))
    (tmp_path / 'cs-related-candidates-openalex.json').write_text(json.dumps([
        dict(name='Minjun Kim', names=['Minjun Kim'], author='https://openalex.org/A1',
             name_matches_pi=True, works=9, dblp_works=8, cs_share=.89, years=[2020])]))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None, *a, **k: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None, *a, **k: tmp_path / name)
    monkeypatch.setattr(C.S, 'get', lambda key: {'departments': [{'code': 'CS', 'coverage': 'full'}]})
    C.candidates('sample')
    assert [r['name'] for r in json.loads((tmp_path / 'cs-related-candidates.json').read_text())] == ['Minjun Kim']


def test_complete_official_scope_source_does_not_erase_an_unbound_metadata_candidate(tmp_path, monkeypatch):
    files = {'census-faculty.json': {'faculty': []},
             'cs-related-hand.json': [dict(name='Avery Kim', unit='EE', ladder=True,
                 url='https://example.edu/faculty/avery', sha256='a' * 64)],
             'cs-related-candidates-openalex.json': [dict(author='https://openalex.org/A1',
                 name='Avery Kim', names=['Avery Kim'], works=10, dblp_works=8, cs_share=.8, years=[2026])]}
    for name, value in files.items():
        (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.S, 'get', lambda key: {'departments': [], 'identity': {'name_only': 'propose'}})
    C.candidates('sample')
    rows = json.loads((tmp_path / 'cs-related-candidates.json').read_text())
    assert [r['source'] for r in rows] == ['openalex_rule', 'official_profile_ladder']
    assert rows[0]['openalex'] == ['https://openalex.org/A1']
    assert C.EA.source_selector(rows[1]).startswith('source-record:')


def stage2_scope_review(tmp_path, monkeypatch, *, strict=False, hangul=False, candidate=None, professor_name=None, pages=None, candidates=None, census=None):
    name = (candidate or {}).get('name') or ('김예시' if hangul else 'Avery Kim')
    pid = 'https://dblp.org/pid/1'
    source = 'unit_roster_discovery' if hangul else 'dblp_affiliation'
    files = {
        'census-faculty.json': {'faculty': census or []},
        'cs-related-candidates.json': candidates or [candidate or dict(name=name, source=source, dblp=pid, aliases=[])],
        'dblp-affiliated.json': {'persons': [dict(pid=pid, n_window=8, affiliations=[dict(text='Example University')])]},
    }
    for filename, value in files.items():
        (tmp_path / filename).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None, *a, **k: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None, *a, **k: tmp_path / name)
    cfg = {'identity': {'name_only': 'propose', 'common_surnames': ['kim']}} if strict else {}
    monkeypatch.setattr(C.S, 'get', lambda key: cfg)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: pages or [('EE', 'https://example.edu/faculty', 'a' * 64,
        '20260101', (professor_name or name) + (' 부교수' if hangul else ' Professor'))])
    monkeypatch.setattr(C, 'hand_evidence', lambda key: {})
    monkeypatch.setattr(C, 'reviewed_pi_basis', lambda key: {})
    monkeypatch.setattr(C, 'reviewed_candidate_dispositions', lambda *a: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: ({}, collections.defaultdict(set)) if hangul else None)
    C.review('sample')
    return (json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0],
            json.loads((tmp_path / 'census-additions.json').read_text()))


@pytest.mark.parametrize('strict', [False, True])
def test_scope_admission_respects_the_identifier_binding_charter(tmp_path, monkeypatch, strict):
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=strict)
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['dblp'] == ['https://dblp.org/pid/1']
    assert additions[0]['is_pi'] and additions[0]['years_listed'] == [2026]
    assert additions[0]['dblp'] == ([] if strict else ['https://dblp.org/pid/1'])


def test_unmatched_hangul_name_does_not_prove_no_computing_work(tmp_path, monkeypatch):
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, hangul=True)
    assert decision['faculty_evidence'][0]['ladder']
    assert decision['cs_basis']['openalex_share']['school_works'] == 0
    assert decision['decision'] == 'too_few_school_works'
    assert additions == []


def test_unbound_metadata_cannot_create_a_duplicate_core_faculty_addition(tmp_path, monkeypatch):
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True,
        census=[dict(name='Avery Kim', aliases=[], dblp=[], is_pi=True)])
    assert decision['decision'] == 'pending_identity_collision'
    assert decision['source_id'] == 'https://dblp.org/pid/1'
    assert 'existing census faculty' in decision['reason']
    assert additions == []


@pytest.mark.parametrize('owned_pid', [None, 'https://dblp.org/pid/other', 'https://dblp.org/pid/1'])
def test_exact_reviewed_outside_identifier_can_use_its_own_faculty_scope(tmp_path, monkeypatch, owned_pid):
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name='Avery Kim', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A2'])]
    reviewed = {'Avery Kim': dict(dblp=[owned_pid], dblp_identity_review={'decision': 'owned_person_identifier'})} if owned_pid else {}
    monkeypatch.setattr(C.CO, 'section', lambda key: reviewed)
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, candidates=rows)
    assert decision['decision'] == ('accepted' if owned_pid == 'https://dblp.org/pid/1' else 'pending_identity_collision')
    saved = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert saved[1]['decision'] == 'pending_identity_collision'
    assert len(additions) == (1 if owned_pid == 'https://dblp.org/pid/1' else 0)


def test_reviewed_outside_identifier_still_needs_faculty_role(tmp_path, monkeypatch):
    pid = 'https://dblp.org/pid/1'
    monkeypatch.setattr(C.CO, 'section', lambda key: {'Avery Kim': dict(
        dblp=[pid], dblp_identity_review={'decision': 'owned_person_identifier'})})
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp=pid),
            dict(name='Avery Kim', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A2'])]
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, candidates=rows,
        pages=[('EE', 'source', 'sha', '20260101', 'Different Person Professor')])
    assert decision['decision'] == 'pending_source_coverage' and additions == []


def test_supporting_official_role_is_not_a_competing_provider_identity(tmp_path, monkeypatch):
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name='Avery Kim', aliases=[], source='official_profile_ladder', unit='EE',
                 source_url='https://example.edu/faculty/avery', source_sha256='a' * 64)]
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, candidates=rows)
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['dblp'] == ['https://dblp.org/pid/1']
    assert len(additions) == 1


def test_owned_outside_openalex_record_uses_its_exact_share_without_owning_dblp(tmp_path, monkeypatch):
    aid = 'https://openalex.org/A1'
    rows = [dict(name='Avery Kim', aliases=[], source='openalex_rule', openalex=[aid]),
            dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1')]
    monkeypatch.setattr(C.CO, 'section', lambda key: {'Avery Kim': dict(openalex=[aid],
        openalex_identity_review={'decision': 'owned_person_identifier'})})
    monkeypatch.setattr(C, 'share_test', lambda *args: dict(result='computing', ids=[aid],
        school_works=10, dblp_indexed=8, share=.8, excluded=[]))
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, candidates=rows, hangul=True,
        pages=[('EE', 'source', 'sha', '20260101', 'Avery Kim Professor')])
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['openalex_share']['ids'] == [aid]
    assert len(additions) == 1
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert decisions[1]['decision'] == 'pending_identity_collision'


def test_owned_core_identifier_is_reconciled_before_unknown_homonym(tmp_path, monkeypatch):
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name='Avery Kim', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A2'])]
    _, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, candidates=rows,
        census=[dict(name='Avery Kim', aliases=[], dblp=['https://dblp.org/pid/1'], is_pi=True)])
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert [(d['source_id'], d['decision']) for d in decisions] == [
        ('https://dblp.org/pid/1', 'census_alias'), ('https://openalex.org/A2', 'pending_identity_collision')]
    assert additions == []


@pytest.mark.parametrize(('first', 'second'), [('Minjun Kim', 'Min Jun Kim'), ('Yong Hoon Lee', 'Yong H. Lee')])
def test_compatible_source_spellings_do_not_create_duplicate_faculty_or_false_negatives(tmp_path, monkeypatch, first, second):
    rows = [dict(name=first, aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name=second, aliases=[], source='openalex_rule', openalex=['https://openalex.org/A2'])]
    _, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, candidates=rows, professor_name=first)
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert len(decisions) == 2 and all(d['decision'] == 'pending_identity_collision' for d in decisions)
    assert {d['source_id'] for d in decisions} == {'https://dblp.org/pid/1', 'https://openalex.org/A2'}
    assert additions == []


def test_reviewed_bilingual_scope_alias_keeps_the_metadata_identity_separate(tmp_path, monkeypatch):
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name='김예시', aliases=[], source='unit_roster_discovery', unit='GSDS',
                 source_url='https://example.edu/people', source_sha256='a' * 64)]
    monkeypatch.setattr(C.CO, 'section', lambda key: {'김예시': {'aliases': ['Avery Kim']}})
    _, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, hangul=True, candidates=rows)
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert decisions[0]['decision'] == 'pending_identity_collision'
    assert decisions[0]['source_id'] == 'https://dblp.org/pid/1'
    assert decisions[1]['decision'] == 'too_few_school_works'
    assert additions == []


@pytest.mark.parametrize(('first', 'second'), [('Chang Hee Lee', 'Chang Hun Lee'),
                                             ('Hyun Woo Kim', 'Hyun Wook Kim'),
                                             ('John Robert Smith', 'John Richard Smith')])
def test_full_middle_names_do_not_match_merely_because_their_initials_agree(first, second):
    assert not C.source_name_match([first], second)
    assert not C.strict_name(first, second)


def test_short_middle_alias_cannot_rescue_a_full_middle_name_contradiction():
    forms = ['Chang Hee Lee', 'Chang H. Lee']
    assert not C.source_name_match(forms, 'Chang Hun Lee')
    assert C.source_name_match(forms, 'Lee, Chang-Hee')
    assert C.source_name_match(forms + ['Chang Hun Lee'], 'Chang Hun Lee')  # an explicit literal owned alias


def test_an_excluded_discovery_id_cannot_borrow_another_authors_share(tmp_path, monkeypatch):
    candidate = dict(name='Avery Kim', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A1'])
    measured = dict(result='computing', ids=['https://openalex.org/A2'], school_works=100,
                    dblp_indexed=80, share=.8, excluded=[dict(author='https://openalex.org/A1', why='namesake')])
    monkeypatch.setattr(C, 'share_test', lambda *a: measured)
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, hangul=True,
        candidate=candidate, pages=[('EE', 'source', 'sha', '20260101', 'Avery Kim Professor')])
    assert decision['decision'] == 'pending_identity_collision'
    assert decision['source_id'] == 'https://openalex.org/A1'
    assert decision['cs_basis']['openalex_share']['ids'] == ['https://openalex.org/A2']
    assert additions == []


@pytest.mark.parametrize('source', ['official_profile_ladder', 'unit_roster_discovery'])
def test_retained_idless_core_source_needs_a_source_binding(tmp_path, monkeypatch, source):
    candidate = dict(name='Avery Kim', aliases=[], source=source, unit='EE',
                     source_url='https://example.edu/new-profile', source_sha256='a' * 64)
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, candidate=candidate,
        census=[dict(name='Avery Kim', aliases=[], dblp=[], is_pi=True)])
    assert decision['decision'] == 'pending_identity_collision'
    assert decision['source_id'].startswith('source-record:')
    assert additions == []


def test_mixed_provider_alias_cannot_borrow_another_full_name_faculty_role(tmp_path, monkeypatch):
    candidate = dict(name='Sejun Jeon', aliases=['Sanghun Jeon', 'Seonmin Jeon', 'Su-Min Jeon'],
        source='openalex_rule', openalex=['https://openalex.org/A1'])
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True,
        candidate=candidate, professor_name='Sanghun Jeon')
    assert decision['decision'] == 'pending_source_coverage'
    assert decision['faculty_evidence'] == []
    assert decision['aliases'] == []
    assert additions == []


def test_only_explicit_reviewed_aliases_can_bridge_different_given_names():
    candidate = dict(name='이상완', aliases=['Sang Wan Lee'])
    assert C.candidate_names(candidate) == ['이상완']
    assert C.candidate_names(candidate, {'이상완': {'aliases': ['Sang Wan Lee']}}) == ['이상완', 'Sang Wan Lee']


def test_strict_census_identity_needs_its_own_identifier_binding():
    census = {'Avery Kim': dict(name='Avery Kim', aliases=[], dblp=[])}
    cfg = {'name_only': 'propose', 'common_surnames': ['kim']}
    pid = 'https://dblp.org/pid/1'
    assert C.census_alias(census, ['Avery Kim'], pid, identity_cfg=cfg) is None
    assert C.census_alias(census, ['Avery Kim'], openalex=['https://openalex.org/A1'], identity_cfg=cfg) is None
    assert C.census_alias(census, ['Avery Kim'], pid, identity_cfg=cfg,
        reviewed={'Avery Kim': {'dblp': [pid]}}) is None
    owned = {'Avery Kim': dict(dblp=[pid], dblp_identity_review={'decision': 'owned_person_identifier'})}
    assert C.census_alias(census, ['Avery Kim'], pid, identity_cfg=cfg, reviewed=owned) == 'Avery Kim'


def test_explicit_owned_openalex_review_is_exact_and_not_an_unreviewed_alias():
    census = {'Andreas Scientist': dict(name='Andreas Scientist', aliases=[], dblp=[])}
    cfg = {'name_only': 'propose', 'common_surnames': ['scientist']}
    aids = ['https://openalex.org/A1']
    owned = {'Andreas Scientist': dict(openalex=aids, aliases=['A. Scientist'],
        openalex_identity_review={'decision': 'owned_person_identifier'})}
    assert C.census_alias(census, ['A. Scientist'], openalex=aids, identity_cfg=cfg, reviewed=owned) == 'Andreas Scientist'
    assert C.census_alias(census, ['Andreas Scientist'], openalex=['https://openalex.org/A2'], reviewed=owned) is None
    assert C.census_alias(census, ['Andreas Scientist'], openalex=[*aids, 'https://openalex.org/A2'], reviewed=owned) is None
    unreviewed = {'Andreas Scientist': dict(openalex=aids, aliases=['A. Scientist'])}
    assert C.census_alias(census, ['A. Scientist'], openalex=aids, identity_cfg=cfg, reviewed=unreviewed) is None


def test_computing_share_cannot_use_a_conflicting_middle_given_name():
    assert not C.strict_name('Hyun Uk Kim', 'Hyun Sik Kim')
    assert not C.source_name_match(['Chang Hee Lee'], 'Chang Lee')
    assert not C.source_name_match(['Chang Lee'], 'Chang Hee Lee')
    assert C.strict_name('Jong Cheol Park', 'Jong C. Park')
    assert C.strict_name('Chang Hee Lee', 'Chang-Hee Lee')
    stats = {'https://openalex.org/A1': dict(raw=['Hyun Sik Kim'], n=20, cs=20, years=[2020], orcids={})}
    result = C.share_test((stats, {'kim': {'https://openalex.org/A1'}}), ['Hyun Uk Kim'], [], 2016)
    assert result['ids'] == [] and result['result'] == 'too_few_school_works'


@pytest.mark.parametrize('rank', ['연구조교수', '연구부교수', '겸임(30%)교수', '명예교수', '교수(겸임)'])
def test_korean_other_rank_is_retained_without_ladder_status(rank):
    evidence = C.faculty_evidence([('EE', 'u', 's', '20260101', '김예시 ' + rank)], ['김예시'])
    assert evidence and evidence[0]['ladder'] is False
    assert rank in evidence[0]['quote']


def test_distinct_hangul_additions_have_distinct_nonempty_native_person_ids(tmp_path, monkeypatch):
    candidate = dict(name='김예시', aliases=['Avery Kim'], source='dblp_affiliation', dblp='https://dblp.org/pid/1')
    _, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, candidate=candidate,
        pages=[('EE', 'u', 'a' * 64, '20260101', '김예시 교수')])
    first = additions[0]['collection_person_id']
    candidate['name'] = '박예시'
    _, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, candidate=candidate,
        pages=[('EE', 'v', 'b' * 64, '20260101', '박예시 교수')])
    assert first != additions[0]['collection_person_id']
    assert first.startswith('sample_fac_name-')


@pytest.mark.parametrize('entry', [
    '김민준(부임 예정) 조교수',
    '김준형(8월 부임 예정) 조교수',
    '홍철문_2024년9월1일부임예정 조교수',
    '김예시 조교수(4월1일자임용예정)',
    'Jimin Park Assistant Professor(2023.1월부임예정)',
])
def test_planned_korean_appointment_annotations_are_not_current_rank_evidence(entry):
    name = entry.split('(')[0].split('_')[0].removesuffix(' 조교수')
    if entry.startswith('Jimin Park'):
        name = 'Jimin Park'
    assert C.faculty_evidence([('EE', 'u', 's', '20230101', entry)], [name]) == []


def test_joining_research_topic_is_not_an_appointment_plan():
    assert not C.FUTURE_APPOINTMENT.search('Welding and Joining Processes')
    assert C.faculty_evidence([('ME', 'u', 's', '20260101',
        'Avery Scientist Professor Research: Welding and Joining Processes')], ['Avery Scientist'])[0]['ladder']


def test_admitted_years_use_only_qualifying_faculty_evidence(tmp_path, monkeypatch):
    pages = [('EE', 'old', 'a' * 64, '20180101', 'Avery Kim Professor'),
             ('EE', 'new', 'b' * 64, '20260101', 'Avery Kim Emeritus Professor')]
    decision, additions = stage2_scope_review(tmp_path, monkeypatch, strict=True, pages=pages)
    assert len(decision['faculty_evidence']) == 2
    assert decision['years_listed'] == [2018]
    assert additions[0]['years_listed'] == [2018]
    assert [s['observed'] for s in additions[0]['sources']] == ['20180101']


def test_kaist_secondary_adjoint_rank_is_not_a_home_ladder_rank(monkeypatch):
    monkeypatch.setattr(C.S, 'DIR', Path(__file__).resolve().parents[1] / 'schools')
    monkeypatch.setattr(C.S, '_cache', {})
    pages = [('MAS', 'u', 's', '20260101', 'Jong Chul Ye Adjoint Professor')]
    evidence = C.faculty_evidence(pages, ['Jong Chul Ye'], C.not_ladder_titles('kaist'))
    assert evidence and evidence[0]['ladder'] is False


def test_unowned_homonyms_cannot_all_fold_into_a_same_named_census_person(tmp_path, monkeypatch):
    rows = [dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/1'),
            dict(name='Avery Kim', aliases=[], source='dblp_affiliation', dblp='https://dblp.org/pid/2')]
    stage2_scope_review(tmp_path, monkeypatch, candidates=rows,
        census=[dict(name='Avery Kim', aliases=[], dblp=[], is_pi=True)])
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert [r['decision'] for r in decisions] == ['pending_identity_collision'] * 2
    assert {r['source_id'] for r in decisions} == {'https://dblp.org/pid/1', 'https://dblp.org/pid/2'}


def test_a_unique_record_keeps_the_default_charter_census_name_policy(tmp_path, monkeypatch):
    decision, additions = stage2_scope_review(tmp_path, monkeypatch,
        census=[dict(name='Avery Kim', aliases=[], dblp=[], is_pi=True)])
    assert decision['decision'] == 'census_alias'
    assert additions == []


def test_literal_census_aliases_preserve_discovery_ids_until_source_specific_review(tmp_path, monkeypatch):
    name = '김예시 [source-id]'
    files = {
        'census-faculty.json': {'faculty': [dict(name=name, aliases=[], dblp=[], is_pi=True, sources=[])]},
        'census-overrides-school.json': {name: dict(aliases=['Avery Kim'])},
        'dblp-affiliated.json': {'persons': [dict(pid='https://dblp.org/pid/' + pid, names=['Avery Kim'],
            n_window=8, affiliations=[dict(text='Example University')], matched_by=['affiliation_note'])
            for pid in ['1', '2']]},
        'cs-related-candidates-openalex.json': [dict(author='https://openalex.org/A1', name='Avery Kim',
            names=['Avery Kim'], works=10, dblp_works=8, cs_share=.8, years=[2026])],
    }
    for filename, value in files.items():
        (tmp_path / filename).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None, **kw: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None, **kw: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {'departments': []})
    C.candidates('example')
    rows = json.loads((tmp_path / 'cs-related-candidates.json').read_text())
    assert len(rows) == 3
    assert {C.EA.source_selector(row) for row in rows} == {
        'https://dblp.org/pid/1', 'https://dblp.org/pid/2', 'https://openalex.org/A1'}
    assert json.loads((tmp_path / 'census-faculty.json').read_text()) == files['census-faculty.json']
