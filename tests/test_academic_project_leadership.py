"""Bounded original article semantics and actual native Stab regression probes."""
import copy
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path

import pytest

import academic_project_leadership as A
import cs_related_school as C
import census_build as B

WITNESS = json.loads((Path(__file__).parent / 'fixtures/tudarmstadt-academic-project-leadership/witness.json').read_text())


def entry():
    return copy.deepcopy(WITNESS['exact_entry'])


def test_actual_article_semantics_preserve_joint_other_point():
    source = entry()
    before = copy.deepcopy(source)
    assert A.validate_article(source, WITNESS['exact_bounded_article_text'],
                              WITNESS['exact_cover_text']) == source['academic_project_leadership']
    assert source == before
    assert source['appointment_rank'] == 'other' and source['kind'] == 'academic_project_leadership'
    assert source['academic_project_leadership']['joint'] is True


@pytest.mark.parametrize('change', ['name', 'co_leader', 'same_leader', 'project', 'unit',
    'research', 'role', 'neighbor_column', 'future_year', 'other_year', 'wrong_point',
    'rank_upgrade', 'ordinary_professor', 'own_group', 'sole_pi', 'unverified',
    'calendar', 'retrieval_year', 'bad_rectangle', 'whole_page', 'page', 'bad_cover'])
def test_same_article_semantics_cannot_borrow_other_claims(change):
    source = entry()
    proof = source['academic_project_leadership']
    article, cover = WITNESS['exact_bounded_article_text'], WITNESS['exact_cover_text']
    if change == 'name':
        article = article.replace('Christian Stab', 'Another Researcher')
    elif change == 'co_leader':
        article = article.replace('Johannes Daxenberger', 'Another Researcher')
    elif change == 'same_leader':
        proof['co_leader_as_printed'] = source['name']
    elif change == 'project':
        proof['project'] = 'Unrelated Project'
    elif change == 'unit':
        article = article.replace(A.UNIT, 'Finance Administration')
        proof['unit_quote'] = 'Finance Administration'
    elif change == 'research':
        article = article.replace(proof['research_quote'], 'The team organizes accounting meetings.')
        proof['research_quote'] = 'The team organizes accounting meetings.'
    elif change == 'role':
        article = article.replace(proof['joint_role_quote'], 'Dr. Christian Stab works with Dr. Johannes Daxenberger.')
        proof['joint_role_quote'] = 'Dr. Christian Stab works with Dr. Johannes Daxenberger.'
    elif change == 'neighbor_column':
        article = 'Professor Johannes Buchmann develops XMSS at TU Darmstadt.'
    elif change in ('future_year', 'other_year'):
        proof['year'] = '2027' if change == 'future_year' else '2019'
    elif change == 'wrong_point':
        source['dated_role_observation']['date'] = '2026'
    elif change == 'rank_upgrade':
        source['appointment_rank'] = 'research'
    elif change == 'ordinary_professor':
        source['ladder'] = True
    elif change == 'own_group':
        source['kind'] = 'own_group'
    elif change == 'sole_pi':
        proof['joint'] = False
    elif change == 'unverified':
        source['stage2_review'] = False
    elif change == 'calendar':
        source['years_listed'] = list(range(2018, 2027))
    elif change == 'retrieval_year':
        source['source_year'] = 2026
    elif change == 'bad_rectangle':
        proof['article_bounds_points'] = [920, 140, 640, 640]
    elif change == 'whole_page':
        proof['article_bounds_points'] = [0, 0, 1190, 790]
        source['pdf_x_bounds_points'] = [0, 1190]
        source['pdf_y_bounds_points'] = [0, 790]
    elif change == 'page':
        source['physical_page'] = 19
    elif change == 'bad_cover':
        cover = 'Fortschrittsbericht 2026'
    with pytest.raises(SystemExit, match='academic project leadership'):
        A.validate_article(source, article, cover)


@pytest.mark.parametrize('field', sorted(A.INTERVAL_FIELDS))
def test_project_point_never_supplies_employment_or_grant_interval(field):
    source = entry()
    source[field] = '2018'
    with pytest.raises(SystemExit):
        A.validate_article(source, WITNESS['exact_bounded_article_text'], WITNESS['exact_cover_text'])


def original_database():
    path = Path(WITNESS['original_pdf'])
    if not path.exists():
        pytest.skip('actual retained original PDF needs the NFS source bank')
    raw = path.read_bytes()
    source = entry()
    assert hashlib.sha256(raw).hexdigest() == source['sha256']
    connection = sqlite3.connect(':memory:')
    connection.execute('create table live(url text,sha256 text,status int,raw_zlib blob,fetched_at text)')
    connection.execute('create table captures(sha256 text,text text)')
    connection.execute('insert into live values(?,?,?,?,?)', (
        source['url'], source['sha256'], 200, zlib.compress(raw), source['observed']))
    return source, raw, connection


@pytest.mark.nfs
def test_actual_original_pdf_role_block_and_receipt():
    source, raw, connection = original_database()
    assert A.validate('tudarmstadt', source, connection) == source['academic_project_leadership']
    assert A.pdf_text(raw, 20, source['academic_project_leadership']['article_bounds_points']) == WITNESS['exact_bounded_article_text']


@pytest.mark.nfs
@pytest.mark.parametrize('change', ['hash', 'status', 'receipt', 'url', 'school', 'neighbor_page', 'neighbor_bounds'])
def test_actual_source_cannot_be_replaced_or_borrow_neighbor_article(change):
    source, raw, connection = original_database()
    key = 'tudarmstadt'
    if change == 'hash':
        connection.execute('update live set raw_zlib=?', (zlib.compress(raw + b'changed'),))
    elif change == 'status':
        connection.execute('update live set status=404')
    elif change == 'receipt':
        source['observed'] = '2017-01-01'
    elif change == 'url':
        source['url'] = 'https://another-university.example/report.pdf'
    elif change == 'school':
        key = 'another_school'
    elif change == 'neighbor_page':
        source['physical_page'] = source['academic_project_leadership']['physical_page'] = 19
    else:
        bounds = [120, 140, 610, 760]
        source['academic_project_leadership']['article_bounds_points'] = bounds
        source['pdf_x_bounds_points'] = [120, 610]
        source['pdf_y_bounds_points'] = [140, 760]
    with pytest.raises(SystemExit, match='academic project leadership'):
        A.validate(key, source, connection)


@pytest.mark.nfs
@pytest.mark.parametrize('with_basis', [True, False])
def test_native_actual_stab_regression_preserves_distinct_joint_project_basis(monkeypatch, tmp_path, with_basis):
    source, _, connection = original_database()
    pid = 'https://dblp.org/pid/15/8383'
    files = {'cs-related-candidates.json': [dict(name='Christian Stab', aliases=[], source='dblp_affiliation', dblp=pid)],
        'dblp-affiliated.json': {'persons': [dict(pid=pid, n_window=23, affiliations=[dict(text='Technische Universität Darmstadt')])]},
        'census-faculty.json': {'faculty': []}, 'cs-related-hand.json': [source],
        'pi-basis-evidence.json': [source] if with_basis else []}
    for name, value in files.items():
        (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: None)
    hand = C.hand_evidence('tudarmstadt')['christian stab'][0]
    assert C._group_role_match(hand, source)
    for field in ['academic_project_leadership', 'dated_role_observation', 'physical_page',
                  'pdf_x_bounds_points', 'pdf_y_bounds_points', 'url', 'sha256', 'quote', 'observed']:
        crossed = copy.deepcopy(hand)
        crossed.pop(field)
        assert not C._group_role_match(crossed, source), field
    C.review('tudarmstadt')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    additions = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if with_basis:
        assert additions[0]['rank'] == 'other'
        basis = additions[0]['pi_basis']
        assert basis['kind'] == 'academic_project_leadership' and basis['role'] == A.ROLE
        assert 'joint academic-project leadership' in decision['reason']
        assert 'own-group' not in decision['reason']
        assert basis['academic_project_leadership'] == source['academic_project_leadership']
        assert basis['dated_role_observation']['date'] == '2018'
        assert additions[0]['lab_units'] == []
        assert additions[0]['years_listed'] == [2018]  # only the explicit dated point's year
        assert not any(k in basis for k in ('source_asserted_grant_period', 'historical_appointment'))
    else:
        assert additions == []


def test_native_census_cannot_admit_new_project_kind_without_source_check(monkeypatch, tmp_path):
    (tmp_path / 'rows.json').write_text('[{}]')
    source = entry()
    source['stage2_review'] = False
    monkeypatch.setattr(B.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(B.S, 'get', lambda key: {'departments': [], 'affiliated_units': []})
    monkeypatch.setattr(B.SIG, 'partition', lambda *args: ([{}], [], {}))
    monkeypatch.setattr(B, 'read', lambda path, default=None: [source] if path.name == 'pi-basis-evidence.json'
                        else [{}] if path.name == 'rows.json' else default)
    with pytest.raises(ValueError, match='source-checked stage-2 review'):
        B.main('tudarmstadt')


@pytest.mark.nfs
def test_native_census_flag_does_not_bypass_actual_project_proof(monkeypatch, tmp_path):
    source, _, connection = original_database()
    source['academic_project_leadership']['joint'] = False
    (tmp_path / 'rows.json').write_text('[{}]')
    (tmp_path / 'pi-basis-evidence.json').write_text(json.dumps([source]))
    monkeypatch.setattr(B.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(B.S, 'get', lambda key: {'departments': [], 'affiliated_units': []})
    monkeypatch.setattr(B.SIG, 'partition', lambda *args: ([{}], [], {}))
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    with pytest.raises(SystemExit, match='academic project leadership'):
        B.main('tudarmstadt')


def co_leader_entry():
    source = entry()
    source.update(name='Johannes Daxenberger', pi='Johannes Daxenberger', quote='Johannes Daxenberger')
    proof = source['academic_project_leadership']
    proof['person_as_printed'], proof['co_leader_as_printed'] = 'Johannes Daxenberger', 'Christian Stab'
    return source


def test_same_joint_sentence_binds_both_named_leaders_without_role_rewrite():
    source = co_leader_entry()
    assert A.validate_article(source, WITNESS['exact_bounded_article_text'],
                              WITNESS['exact_cover_text']) == source['academic_project_leadership']
    assert source['appointment_rank'] == 'other' and source['role'] == A.ROLE
    assert source['academic_project_leadership']['joint_role_quote'] == entry()['academic_project_leadership']['joint_role_quote']


@pytest.mark.parametrize('change', ['photo_only', 'wrong_counterpart', 'wrong_subject', 'wrong_quote', 'non_joint'])
def test_symmetry_cannot_admit_an_unnamed_leader_or_photo_only_participant(change):
    source = co_leader_entry()
    proof = source['academic_project_leadership']
    if change == 'photo_only':
        source.update(name='Tristan Miller', pi='Tristan Miller', quote='Tristan Miller')
        proof['person_as_printed'] = 'Tristan Miller'
    elif change == 'wrong_counterpart':
        proof['co_leader_as_printed'] = 'Johannes Buchmann'
    elif change == 'wrong_subject':
        source.update(name='Christian Stab', pi='Christian Stab')
    elif change == 'wrong_quote':
        source['quote'] = 'Dr. Christian Stab,'
    else:
        proof['joint'] = False
    with pytest.raises(SystemExit, match='academic project leadership'):
        A.validate_article(source, WITNESS['exact_bounded_article_text'], WITNESS['exact_cover_text'])


@pytest.mark.nfs
def test_actual_co_leader_original_and_native_PI_source_match(monkeypatch):
    _, _, connection = original_database()
    source = co_leader_entry()
    assert A.validate('tudarmstadt', source, connection) == source['academic_project_leadership']
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C, 'read', lambda path, default=None: [source] if path.name == 'pi-basis-evidence.json' else default)
    basis = C.reviewed_pi_basis('tudarmstadt')['johannes daxenberger'][0]
    faculty = C.hand_evidence('tudarmstadt', connection, entries=[source])['johannes daxenberger'][0]
    assert C._group_role_match(faculty, basis)
    assert faculty['appointment_rank'] == 'other'


@pytest.mark.nfs
def test_actual_co_leader_source_only_native_classification_uses_project_methods(monkeypatch, tmp_path):
    _, _, connection = original_database()
    source = co_leader_entry()
    # A source-only discovery uses the actual computational project's methods;
    # it borrows no Stab publication count or bibliographic identity.
    cfg = copy.deepcopy(C.S.get('tudarmstadt'))
    cfg.setdefault('cs_related', {})['object_method_accepts'] = {
        source['name']: 'Joint leadership of ArgumenText: neural argument detection algorithms in the actual2018 report article.'}
    files = {'cs-related-candidates.json': [dict(name=source['name'], aliases=[],
        source='official_profile_ladder', unit=source['unit'], source_url=source['url'], source_sha256=source['sha256'])],
        'dblp-affiliated.json': {'persons': []}, 'census-faculty.json': {'faculty': []},
        'cs-related-hand.json': [source], 'pi-basis-evidence.json': [source]}
    for name, value in files.items():
        (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C.S, 'get', lambda key: cfg)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: None)
    C.review('tudarmstadt')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    addition = json.loads((tmp_path / 'census-additions.json').read_text())[0]
    assert decision['decision'] == 'accepted' and decision['cs_basis']['dblp'] == []
    assert addition['dblp'] == [] and addition['rank'] == 'other' and addition['lab_units'] == []
    assert addition['pi_basis']['kind'] == 'academic_project_leadership'
    assert addition['pi_basis']['academic_project_leadership']['person_as_printed'] == source['name']
