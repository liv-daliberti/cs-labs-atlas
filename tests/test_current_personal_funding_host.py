import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C


def example(tmp_path, monkeypatch):
    oid = '0000-0003-2316-3526'
    name = 'Ning Yang'
    xml = ('<www key="homepages/67/1751-5"><author>Ning Yang 0005</author>'
           '<url>https://orcid.org/' + oid + '</url></www>').encode()
    path = tmp_path / 'www.xml'
    path.write_bytes(xml)
    monkeypatch.setattr(A.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(A, 'FUNDING_XML_SHA', hashlib.sha256(xml).hexdigest())
    public = dict(displayName=name, names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Ning'), familyName=dict(value='Yang')),
        biography=dict(visibility=dict(visibility='PUBLIC'),
            biography=dict(value=A.FUNDING_ROLE_QUOTE + ' ' + A.FUNDING_QUOTE)))
    raw = json.dumps(public).encode()
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'FUNDING_PUBLIC_SHA', digest)
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    url = f'https://orcid.org/{oid}/public-record.json'
    observed = '2026-12-15T05:40:30'
    db.execute('insert into live values(?,?,?,?,?)', (url, 200, digest, zlib.compress(raw), observed))
    entry = dict(name=name, unit='CASIA', role='research assistant professor', quote=A.FUNDING_ROLE_QUOTE,
        url=url, sha256=digest, observed=observed, ladder=False, appointment_rank='research',
        json_pointer='/biography/biography/value', source_role_observation_point='2026',
        academic_research_responsibility=dict(format=A.FUNDING, source_orcid=oid, source_name=name,
            selected_person_record='https://dblp.org/pid/67/1751-5',
            original_WWW=dict(path=str(path), sha256=A.FUNDING_XML_SHA),
            point=dict(date='2026', date_quote=None, precision='year', kind='observed_current_role'),
            role_quote=A.FUNDING_ROLE_QUOTE, funding_quote=A.FUNDING_QUOTE, funding_count=2,
            funders=['Beijing Municipal Natural Science Foundation', 'National Science and Technology Ministry'],
            research_topic='operational research with reinforcement learning'))
    return entry, public, db


def test_personal_present_hosting_retains_research_rank_and_one_point(tmp_path, monkeypatch):
    entry, _, db = example(tmp_path, monkeypatch)
    before = copy.deepcopy(entry)
    proof = A.validate('cas', entry, db)
    assert entry == before and proof == entry[A.PROOF]
    checked = C.hand_evidence('cas', db, entries=[entry])['ning yang'][0]
    assert checked['appointment_rank'] == 'research' and checked['ladder'] is False
    assert checked[A.PROOF] == proof and checked['source_role_observation_point'] == '2026'
    assert 'project_identifier' not in checked and 'source_asserted_grant_period' not in checked
    assert 'ownership' not in proof  # No collective-lab website ownership.
    basis = dict(entry, pi='Ning Yang', kind=A.FUNDING_KIND, stage2_review=True)
    assert C._group_role_match(checked, basis)
    changed = copy.deepcopy(basis)
    changed[A.PROOF]['funding_count'] = 3
    assert not C._group_role_match(checked, changed)


@pytest.mark.parametrize('change', ['wrong_name', 'partial_name', 'wrong_account', 'wrong_subject',
    'wrong_school', 'wrong_unit', 'ordinary_rank', 'ordinary_title', 'dropped_research', 'past_point',
    'role_start', 'day_precision', 'invented_date_quote', 'funding_count', 'boolean_count',
    'borrowed_funder', 'invented_topic', 'sole_PI', 'invented_PI_kind', 'unreviewed_basis',
    'different_PI', 'wrong_pointer', 'extra_proof', 'collective_ownership'])
def test_no_borrowed_actor_role_funders_point_or_sole_PI(tmp_path, monkeypatch, change):
    entry, _, db = example(tmp_path, monkeypatch)
    proof = entry[A.PROOF]
    key = 'cas'
    if change == 'wrong_name': entry['name'] = 'Another Person'
    elif change == 'partial_name': entry['name'] = proof['source_name'] = 'Ning'
    elif change == 'wrong_account': proof['source_orcid'] = '0000-0001-1111-1111'
    elif change == 'wrong_subject': proof['selected_person_record'] = 'https://dblp.org/pid/67/1751-6'
    elif change == 'wrong_school': key = 'hust'
    elif change == 'wrong_unit': entry['unit'] = 'ISCAS'
    elif change == 'ordinary_rank': entry['ladder'] = True; entry['appointment_rank'] = 'ladder'
    elif change == 'ordinary_title': entry['role'] = 'assistant professor'
    elif change == 'dropped_research': entry['quote'] = entry['quote'].replace('research assistant professor', 'assistant professor')
    elif change == 'past_point': entry['source_role_observation_point'] = proof['point']['date'] = '2020'
    elif change == 'role_start': proof['point']['kind'] = 'explicit_role_start'
    elif change == 'day_precision': proof['point']['precision'] = 'day'
    elif change == 'invented_date_quote': proof['point']['date_quote'] = '2026'
    elif change == 'funding_count': proof['funding_count'] = 3
    elif change == 'boolean_count': proof['funding_count'] = True
    elif change == 'borrowed_funder': proof['funders'][0] = 'Another Foundation'
    elif change == 'invented_topic': proof['research_topic'] = 'Named Project ABC'
    elif change == 'sole_PI': proof['funding_quote'] = 'Ning Yang is sole Principal Investigator.'
    elif change == 'invented_PI_kind': entry.update(pi='Ning Yang', kind='own_group', stage2_review=True)
    elif change == 'unreviewed_basis': entry.update(pi='Ning Yang', kind=A.FUNDING_KIND, stage2_review=False)
    elif change == 'different_PI': entry.update(pi='Another Person', kind=A.FUNDING_KIND, stage2_review=True)
    elif change == 'wrong_pointer': entry['json_pointer'] = '/names'
    elif change == 'extra_proof': proof['project_identifier'] = 'Grant123'
    else: proof['ownership'] = dict(url='http://marl.ia.ac.cn/yangning.html')
    with pytest.raises(SystemExit): A.validate(key, entry, db)


@pytest.mark.parametrize('field', ['project_identifier', 'source_asserted_grant_period', 'grant_start', 'grant_end',
    'appointment_overlap_supported_years', 'current_project_evidence', 'structured_role_observation',
    'dated_role_observation', 'research_group_leadership', 'periods', 'start', 'end', 'faculty_periods'])
def test_no_grant_calendar_appointment_interval_or_other_role_mode(tmp_path, monkeypatch, field):
    entry, _, db = example(tmp_path, monkeypatch)
    entry[field] = {} if field.endswith('evidence') else []
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['missing_role', 'past_hosting', 'collective_hosting', 'private_name',
    'private_biography', 'different_full_name', 'different_given_name', 'different_family_name'])
def test_actual_same_PUBLIC_subject_and_present_responsibility_are_required(tmp_path, monkeypatch, change):
    entry, public, db = example(tmp_path, monkeypatch)
    if change == 'missing_role': public['biography']['biography']['value'] = A.FUNDING_QUOTE
    elif change == 'past_hosting': public['biography']['biography']['value'] = A.FUNDING_ROLE_QUOTE + A.FUNDING_QUOTE.replace('she hosts', 'she hosted')
    elif change == 'collective_hosting': public['biography']['biography']['value'] = A.FUNDING_ROLE_QUOTE + A.FUNDING_QUOTE.replace('she hosts', 'the lab hosts')
    elif change == 'private_name': public['names']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'private_biography': public['biography']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'different_full_name': public['displayName'] = 'Another Person'
    elif change == 'different_given_name': public['names']['givenNames']['value'] = 'Another'
    else: public['names']['familyName']['value'] = 'Person'
    raw = json.dumps(public).encode()
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'FUNDING_PUBLIC_SHA', digest)
    entry['sha256'] = digest
    db.execute('update live set sha256=?,raw_zlib=?', (digest, zlib.compress(raw)))
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['missing_raw', 'bad_hash', 'bad_receipt', 'wrong_endpoint',
    'wrong_xml_account', 'wrong_xml_actor', 'wrong_xml_key', 'xml_entities', 'missing_xml'])
def test_hash_receipt_and_original_WWW_identity_are_independent_requirements(tmp_path, monkeypatch, change):
    entry, _, db = example(tmp_path, monkeypatch)
    proof = entry[A.PROOF]
    if change == 'missing_raw': db.execute('delete from live')
    elif change == 'bad_hash': db.execute('update live set raw_zlib=?', (zlib.compress(b'{}'),))
    elif change == 'bad_receipt': db.execute("update live set fetched_at='2026-12-14T05:40:30'")
    elif change == 'wrong_endpoint': entry['url'] = entry['url'].replace('orcid.org', 'example.org')
    elif change == 'missing_xml': (tmp_path / 'www.xml').unlink()
    else:
        raw = (tmp_path / 'www.xml').read_bytes()
        if change == 'wrong_xml_account': raw = raw.replace(b'0000-0003-2316-3526', b'0000-0001-1111-1111')
        elif change == 'wrong_xml_actor': raw = raw.replace(b'Ning Yang 0005', b'Another Person')
        elif change == 'wrong_xml_key': raw = raw.replace(b'homepages/67/1751-5', b'homepages/67/1751-6')
        else: raw = b'<!DOCTYPE www [<!ENTITY x "bad">]>' + raw
        (tmp_path / 'www.xml').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        proof['original_WWW']['sha256'] = digest
        monkeypatch.setattr(A, 'FUNDING_XML_SHA', digest)
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


def test_funding_proof_cannot_replace_existing_HTML_thesis_or_group_modes(tmp_path, monkeypatch):
    entry, _, db = example(tmp_path, monkeypatch)
    entry[A.PROOF]['format'] = A.THESIS
    with pytest.raises(SystemExit, match='distinct exact owned-HTML'):
        A.validate('cas', entry, db)


@pytest.mark.parametrize('with_basis', [True, False])
def test_native_review_sourcecard_preserves_the_qualifying_funding_proof(tmp_path, monkeypatch, with_basis):
    entry, _, db = example(tmp_path, monkeypatch)
    basis = dict(entry, pi='Ning Yang', kind=A.FUNDING_KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/67/1751-5'
    files = {'cs-related-candidates.json': [dict(name='Ning Yang', aliases=[], source='dblp_affiliation', dblp=pid)],
        'dblp-affiliated.json': dict(persons=[dict(pid=pid, n_window=51,
            affiliations=[dict(text='Institute of Automation, Chinese Academy of Sciences')])]),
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
    additions = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if not with_basis:
        assert additions == []
        return
    card = additions[0]
    assert card['rank'] == 'research' and card['is_pi']
    assert card['pi_basis']['kind'] == A.FUNDING_KIND
    assert card['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert card['pi_basis']['source_role_observation_point'] == '2026'
    assert 'personal academic research-funding responsibility' in decision['reason']
    assert 'own-group' not in decision['reason']
    assert card['years_listed'] == [2026] and card['lab_units'] == []
    assert not any(k in card['pi_basis'] for k in ('project_identifier', 'source_asserted_grant_period',
        'historical_appointment', 'current_project_evidence', 'grant_start', 'grant_end', 'employment_start', 'employment_end'))


def test_native_census_preserves_qualified_funding_proof_and_source_point(tmp_path, monkeypatch):
    import census_build as B
    entry, _, db = example(tmp_path, monkeypatch)
    basis = dict(entry, pi='Ning Yang', kind=A.FUNDING_KIND, stage2_review=True)
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(B, 'reviewed_profile_names', lambda key, rows: rows)
    row = dict(name='Ning Yang', observed='20261215000000', year=2026, half='H2', dept='CASIA', rank='research',
        titles=['research assistant professor'], dept_title=['research assistant professor'], kind='main', slot='research',
        homepage=None, profile=entry['url'], capture_url='https://example.org/roster', sha256='a' * 64,
        quote=entry['quote'])
    for name, value in [('rows.json', [row]), ('cs-related-hand.json', [entry]), ('pi-basis-evidence.json', [basis])]:
        (tmp_path / name).write_text(json.dumps(value))
    B.main('cas')
    person = json.loads((tmp_path / 'census-faculty.json').read_text())['faculty'][0]
    assert person['rank'] == 'research' and person['is_pi']
    assert person['pi_basis']['kind'] == A.FUNDING_KIND
    assert person['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert person['pi_basis']['source_role_observation_point'] == '2026'
    assert 2020 not in person['years_listed']
    assert not any(k in person['pi_basis'] for k in ('project_identifier', 'source_asserted_grant_period',
        'historical_appointment', 'grant_start', 'grant_end', 'employment_start', 'employment_end'))
    assert not (tmp_path / 'census-overrides-school.json').exists()
