import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import ucsb_research_directorship_point as U


@pytest.fixture(params=list(U.CASES))
def fixture(request, monkeypatch):
    name = request.param
    case = copy.deepcopy(U.CASES[name])
    if name == 'Scott T Grafton':
        html = '<body>' + case['quote'] + case['research'] + ' UCSB, Santa Barbara CA</body>'
        qualified = '<h1>Scott Grafton</h1><h2>Distinguished Recall Professor</h2>'
    else:
        html = ('<h1>Matthew Jones</h1><p>' + case['quote'] + ' at <a href="http://www.nceas.ucsb.edu">NCEAS</a>.</p>'
            + '<p>' + case['research'] + '</p><p>scientific workflow systems and open-source scientific workflow system</p>'
            + '<a href="http://orcid.org/' + case['oid'] + '">ORCID</a> jones@nceas.ucsb.edu')
        qualified = None
    public = json.dumps(dict(displayName=name, website=dict(websites=[dict(source=case['oid'], sourceName=name,
        visibility=dict(visibility='PUBLIC'), url=dict(value=case['original']['url']))])))
    docs = [(case['public'], public), (case['original'], html)]
    if qualified is not None:
        docs.append((case['qualification'], qualified))
    connection = sqlite3.connect(':memory:')
    connection.execute('create table live(url text,status int,raw_zlib blob,sha256 text,fetched_at text)')
    for receipt, text in docs:
        raw = text.encode()
        receipt['sha256'] = hashlib.sha256(raw).hexdigest()
        connection.execute('insert into live values(?,200,?,?,?)', (receipt['url'], zlib.compress(raw), receipt['sha256'], receipt['observed']))
    monkeypatch.setattr(U, 'CASES', {name: case})
    entry = dict(name=name, unit='ucsb', role=case['role'], quote=case['quote'], **case['original'],
        ladder=False, appointment_rank='other', source_role_observation_point='2026')
    proof = dict(format=U.FORMAT, group=case['group'], point=copy.deepcopy(U.POINT), academic_qualification=case['qualification'],
        ownership=dict(format='orcid_self_public_literal_site_v1', source_orcid=case['oid'], source_name=name,
            public_record=case['public'], website_index=0, links=[]))
    yield entry, proof, connection
    connection.close()


@pytest.mark.parametrize('lab_units', [None, []])
def test_one_actual_qualified_current_responsibility_point(fixture, lab_units):
    entry, proof, connection = fixture
    entry['lab_units'] = lab_units
    assert U.validate('ucsb', entry, connection, proof) == proof
    basis = dict(entry, pi=entry['name'], kind=U.KIND, stage2_review=True)
    assert U.validate('ucsb', basis, connection, proof) == proof


@pytest.mark.parametrize('patch', [
    dict(name='Unlinked same-name colleague'), dict(unit='other-campus'), dict(role='Professor'),
    dict(ladder=True), dict(appointment_rank='ladder'), dict(appointment_rank='teaching'),
    dict(source_role_observation_point='1996'), dict(source_role_observation_point='2006'),
    dict(source_role_observation_point='2025'), dict(periods=[]), dict(source_year=2026),
    dict(years_listed=[2026]), dict(start_date='1996'), dict(dated_role_observation={}),
    dict(structured_role_observation={}), dict(qualified_academic_professorship={}),
    dict(current_project_evidence={}), dict(appointment_overlap_supported_years=[2026]),
    dict(pi='Colleague', kind=U.KIND, stage2_review=True),
    dict(pi='wrong', kind='own_group', stage2_review=True), dict(sha256='0' * 64),
    dict(lab_units=['invented-lab']),
])
def test_reject_rank_upgrade_interval_other_subject_or_date_loan(fixture, patch):
    entry, proof, connection = fixture
    with pytest.raises(SystemExit):
        U.validate('ucsb', dict(entry, **patch), connection, proof)


@pytest.mark.parametrize('part', ['point', 'ownership', 'qualification', 'group', 'source-body', 'self-source', 'wrong-school'])
def test_reject_neighbor_or_unowned_source_and_receipt_changes(fixture, part):
    entry, proof, connection = fixture
    proof = copy.deepcopy(proof)
    if part == 'point':
        proof['point']['date'] = '2006'
    elif part == 'ownership':
        proof['ownership']['source_name'] = 'Adjacent Colleague'
    elif part == 'qualification':
        proof['academic_qualification'] = {'url': 'https://foreign.invalid/colleague'}
    elif part == 'group':
        proof['group'] = 'Administrative Services'
    elif part == 'source-body':
        connection.execute('update live set raw_zlib=? where url=?', (zlib.compress(b'<h1>Adjacent Colleague</h1>'), entry['url']))
    elif part == 'self-source':
        connection.execute('delete from live where url=?', (proof['ownership']['public_record']['url'],))
    with pytest.raises(SystemExit):
        U.validate('other' if part == 'wrong-school' else 'ucsb', entry, connection, proof)
