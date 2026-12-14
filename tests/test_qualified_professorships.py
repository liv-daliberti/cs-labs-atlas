"""Real byte-bound TU academic sources plus bounded malformed witness guards."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import zlib

import pytest

import cs_related_school as C
import qualified_professorships as Q

FIXTURES = Path(__file__).parent / 'fixtures/tudarmstadt-qualified-professorship'


@pytest.fixture
def originals():
    proof = json.loads((FIXTURES / 'witness.json').read_text())
    db = sqlite3.connect(':memory:')
    db.execute('create table live(url text, sha256 text, status integer, raw_zlib blob)')
    db.execute('create table captures(sha256 text, text text)')
    for key in ('profile', 'academic_group'):
        source = proof[key]
        raw = (FIXTURES / source['file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source['sha256']
        db.execute('insert into live values(?,?,200,?)', (source['url'], source['sha256'], zlib.compress(raw)))
    yield proof, db
    db.close()


def entry(proof, *, pi=False):
    source = proof['academic_group' if pi else 'profile']
    result = dict(name=proof['name'], unit='ETIT', appointment_rank='other', ladder=False,
                  role='Kooperationsprofessorin', observed='2026-12-14T05:10:54',
                  url=source['url'], sha256=source['sha256'],
                  quote=source['research_group_quote' if pi else 'role_quote'],
                  qualified_academic_professorship=proof)
    if pi:
        result.update(pi=proof['name'], kind='own_group', stage2_review=True)
    return result


def test_actual_qualified_role_and_independent_academic_group(originals, monkeypatch):
    proof, db = originals
    role, basis = entry(proof), entry(proof, pi=True)
    assert Q.validate('tudarmstadt', role, db) == proof
    assert Q.validate('tudarmstadt', basis, db) == proof
    observed = C.hand_evidence('tudarmstadt', c=db, entries=[role])
    actual = next(iter(observed.values()))[0]
    assert actual['appointment_rank'] == 'other' and actual['ladder'] is False
    assert actual['qualified_academic_professorship'] == proof
    monkeypatch.setattr(C, 'read', lambda path, default: [basis])
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    verified = C.reviewed_pi_basis('tudarmstadt')
    assert next(iter(verified.values())) == [basis]
    assert 'other' not in C.NONLADDER_PI_RANKS


@pytest.mark.parametrize('change', [
    lambda p: p.update(name='Another Person'),
    lambda p: p.update(name=None),
    lambda p: p.update(source_unit='unknown'),
    lambda p: p.update(format='generic_professor'),
    lambda p: p['profile'].update(qualified_title='Professor'),
    lambda p: p['profile'].update(role_quote='Leiterin des Simulationsteams'),
    lambda p: p['profile'].update(url='https://www.example.com/person'),
    lambda p: p['profile'].update(url='https://www.etit.tu-darmstadt.de:bad/person'),
    lambda p: p['academic_group'].update(unit_name='Another Academic Unit'),
    lambda p: p['academic_group'].update(unit_name='unknown'),
    lambda p: p['academic_group'].update(url='https://www.temf.tu-darmstadt.de/another-unit'),
    lambda p: p['academic_group'].update(academic_role_quote='leading the ME/EMC simulation team at Robert Bosch GmbH'),
    lambda p: p['academic_group'].update(research_group_quote='Our industry team advances engineering.'),
])
def test_rejects_malformed_cross_person_cross_unit_and_industry_only(originals, change):
    proof, db = originals
    changed = copy.deepcopy(proof)
    change(changed)
    with pytest.raises(SystemExit, match='qualified academic professorship'):
        Q.validate('tudarmstadt', entry(changed), db)


def test_exact_original_status_and_hash_required(originals):
    proof, db = originals
    db.execute('update live set status=403 where url=?', (proof['profile']['url'],))
    with pytest.raises(SystemExit, match='successful original'):
        Q.validate('tudarmstadt', entry(proof), db)
    db.execute('update live set status=200, raw_zlib=? where url=?',
               (zlib.compress(b'<h1>Unrelated original</h1>'), proof['profile']['url']))
    with pytest.raises(SystemExit, match='raw source hash differs'):
        Q.validate('tudarmstadt', entry(proof), db)


@pytest.mark.parametrize('field,value', [('appointment_rank', 'research'), ('ladder', True),
                                       ('unit', 'unknown'), ('role', 'Professor'), ('historical_appointment', {'start': '2025', 'end': '2026'})])
def test_retains_qualification_and_has_no_date_or_home_inference(originals, field, value):
    proof, db = originals
    value_entry = entry(proof)
    value_entry[field] = value
    with pytest.raises(SystemExit, match='qualified academic professorship'):
        Q.validate('tudarmstadt', value_entry, db)


def test_generic_other_and_missing_independent_basis_remain_rejected(originals, monkeypatch):
    proof, db = originals
    basis = entry(proof, pi=True)
    basis.pop('qualified_academic_professorship')
    monkeypatch.setattr(C, 'read', lambda path, default: [basis])
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    with pytest.raises(SystemExit, match='original non-ladder appointment_rank'):
        C.reviewed_pi_basis('tudarmstadt')
    wrong_basis = entry(proof, pi=True)
    wrong_basis['kind'] = 'advises_phd'
    monkeypatch.setattr(C, 'read', lambda path, default: [wrong_basis])
    with pytest.raises(SystemExit):
        C.reviewed_pi_basis('tudarmstadt')
    # A validated role witness does not itself manufacture any PI-basis record.
    assert Q.validate('tudarmstadt', entry(proof), db)
    monkeypatch.setattr(C, 'read', lambda path, default: [])
    assert C.reviewed_pi_basis('tudarmstadt') == {}


def test_group_basis_cannot_borrow_an_unqualified_other_role(originals):
    proof, db = originals
    basis = entry(proof, pi=True)
    qualified = entry(proof)
    assert C._group_role_match(qualified, basis)
    unqualified = dict(qualified)
    unqualified.pop('qualified_academic_professorship')
    assert not C._group_role_match(unqualified, basis)
    crossed = copy.deepcopy(qualified)
    crossed['qualified_academic_professorship']['name'] = 'Another Person'
    assert not C._group_role_match(crossed, basis)
    assert C._group_role_match(dict(unit='INF', ladder=False, appointment_rank='research'),
                               dict(unit='INF', appointment_rank='research'))


@pytest.mark.parametrize('field', ['historical_appointment', 'dated_role_observation',
                                   'dated_listing', 'dated_roster', 'structured_role_observation'])
def test_current_only_witness_rejects_all_date_encoding_types(originals, field):
    proof, db = originals
    role = entry(proof)
    role[field] = {}
    with pytest.raises(SystemExit, match='no inferred dates'):
        Q.validate('tudarmstadt', role, db)
