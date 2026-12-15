import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C
import cuhksz_joint_lab_point as J


def example(monkeypatch):
    public = dict(displayName=J.NAME, names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Man-On'), familyName=dict(value='PUN')),
        biography=dict(visibility=dict(visibility='PUBLIC'), biography=dict(value=J.QUOTE)))
    record = dict(source=J.OID, sourceName=J.NAME, visibility=dict(visibility='PUBLIC'),
        affiliationType=dict(value='employment'), affiliationName=dict(value='Chinese University of Hong Kong, Shenzhen'),
        departmentName=dict(value='School of Science and Engineering'), roleTitle=dict(value='Associate Professor'),
        startDate=dict(year='2015', month='08', day='11'), endDate=dict(year='', month='', day=''))
    emp = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)]))
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for suffix, document, at, constant in [('public-record', public, J.PUBLIC_AT, 'PUBLIC_SHA'),
                                          ('affiliationGroups', emp, J.EMP_AT, 'EMP_SHA')]:
        raw = json.dumps(document).encode()
        sha = hashlib.sha256(raw).hexdigest()
        monkeypatch.setattr(J, constant, sha)
        db.execute('insert into live values(?,?,?,?,?)',
                   (f'https://orcid.org/{J.OID}/{suffix}.json', 200, sha, zlib.compress(raw), at))
    entry = dict(name=J.NAME, unit='cuhksz', url=f'https://orcid.org/{J.OID}/public-record.json',
        sha256=J.PUBLIC_SHA, observed=J.PUBLIC_AT, quote=J.QUOTE, role='Director of a joint research laboratory',
        ladder=False, appointment_rank='other', json_pointer='/biography/biography/value',
        source_role_observation_point='2026', academic_research_responsibility=dict(format=J.FORMAT,
            source_orcid=J.OID, source_name=J.NAME, lab_name=J.LAB, leadership_quote=J.QUOTE,
            employment_context=dict(original=dict(url=f'https://orcid.org/{J.OID}/affiliationGroups.json',
                sha256=J.EMP_SHA, observed=J.EMP_AT), record_pointer=J.POINTER), point=copy.deepcopy(J.POINT)))
    return entry, db


def test_current_joint_director_preserves_other_and_never_borrows2015_or2022(monkeypatch, tmp_path):
    entry, db = example(monkeypatch)
    before = copy.deepcopy(entry)
    proof = A.validate('cuhksz', entry, db)
    assert proof == entry[A.PROOF] and entry == before
    checked = C.hand_evidence('cuhksz', db, entries=[entry])['man on pun'][0]
    assert checked['appointment_rank'] == 'other' and checked['ladder'] is False
    assert checked['source_role_observation_point'] == '2026'
    basis = dict(entry, pi=J.NAME, kind=J.KIND, stage2_review=True)
    assert C._group_role_match(checked, basis)
    path = tmp_path / 'pi-basis-evidence.json'
    path.write_text(json.dumps([basis]))
    monkeypatch.setattr(C.P, 'data', lambda *args: path)
    monkeypatch.setattr(C.W, 'con', lambda *args: db)
    assert C.reviewed_pi_basis('cuhksz')['man on pun'] == [basis]


@pytest.mark.parametrize('with_basis', [True, False])
def test_native_review_requires_scoped_research_responsibility_and_keeps_other(monkeypatch, tmp_path, with_basis):
    entry, db = example(monkeypatch)
    basis = dict(entry, pi=J.NAME, kind=J.KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/fixture/manon'
    files = {'cs-related-candidates.json': [dict(name=J.NAME, aliases=[], source='dblp_affiliation', dblp=pid)],
        'dblp-affiliated.json': dict(persons=[dict(pid=pid, n_window=10, affiliations=[])]),
        'census-faculty.json': dict(faculty=[]), 'cs-related-hand.json': [entry],
        'pi-basis-evidence.json': [basis] if with_basis else []}
    for name, value in files.items(): (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: None)
    C.review('cuhksz')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    cards = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if with_basis:
        assert cards[0]['rank'] == 'other' and cards[0]['is_pi']
        assert cards[0]['pi_basis'][A.PROOF] == entry[A.PROOF]
        assert cards[0]['pi_basis']['source_role_observation_point'] == '2026'
        assert not any(k in cards[0]['pi_basis'] for k in ('historical_appointment', 'start', 'end'))
    else:
        assert cards == []


@pytest.mark.parametrize('change', ['name', 'account', 'school', 'unit', 'ordinary', 'research',
    'professor', 'quote', 'lab', 'source', 'retrieved', 'pointer', 'EMPpointer', 'EMPsource',
    '2015', '2022', 'date_quote', 'kind', 'PIactor', 'own_group', 'unreviewed', 'extra'])
def test_rejects_actor_rank_host_source_and_establishment_year_loans(monkeypatch, change):
    entry, db = example(monkeypatch)
    proof = entry[A.PROOF]
    key = 'cuhksz'
    if change == 'name': entry['name'] = proof['source_name'] = 'Another Person'
    elif change == 'account': proof['source_orcid'] = '0000-0001-1111-1111'
    elif change == 'school': key = 'cuhk'
    elif change == 'unit': entry['unit'] = 'ECE'
    elif change == 'ordinary': entry.update(ladder=True, appointment_rank='ladder')
    elif change == 'research': entry['appointment_rank'] = 'research'
    elif change == 'professor': entry['role'] = 'Associate Professor'
    elif change == 'quote': entry['quote'] = proof['leadership_quote'] = 'Director at AIRS'
    elif change == 'lab': proof['lab_name'] = 'AIRS Research Centre'
    elif change == 'source': entry['sha256'] = 'a' * 64
    elif change == 'retrieved': entry['observed'] = '2025-12-14T23:24:05'
    elif change == 'pointer': entry['json_pointer'] = '/names'
    elif change == 'EMPpointer': proof['employment_context']['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'EMPsource': proof['employment_context']['original']['sha256'] = 'b' * 64
    elif change in ('2015', '2022'): entry['source_role_observation_point'] = proof['point']['date'] = change
    elif change == 'date_quote': proof['point']['date_quote'] = '2022'
    elif change == 'kind': proof['point']['kind'] = 'explicit_role_start'
    elif change == 'PIactor': entry.update(pi='Another Person', kind=J.KIND, stage2_review=True)
    elif change == 'own_group': entry.update(pi=J.NAME, kind='own_group', stage2_review=True)
    elif change == 'unreviewed': entry.update(pi=J.NAME, kind=J.KIND, stage2_review=False)
    else: proof['sole_owner'] = True
    with pytest.raises(SystemExit): A.validate(key, entry, db)


@pytest.mark.parametrize('field', sorted(J.INTERVAL_FIELDS) + ['structured_role_observation',
    'dated_role_observation', 'research_group_leadership', 'source_year', 'years_listed'])
def test_rejects_interval_calendar_and_competing_proofs(monkeypatch, field):
    entry, db = example(monkeypatch)
    entry[field] = [2022] if field == 'years_listed' else '2022'
    with pytest.raises(SystemExit): A.validate('cuhksz', entry, db)


@pytest.mark.parametrize('change', ['private_name', 'private_BIO', 'different_subject', 'foreign_lab',
    'historical_director', 'EMPactor', 'EMPtitle', 'EMPschool', 'bytes'])
def test_original_semantics_are_rechecked_even_with_matching_source_receipts(monkeypatch, change):
    entry, db = example(monkeypatch)
    is_emp = change.startswith('EMP')
    url = f'https://orcid.org/{J.OID}/' + ('affiliationGroups.json' if is_emp else 'public-record.json')
    raw = zlib.decompress(db.execute('select raw_zlib from live where url=?', (url,)).fetchone()[0])
    doc = json.loads(raw)
    if change == 'private_name': doc['names']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'private_BIO': doc['biography']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'different_subject': doc['names']['givenNames']['value'] = 'Another'
    elif change == 'foreign_lab': doc['biography']['biography']['value'] = J.QUOTE.replace('CUHK(SZ)', 'AIRS')
    elif change == 'historical_director': doc['biography']['biography']['value'] = J.QUOTE.replace('He is', 'He was')
    elif change == 'EMPactor': doc['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['source'] = 'another'
    elif change == 'EMPtitle': doc['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['roleTitle']['value'] = 'Student'
    elif change == 'EMPschool': doc['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['affiliationName']['value'] = 'AIRS'
    else:
        db.execute('update live set raw_zlib=?where url=?', (zlib.compress(b'{}'), url))
        with pytest.raises(SystemExit): A.validate('cuhksz', entry, db)
        return
    raw = json.dumps(doc).encode()
    sha = hashlib.sha256(raw).hexdigest()
    db.execute('update live set raw_zlib=?,sha256=?where url=?', (zlib.compress(raw), sha, url))
    monkeypatch.setattr(J, 'EMP_SHA' if is_emp else 'PUBLIC_SHA', sha)
    if is_emp: entry[A.PROOF]['employment_context']['original']['sha256'] = sha
    else: entry['sha256'] = sha
    with pytest.raises(SystemExit): A.validate('cuhksz', entry, db)
