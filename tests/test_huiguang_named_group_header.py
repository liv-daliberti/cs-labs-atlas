import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C


def example(monkeypatch):
    oid = '0000-0002-0684-1711'
    public = dict(displayName='Huiguang He', names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Huiguang'), familyName=dict(value='He')),
        website=dict(websites=[dict(source=oid, sourceName='Huiguang He',
            visibility=dict(visibility='PUBLIC'), url=dict(value='http://nica.net.cn'))]))
    job = dict(source=oid, sourceName='Huiguang He', visibility=dict(visibility='PUBLIC'),
        affiliationType=dict(value='employment'), affiliationName=dict(value='Institute of Automation'),
        departmentName=dict(value=None), roleTitle=dict(value=None), city=dict(value='Beijing'),
        country=dict(value='CN'), disambiguationSource=dict(value='ROR'),
        disambiguatedAffiliationSourceId=dict(value='https://ror.org/022c3hy66'),
        startDate=dict(year='', month='', day=''), endDate=dict(year='', month='', day=''))
    emp = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=job)]))
    body = ('<div id="header"><div id="logo"><h3>' + A.NAMED_GROUP_QUOTE
        + '</h3><p>' + A.NAMED_GROUP_LEADERSHIP_QUOTE + '</p></div>'
        '<a href="http://www.ia.cas.cn">CASIA</a>'
        '<a href="http://nica.net.cn/people#staff">Research Staff</a>'
        '<a href="http://nica.net.cn/people#student">Graduate Students</a>'
        '<a href="http://nica.net.cn/achievements?cat=publication">Publications</a></div>'
        '<p>Copyright2014, seminar2025.</p>')
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for url, raw, at, constant in [
        ('http://nica.net.cn', body.encode(), '2026-12-15T08:03:45', 'NAMED_GROUP_HEADER_SHA'),
        (f'https://orcid.org/{oid}/public-record.json', json.dumps(public).encode(),
         '2026-12-15T08:03:39', 'NAMED_GROUP_PUBLIC_SHA'),
        (f'https://orcid.org/{oid}/affiliationGroups.json', json.dumps(emp).encode(),
         '2026-12-15T08:03:48', 'NAMED_GROUP_EMP_SHA')]:
        digest = hashlib.sha256(raw).hexdigest()
        monkeypatch.setattr(A, constant, digest)
        db.execute('insert into live values(?,?,?,?,?)', (url, 200, digest, zlib.compress(raw), at))
    entry = dict(name='Huiguang He', unit='CASIA', role='Dr.',
        quote=A.NAMED_GROUP_QUOTE + ' ' + A.NAMED_GROUP_LEADERSHIP_QUOTE + ' CASIA',
        url='http://nica.net.cn', sha256=A.NAMED_GROUP_HEADER_SHA, observed='2026-12-15T08:03:45',
        ladder=False, appointment_rank='other', source_role_observation_point='2026',
        academic_research_responsibility=dict(format=A.NAMED_GROUP_HEADER, source_name='Huiguang He',
            ownership=dict(format='orcid_self_public_literal_site_v1', source_orcid=oid,
                source_name='Huiguang He', public_record=dict(url=f'https://orcid.org/{oid}/public-record.json',
                    sha256=A.NAMED_GROUP_PUBLIC_SHA, observed='2026-12-15T08:03:39'), website_index=0, links=[]),
            group_selector='#header #logo > h3', group_quote=A.NAMED_GROUP_QUOTE,
            leadership_selector='#header #logo > p', leadership_quote=A.NAMED_GROUP_LEADERSHIP_QUOTE,
            school_context=dict(original=dict(url=f'https://orcid.org/{oid}/affiliationGroups.json',
                sha256=A.NAMED_GROUP_EMP_SHA, observed='2026-12-15T08:03:48'),
                record_pointer='/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'),
            point=dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')))
    return entry, public, emp, body, db


def test_named_academic_group_not_doctorate_alone_is_qualified(monkeypatch):
    entry, _, _, _, db = example(monkeypatch)
    before = copy.deepcopy(entry)
    proof = A.validate('cas', entry, db)
    assert entry == before and proof == entry[A.PROOF]
    checked = C.hand_evidence('cas', db, entries=[entry])['huiguang he'][0]
    assert checked['appointment_rank'] == 'other' and checked['ladder'] is False
    assert checked[A.PROOF] == proof and checked['source_role_observation_point'] == '2026'
    basis = dict(entry, pi='Huiguang He', kind=A.GROUP_KIND, stage2_review=True)
    assert C._group_role_match(checked, basis)


@pytest.mark.parametrize('change', ['name', 'partial', 'account', 'school', 'unit', 'ordinary', 'research_rank',
    'professor', 'role_quote', 'group_quote', 'group_selector', 'lead_selector', 'school_pointer',
    'point2014', 'point2025', 'historical_kind', 'date_quote', 'PIactor', 'own_group', 'unreviewed', 'extra'])
def test_header_proof_cannot_invent_rank_actor_school_or_dates(monkeypatch, change):
    entry, _, _, _, db = example(monkeypatch)
    proof = entry[A.PROOF]
    key = 'cas'
    if change == 'name': entry['name'] = proof['source_name'] = 'Another Person'
    elif change == 'partial': entry['name'] = proof['source_name'] = 'Huiguang'
    elif change == 'account': proof['ownership']['source_orcid'] = '0000-0001-1111-1111'
    elif change == 'school': key = 'hust'
    elif change == 'unit': entry['unit'] = 'ICT'
    elif change == 'ordinary': entry.update(ladder=True, appointment_rank='ladder')
    elif change == 'research_rank': entry['appointment_rank'] = 'research'
    elif change == 'professor': entry['role'] = 'Professor'
    elif change == 'role_quote': proof['leadership_quote'] = 'Head of research group'
    elif change == 'group_quote': proof['group_quote'] = 'Another Lab'
    elif change == 'group_selector': proof['group_selector'] = '#logo'
    elif change == 'lead_selector': proof['leadership_selector'] = 'body'
    elif change == 'school_pointer': proof['school_context']['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change.startswith('point'): entry['source_role_observation_point'] = proof['point']['date'] = change[-4:]
    elif change == 'historical_kind': proof['point']['kind'] = 'explicit_role_start'
    elif change == 'date_quote': proof['point']['date_quote'] = '2025'
    elif change == 'PIactor': entry.update(pi='Another Person', kind=A.GROUP_KIND, stage2_review=True)
    elif change == 'own_group': entry.update(pi='Huiguang He', kind='own_group', stage2_review=True)
    elif change == 'unreviewed': entry.update(pi='Huiguang He', kind=A.GROUP_KIND, stage2_review=False)
    else: proof['sole_owner'] = True
    with pytest.raises(SystemExit): A.validate(key, entry, db)


@pytest.mark.parametrize('field', ['project_identifier', 'historical_appointment', 'periods', 'start', 'end',
    'faculty_periods', 'json_pointer', 'structured_role_observation', 'dated_role_observation', 'research_group_leadership'])
def test_no_appointment_or_other_proof_substitution(monkeypatch, field):
    entry, _, _, _, db = example(monkeypatch)
    entry[field] = None
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['doctor_only', 'other_leader', 'other_group', 'outside_header',
    'missing_staff', 'missing_students', 'missing_publications', 'foreign_school', 'duplicate_logo'])
def test_complete_named_academic_header_is_required_with_new_valid_hash(monkeypatch, change):
    entry, _, _, body, db = example(monkeypatch)
    if change == 'doctor_only': body = body.replace('<h3>' + A.NAMED_GROUP_QUOTE + '</h3>', '')
    elif change == 'other_leader': body = body.replace(A.NAMED_GROUP_LEADERSHIP_QUOTE, '——Leaded by Dr. Another Person')
    elif change == 'other_group': body = body.replace(A.NAMED_GROUP_QUOTE, 'Commercial Strategy Team')
    elif change == 'outside_header': body = body.replace('id="logo"', 'id="other"') + '<div id="logo"></div>'
    elif change == 'missing_staff': body = body.replace('Research Staff', 'Staff')
    elif change == 'missing_students': body = body.replace('Graduate Students', 'Courses')
    elif change == 'missing_publications': body = body.replace('Publications', 'Products')
    elif change == 'foreign_school': body = body.replace('http://www.ia.cas.cn', 'http://foreign.example/')
    else: body += '<div id="header"><div id="logo"><h3>' + A.NAMED_GROUP_QUOTE + '</h3><p>' + A.NAMED_GROUP_LEADERSHIP_QUOTE + '</p></div></div>'
    raw = body.encode(); digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'NAMED_GROUP_HEADER_SHA', digest); entry['sha256'] = digest
    db.execute('update live set sha256=?,raw_zlib=? where url=?', (digest, zlib.compress(raw), entry['url']))
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['foreign_ROR', 'foreign_city', 'other_actor', 'private', 'employment_start', 'invented_role'])
def test_scope_record_does_not_supply_a_title_or_calendar(monkeypatch, change):
    entry, _, emp, _, db = example(monkeypatch)
    job = emp['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    if change == 'foreign_ROR': job['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/033dfsn42'
    elif change == 'foreign_city': job['city']['value'] = 'Shenyang'
    elif change == 'other_actor': job['sourceName'] = 'Another Person'
    elif change == 'private': job['visibility']['visibility'] = 'PRIVATE'
    elif change == 'employment_start': job['startDate']['year'] = '2014'
    else: job['roleTitle']['value'] = 'Professor'
    raw = json.dumps(emp).encode(); digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'NAMED_GROUP_EMP_SHA', digest)
    entry[A.PROOF]['school_context']['original']['sha256'] = digest
    db.execute('update live set sha256=?,raw_zlib=? where url=?', (digest, zlib.compress(raw),
        entry[A.PROOF]['school_context']['original']['url']))
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('with_basis', [True, False])
def test_real_review_projection_needs_the_group_proof_and_preserves_other_rank(tmp_path, monkeypatch, with_basis):
    entry, _, _, _, db = example(monkeypatch)
    basis = dict(entry, pi='Huiguang He', kind=A.GROUP_KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/fixture/huiguang'
    files = {'cs-related-candidates.json': [dict(name='Huiguang He', aliases=[], source='dblp_affiliation', dblp=pid)],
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
    C.review('cas')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    cards = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if not with_basis:
        assert cards == []
        return
    assert cards[0]['rank'] == 'other' and cards[0]['is_pi']
    assert cards[0]['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert cards[0]['pi_basis']['source_role_observation_point'] == '2026'
    assert cards[0]['years_listed'] == [2026] and cards[0]['lab_units'] == []


def test_native_census_preserves_named_group_proof_without_inventing_research_rank(tmp_path, monkeypatch):
    import census_build as B
    entry, _, _, _, db = example(monkeypatch)
    basis = dict(entry, pi='Huiguang He', kind=A.GROUP_KIND, stage2_review=True)
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(B, 'reviewed_profile_names', lambda key, rows: rows)
    row = dict(name='Huiguang He', observed='20261215000000', year=2026, half='H2', dept='CASIA', rank='other',
        titles=['Dr.'], dept_title=['Dr.'], kind='main', slot='other', homepage=None,
        profile=entry['url'], capture_url=entry['url'], sha256=entry['sha256'], quote=entry['quote'])
    for name, value in [('rows.json', [row]), ('cs-related-hand.json', [entry]), ('pi-basis-evidence.json', [basis])]:
        (tmp_path / name).write_text(json.dumps(value))
    B.main('cas')
    person = json.loads((tmp_path / 'census-faculty.json').read_text())['faculty'][0]
    assert person['rank'] == 'other' and person['is_pi']
    assert person['pi_basis']['kind'] == A.GROUP_KIND
    assert person['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert person['pi_basis']['source_role_observation_point'] == '2026'
    assert not any(k in person['pi_basis'] for k in ('historical_appointment', 'start', 'end', 'faculty_periods'))
