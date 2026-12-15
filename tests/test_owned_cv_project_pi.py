"""The literal numeric owned-CV PI route cannot weaken generic PI evidence."""
import copy
import hashlib
import json
import sqlite3
import zlib
from unittest.mock import patch

import pytest

import cs_related_school as C


@pytest.fixture
def example(tmp_path, monkeypatch):
    name = 'Ernst Moritz Hahn'
    oid = '0000-0002-9348-7684'
    job = ('6/2013 - 10/2017: Research Associate Professor, State Key Laboratory of Computer Science, '
           'Institute of Software, Chinese Academy of Sciences')
    project = 'Model Checking of Complex and Hybrid Stochastic Systems'
    quote = ('12/2013 - 12/2016: PI of the project “' + project
             + '”, Grant No. 61350110518, 61450110461, 61550110506 of Research Fund for International Young Scientists')
    xml = (f'<www key="homepages/78/6159"><author>{name}</author><title>Home Page</title>'
           f'<note>Saarbr&uuml;cken</note><url>https://emhahn.de/</url><url>https://orcid.org/{oid}</url></www>').encode()
    html = (f'<title>{name}</title><h1>{name}</h1><h2>Funding</h2><ul><li>'
            + quote.replace(project, '<span class="funding-title">' + project + '</span>')
            + f'</li></ul><h2>Professional Appointments</h2><ul><li>{job}</li>'
            + '<li>3/2017 - 10/2017: Sabbatical, Saarland University</li></ul>').encode()
    public = dict(displayName=name, names=dict(visibility=dict(visibility='PUBLIC'),
                  givenNames=dict(value='Ernst Moritz'), familyName=dict(value='Hahn')))
    employment = dict(source=oid, sourceName=name, visibility=dict(visibility='PUBLIC'),
        affiliationType=dict(value='employment'), roleTitle=dict(value='Research Associate Professor'),
        affiliationName=dict(value='Institute of Software Chinese Academy of Sciences'), departmentName=dict(value='Computer Science'),
        startDate=dict(year='2013', month='06', day='01'), endDate=dict(year='2017', month='02', day='28'))
    document = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation={}), dict(defaultAffiliation={}),
                                                       dict(defaultAffiliation=employment)]))
    raws = dict(HTML=html, XML=xml, PUBLIC=json.dumps(public).encode(), EMP=json.dumps(document).encode())
    for field, raw in raws.items(): monkeypatch.setattr(C, 'OWNED_CV_PROJECT_' + field + '_SHA', hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(C.P, 'SCRATCH', tmp_path)
    xp = tmp_path / 'www.xml'
    xp.write_bytes(xml)
    receipt = lambda part, suffix, at: dict(url=f'https://orcid.org/{oid}/{suffix}',
        sha256=getattr(C, 'OWNED_CV_PROJECT_' + part + '_SHA'), observed=at)
    entry = dict(name=name, pi=name, kind='independent_project_pi', stage2_review=True,
        unit='ISCAS', url='https://emhahn.de/', sha256=C.OWNED_CV_PROJECT_HTML_SHA, observed='2026-12-15T01:08:19',
        role='PI of the project', quote=quote, ladder=False, appointment_rank='research', source_role_observation_point='2016-12',
        dated_role_observation=dict(kind='explicit_role_end', date='2016-12', precision='month', date_quote='12/2016'),
        project_identifier='61350110518', source_asserted_grant_period=dict(start='2013-12', end='2016-12',
            datePrecision='month', start_quote='12/2013', end_quote='12/2016'), appointment_overlap_supported_years=[2016],
        owned_cv_project_pi=dict(format=C.OWNED_CV_PROJECT, selected_person_record='https://dblp.org/pid/78/6159',
            original_WWW=dict(path=str(xp), sha256=C.OWNED_CV_PROJECT_XML_SHA),
            same_account_PUBLIC=receipt('PUBLIC', 'public-record.json', '2026-12-15T01:08:32'),
            same_account_EMP=dict(receipt('EMP', 'affiliationGroups.json', '2026-12-15T01:08:38'),
                                 record_pointer='/affiliationGroups/EMPLOYMENT/2/defaultAffiliation'),
            qualification_record_quote=job, project_record_quote=quote,
            source_endpoint_assertions=dict(cv_role_end='2017-10', self_EMP_role_end='2017-02-28', grant_end='2016-12'),
            responsibility_point='2016-12', common_scoped_years=[2016]))
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for source, raw in [(entry, html), (entry['owned_cv_project_pi']['same_account_PUBLIC'], raws['PUBLIC']),
                        (entry['owned_cv_project_pi']['same_account_EMP'], raws['EMP'])]:
        db.execute('insert into live values(?,?,?,?,?)', (source['url'], 200, source['sha256'], zlib.compress(raw), source['observed']))
    yield entry, db, raws, xp, document, public
    db.close()


def test_owned_numeric_PI_keeps_literal_rank_grant_and_point_without_override_periods(example):
    entry, db, _, _, _, _ = example
    before = copy.deepcopy(entry)
    with patch.object(C.CO, 'section', side_effect=AssertionError('must not consult/write faculty periods')):
        result = C.independent_project_basis('cas', entry, db)
    assert entry == before
    assert result['appointment_overlap_supported_years'] == [2016]
    assert result['source_asserted_grant_period']['end'] == '2016-12'
    assert entry['appointment_rank'] == 'research' and entry['role'] == 'PI of the project'
    assert C.faculty_observed(entry) == '201612'
    assert not any(k in result for k in ('periods', 'historical_appointment', 'years_listed', 'home_department'))
    assert result['owned_cv_project_pi']['source_endpoint_assertions']['self_EMP_role_end'] == '2017-02-28'


def test_native_hand_reader_and_research_PI_match_keep_the_strict_same_source_proof(example):
    entry, db, _, _, _, _ = example
    checked = C.hand_evidence('cas', db, entries=[entry])['ernst moritz hahn'][0]
    assert checked['owned_cv_project_pi'] == entry['owned_cv_project_pi']
    assert C.faculty_observed(checked) == '201612'
    assert C._group_role_match(checked, entry)
    other = copy.deepcopy(entry)
    other['owned_cv_project_pi']['responsibility_point'] = '2017-10'
    assert not C._group_role_match(checked, other)


def test_generic_project_reader_still_requires_the_original_first_person_format(example):
    entry, db, _, _, _, _ = example
    entry.pop('owned_cv_project_pi')
    with pytest.raises(SystemExit, match='explicit principal-investigator statement'):
        C.independent_project_basis('cas', entry, db)


@pytest.mark.parametrize('change', ['school', 'unit', 'name', 'pi', 'rank', 'ladder', 'role', 'source',
    'sourcehash', 'receipt', 'project', 'grant', 'overlap', 'point', 'datekind', 'endpoints', 'pointer',
    'account', 'PUBLICreceipt', 'XMLhash', 'outside_private', 'missing_proof', 'interval', 'years', 'stage2'])
def test_cannot_borrow_another_actor_record_rank_grant_or_calendar(example, change):
    entry, db, _, _, _, _ = example
    proof = entry['owned_cv_project_pi']
    school = 'cas'
    if change == 'school': school = 'hust'
    elif change == 'unit': entry['unit'] = 'ICT'
    elif change == 'name': entry['name'] = 'Another Person'
    elif change == 'pi': entry['pi'] = 'Another Person'
    elif change == 'rank': entry['appointment_rank'] = 'ladder'
    elif change == 'ladder': entry['ladder'] = True
    elif change == 'role': entry['role'] = 'Professor'
    elif change == 'source': entry['url'] = 'https://another.example/'
    elif change == 'sourcehash': entry['sha256'] = '0' * 64
    elif change == 'receipt': db.execute("update live set fetched_at='2026-12-14T00:00:00'")
    elif change == 'project': entry['project_identifier'] = '753351'
    elif change == 'grant': entry['source_asserted_grant_period']['end'] = '2017-10'
    elif change == 'overlap': entry['appointment_overlap_supported_years'] = [2016, 2017]
    elif change == 'point': entry['source_role_observation_point'] = '2017-10'
    elif change == 'datekind': entry['dated_role_observation']['kind'] = 'publication'
    elif change == 'endpoints': proof['source_endpoint_assertions']['self_EMP_role_end'] = '2017-10-31'
    elif change == 'pointer': proof['same_account_EMP']['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'account': proof['same_account_PUBLIC']['url'] = proof['same_account_PUBLIC']['url'].replace('7684', '7685')
    elif change == 'PUBLICreceipt': proof['same_account_PUBLIC']['observed'] = '2026-12-14T00:00:00'
    elif change == 'XMLhash': proof['original_WWW']['sha256'] = '0' * 64
    elif change == 'outside_private': proof['original_WWW']['path'] = '/tmp/nonexistent-original-www.xml'
    elif change == 'missing_proof': proof.pop('qualification_record_quote')
    elif change == 'interval': entry['periods'] = []
    elif change == 'years': entry['years_listed'] = [2016]
    else: entry['stage2_review'] = False
    with pytest.raises(SystemExit): C.independent_project_basis(school, entry, db)


def replace_source(example, part, raw, monkeypatch):
    entry, db, _, path, _, _ = example
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(C, 'OWNED_CV_PROJECT_' + part + '_SHA', digest)
    if part == 'XML':
        path.write_bytes(raw)
        entry['owned_cv_project_pi']['original_WWW']['sha256'] = digest
    else:
        source = entry if part == 'HTML' else entry['owned_cv_project_pi']['same_account_' + part]
        source['sha256'] = digest
        db.execute('update live set sha256=?,raw_zlib=? where url=?', (digest, zlib.compress(raw), source['url']))


@pytest.mark.parametrize('change', ['title', 'name', 'link', 'key', 'entity', 'badbytes'])
def test_exact_original_WWW_ownership_is_required(example, monkeypatch, change):
    entry, db, raws, path, _, _ = example
    raw = raws['XML']
    if change == 'title': raw = raw.replace(b'<www', b'<article').replace(b'</www>', b'</article>')
    elif change == 'name': raw = raw.replace(b'Ernst Moritz Hahn', b'Another Person')
    elif change == 'link': raw = raw.replace(b'https://emhahn.de/', b'https://another.example/')
    elif change == 'key': raw = raw.replace(b'78/6159', b'78/6160')
    elif change == 'entity': raw = b'<!DOCTYPE www [<!ENTITY actor SYSTEM "file:///etc/passwd">]>' + raw
    else:
        path.write_bytes(raw + b' ')
        with pytest.raises(SystemExit, match='WWW hash'): C.independent_project_basis('cas', entry, db)
        return
    replace_source(example, 'XML', raw, monkeypatch)
    with pytest.raises(SystemExit): C.independent_project_basis('cas', entry, db)


@pytest.mark.parametrize('change', ['CVname', 'CVtitle', 'CVschool', 'CVrank', 'CVdate', 'CVsection',
    'funding_section', 'coPI', 'projectname', 'grantnumber', 'foreign_date', 'split_record'])
def test_owned_DOM_record_bounds_prevent_foreign_adjacent_role_or_PI_borrowing(example, monkeypatch, change):
    entry, db, raws, _, _, _ = example
    raw = raws['HTML']
    if change == 'CVname': raw = raw.replace(b'<h1>Ernst Moritz Hahn', b'<h1>Another Person')
    elif change == 'CVtitle': raw = raw.replace(b'<title>Ernst Moritz Hahn', b'<title>Other Staff')
    elif change == 'CVschool': raw = raw.replace(b'Institute of Software, Chinese Academy of Sciences', b'University of Twente')
    elif change == 'CVrank': raw = raw.replace(b'Research Associate Professor', b'Professor')
    elif change == 'CVdate': raw = raw.replace(b'10/2017: Research', b'10/2027: Research')
    elif change == 'CVsection': raw = raw.replace(b'Professional Appointments', b'Education')
    elif change == 'funding_section': raw = raw.replace(b'<h2>Funding', b'<h2>Other People')
    elif change == 'coPI': raw = raw.replace(b'PI of the project', b'co-PI of the project')
    elif change == 'projectname': raw = raw.replace(b'Model Checking', b'Other Research')
    elif change == 'grantnumber': raw = raw.replace(b'61350110518', b'00000000000')
    elif change == 'foreign_date': raw = raw.replace(b'12/2013 - 12/2016: PI', b'12/2017 - 12/2018: PI')
    else: raw = raw.replace(b'10/2017: Research', b'10/2017:</li><li>Research')
    replace_source(example, 'HTML', raw, monkeypatch)
    with pytest.raises(SystemExit): C.independent_project_basis('cas', entry, db)


@pytest.mark.parametrize('change', ['source', 'name', 'rank', 'school', 'private', 'education', 'end', 'start', 'missing'])
def test_own_EMP_qualification_and_differing_endpoint_cannot_be_rewritten(example, monkeypatch, change):
    entry, db, _, _, document, _ = example
    job = document['affiliationGroups']['EMPLOYMENT'][2]['defaultAffiliation']
    if change == 'source': job['source'] = '0000-0002-9348-7685'
    elif change == 'name': job['sourceName'] = 'Another Person'
    elif change == 'rank': job['roleTitle']['value'] = 'Professor'
    elif change == 'school': job['affiliationName']['value'] = 'University of Twente'
    elif change == 'private': job['visibility']['visibility'] = 'PRIVATE'
    elif change == 'education': job['affiliationType']['value'] = 'education'
    elif change == 'end': job['endDate']['month'] = '10'
    elif change == 'start': job['startDate']['year'] = '2017'
    else: job.pop('startDate')
    replace_source(example, 'EMP', json.dumps(document).encode(), monkeypatch)
    with pytest.raises(SystemExit): C.independent_project_basis('cas', entry, db)


def test_same_account_PUBLIC_full_name_is_verified_from_actual_bytes(example, monkeypatch):
    entry, db, _, _, _, public = example
    public['names']['givenNames']['value'] = 'Another'
    replace_source(example, 'PUBLIC', json.dumps(public).encode(), monkeypatch)
    with pytest.raises(SystemExit): C.independent_project_basis('cas', entry, db)


def test_scoped_institute_must_remain_a_named_charter_unit(example, monkeypatch):
    entry, db, _, _, _, _ = example
    monkeypatch.setattr(C.S, 'get', lambda key: dict(departments=[]))
    with pytest.raises(SystemExit, match='scoped ISCAS charter unit'):
        C.independent_project_basis('cas', entry, db)


def test_native_census_exports_the_project_point_and_retrieval_without_faculty_periods(example, monkeypatch, tmp_path):
    import census_build as B
    entry, db, _, _, _, _ = example

    def path(name, school=None):
        return tmp_path / (school or 'shared') / name

    def writable(name, school=None):
        p = path(name, school)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    monkeypatch.setattr(C.P, 'data', path)
    monkeypatch.setattr(C.P, 'data_w', writable)
    monkeypatch.setattr(C.S, 'get', lambda school: dict(name='CAS', window=[2016, 2026], census={},
        departments=[dict(code='ISCAS', name='Institute of Software', coverage='full')]))
    monkeypatch.setattr(B, 'reviewed_profile_names', lambda school, rows: rows)
    monkeypatch.setattr(C.W, 'con', lambda school: db)
    row = dict(name=entry['name'], observed='20160601000000', year=2016, half='H1', dept='ISCAS', rank='research',
               titles=['Research Associate Professor'], dept_title=['Research Associate Professor'], kind='main', slot='research',
               homepage=None, profile='https://emhahn.de/', capture_url='https://source.example/roster', sha256='a' * 64,
               quote='Research Associate Professor Ernst Moritz Hahn')
    writable('rows.json', 'cas').write_text(json.dumps([row]))
    writable('pi-basis-evidence.json', 'cas').write_text(json.dumps([entry]))
    B.main('cas')
    person = json.loads(path('census-faculty.json', 'cas').read_text())['faculty'][0]
    assert person['rank'] == 'research' and person['is_pi']
    basis = person['pi_basis']
    assert basis['observed'] == '201612' and basis['retrieved_at'] == entry['observed']
    assert basis['owned_cv_project_pi'] == entry['owned_cv_project_pi']
    assert basis['source_role_observation_point'] == '2016-12'
    assert basis['appointment_overlap_supported_years'] == [2016]
    assert not any(k in basis for k in ('periods', 'historical_appointment', 'employment_start', 'employment_end'))
    assert not path('census-overrides-school.json', 'cas').exists()
