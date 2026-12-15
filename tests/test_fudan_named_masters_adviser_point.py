"""An explicit academic master's-adviser role is not a named student or PhD claim."""
import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C
import fudan_named_masters_adviser_point as F


@pytest.fixture
def example(monkeypatch):
    text = (F.SOURCE_NAME + ' ' + F.QUOTE + ' 复旦大学 ' + F.UNIT_NAME + ' '
            + F.ROLE_START_CONTEXT + ' 社会计算，社交网络，恶意用户发现，深度学习 '
            + 'Detecting Malicious Accounts in Online Developer Communities Using Deep Learning')
    raw = ('<h1>' + F.SOURCE_NAME + '</h1><main>' + text + '</main>').encode()
    receipt = dict(F.SOURCE, sha256=hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(F, 'SOURCE', receipt)
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status int,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,200,?,?,?)',
               (receipt['url'], receipt['sha256'], zlib.compress(raw), receipt['observed']))
    proof = dict(format=F.FORMAT, source_name=F.SOURCE_NAME, qualified_role=F.ROLE,
                 advising_role=F.ADVISER, unit_name=F.UNIT_NAME, point=copy.deepcopy(F.POINT),
                 research_role_start_context=F.ROLE_START_CONTEXT)
    entry = dict(name=F.NAME, unit='IICS', role=F.ROLE, quote=F.QUOTE, **receipt,
                 ladder=False, appointment_rank='research', source_role_observation_point='2026',
                 academic_research_responsibility=proof)
    yield entry, proof, db
    db.close()


def test_actual_adviser_responsibility_keeps_research_rank_and_separate2022_context(example, monkeypatch, tmp_path):
    entry, proof, db = example
    before = copy.deepcopy(entry)
    assert A.validate('fudan', entry, db) == proof
    hand = C.hand_evidence('fudan', c=db, entries=[entry])['qingyuan gong'][0]
    assert hand['appointment_rank'] == 'research' and hand['ladder'] is False
    assert C.faculty_observed(hand) == F.SOURCE['observed']
    assert entry == before
    basis = dict(entry, pi=F.NAME, kind=F.KIND, stage2_review=True)
    p = tmp_path / 'pi-basis-evidence.json'
    p.write_text(json.dumps([basis]))
    monkeypatch.setattr(C.P, 'data', lambda *args: p)
    monkeypatch.setattr(C.W, 'con', lambda *args: db)
    assert C.reviewed_pi_basis('fudan')['qingyuan gong'] == [basis]
    assert C._group_role_match(hand, basis)
    assert 'research_student_supervision' not in basis
    assert not any(k in basis for k in ('start', 'end', 'periods', 'years_listed'))


@pytest.mark.parametrize('patch', [
    dict(name='Unlinked colleague'), dict(unit='SME'), dict(role='Professor'),
    dict(role='博士生导师'), dict(ladder=True), dict(appointment_rank='ladder'),
    dict(appointment_rank='teaching'), dict(source_role_observation_point='2022'),
    dict(source_role_observation_point='2021'), dict(sha256='0' * 64),
    dict(observed='2026-12-12T17:21:20'), dict(lab_units=['invented-lab']),
    dict(pi='Adjacent Colleague', kind=F.KIND, stage2_review=True),
    dict(pi=F.NAME, kind='advises_phd', stage2_review=True),
    dict(pi=F.NAME, kind='own_group', stage2_review=True),
    dict(pi=F.NAME, kind=F.KIND, stage2_review=False),
    dict(research_student_supervision=[dict(name='Invented Student')]),
    dict(project_identifier='invented-award'), dict(source_year=2026),
    dict(years_listed=[2022, 2026]), dict(json_pointer='/adjacent-person'),
])
def test_rejects_rank_degree_student_group_and_role_date_loans(example, patch):
    entry, proof, db = example
    with pytest.raises(SystemExit):
        F.validate('fudan', dict(entry, **patch), db, proof)


@pytest.mark.parametrize('field', sorted(F.INTERVAL_FIELDS))
def test_rejects_every_employment_interval_field(example, field):
    entry, proof, db = example
    with pytest.raises(SystemExit):
        F.validate('fudan', dict(entry, **{field: '2022'}), db, proof)


@pytest.mark.parametrize('part', ['school', 'adviser', 'point', 'name', 'role-start', 'raw', 'status'])
def test_rejects_wrong_source_and_unprinted_qualifications(example, part):
    entry, proof, db = example
    changed = copy.deepcopy(proof)
    if part == 'adviser':
        changed['advising_role'] = '博士生导师'
    elif part == 'point':
        changed['point']['date'] = '2022'
    elif part == 'name':
        changed['source_name'] = 'Adjacent Colleague'
    elif part == 'role-start':
        changed['research_role_start_context'] = '2022年起指导硕士生'
    elif part == 'raw':
        db.execute('update live set raw_zlib=?', (zlib.compress(b'<h1>Adjacent Colleague</h1>'),))
    elif part == 'status':
        db.execute('update live set status=403')
    with pytest.raises(SystemExit):
        F.validate('duke' if part == 'school' else 'fudan', entry, db, changed)
