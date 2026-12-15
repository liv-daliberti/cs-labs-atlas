"""Exact original leadership sources, source mutations and native PI integration."""
import copy
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path

import pytest

import cs_related_school as C
import research_group_leadership as L


FIXTURES = Path(__file__).parent / 'fixtures/tudarmstadt-research-leadership'
WITNESSES = json.loads((FIXTURES / 'witnesses.json').read_text())


def founding_case(monkeypatch, tmp_path, *, category='Academics', owned_heading='Dr Caren Han'):
    quoted = ('After my Ph.D.(in 2017), I started working at the University of Sydney and '
              'established the USYDNLP group in 2019 with Dr. Josiah Poon.')
    raw = ('<h1>' + owned_heading + '</h1><p>' + quoted + '</p>').encode()
    stamp = '2026-12-14T12:00:00';url = 'https://drcarenhan.github.io/'
    connection = sqlite3.connect(':memory:')
    connection.execute('create table live(url text,sha256 text,status int,raw_zlib blob,fetched_at text)')
    digest = hashlib.sha256(raw).hexdigest()
    connection.execute('insert into live values(?,?,?,?,?)', (url, digest, 200, zlib.compress(raw), stamp))
    archive = ('<h3>' + category + '</h3><h4>AI and machine learning</h4>'
               '<p>Dr Caren Han</p><p>Dr Josiah Poon</p><h3>Professional staff</h3><p>Someone Else</p>').encode()
    archived_url = ('https://web.archive.org/web/20190916000255id_/https://sydney.edu.au/'
                    'engineering/about/school-of-computer-science/school-staff.html')
    path = tmp_path/'archived.sqlite'
    with sqlite3.connect(path) as saved:
        saved.execute('create table captures(capture_url text,http_status int,sha256 text,raw_zlib blob,wayback_timestamp text)')
        saved.execute('insert into captures values(?,?,?,?,?)', (archived_url, 200,
            hashlib.sha256(archive).hexdigest(), zlib.compress(archive), '20190916000255'))
    monkeypatch.setattr(L.P, 'data', lambda name, key: path)
    proof = dict(format=L.FOUNDING, founding_quote=quoted, group='USYDNLP', cofounder='Josiah Poon', year='2019',
        academic_role_source=dict(capture_url=archived_url, sha256=hashlib.sha256(archive).hexdigest(),
            wayback_timestamp='20190916000255', academic_name='Dr Caren Han', category='Academics',
            research_area='AI and machine learning', cofounder_name='Dr Josiah Poon'))
    entry = dict(name='Caren Han', pi='Caren Han', unit='CS', url=url, sha256=digest, observed=stamp,
        quote=quoted, role=quoted, appointment_rank='other', ladder=False, kind='own_group', stage2_review=True,
        years_listed=[], source_year=None, source_role_observation_point='2019', research_group_leadership=proof,
        dated_role_observation=dict(date='2019', date_quote='2019', precision='year', kind='explicit_research_group_founding_record'))
    return entry, connection


def test_named_owned_founding_is_one2019_other_rank_point_not_current_supervision(monkeypatch, tmp_path):
    entry, connection = founding_case(monkeypatch, tmp_path)
    before = copy.deepcopy(entry)
    assert L.validate('sydney', entry, connection) == entry['research_group_leadership']
    assert entry == before
    assert C.faculty_observed(entry) == '2019'
    assert C._group_role_match(dict(entry, hand=True), entry)
    assert not any(key in entry for key in ('start', 'end', 'structured_role_observation', 'research_student_supervision'))


@pytest.mark.parametrize('change', ['professional_staff', 'wrong_heading', 'current_year', 'employment_start',
                                    'adjunct_backfill', 'period', 'different_group', 'different_person', 'wrong_roster_year'])
def test_founding_cannot_borrow_qualified_role_or_relabel_an_employment_period(monkeypatch, tmp_path, change):
    entry, connection = founding_case(monkeypatch, tmp_path,
        category='Professional staff' if change == 'professional_staff' else 'Academics',
        owned_heading='Dr Someone Else' if change == 'wrong_heading' else 'Dr Caren Han')
    if change == 'current_year': entry['dated_role_observation']['date'] = '2026'
    elif change == 'employment_start': entry['dated_role_observation']['kind'] = 'explicit_role_start'
    elif change == 'adjunct_backfill': entry['appointment_rank'] = 'adjunct'
    elif change == 'period': entry['start'] = '2017'
    elif change == 'different_group': entry['research_group_leadership']['group'] = 'AD-NLP'
    elif change == 'different_person': entry['name'] = 'Josiah Poon'
    elif change == 'wrong_roster_year': entry['research_group_leadership']['academic_role_source']['wayback_timestamp'] = '20260916000255'
    with pytest.raises(SystemExit): L.validate('sydney', entry, connection)


@pytest.fixture
def charter(monkeypatch):
    original = copy.deepcopy(C.S.get('tudarmstadt'))
    # Exact source-label context, with no URL/roster/home-department inference.
    original.setdefault('affiliated_units', []).append(dict(
        code='MM_LAB_SOURCE', name='Multimedia Communications Lab', listings=[]))
    monkeypatch.setattr(C.S, 'get', lambda key: original)


def original_case(number):
    witness = WITNESSES[number]
    raw = (FIXTURES / witness['file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == witness['sha256']
    document = json.loads(raw)
    index = int(witness['record_pointer'].split('/')[3])
    record = document['affiliationGroups']['EMPLOYMENT'][index]['defaultAffiliation']
    date = record['endDate']
    components = {key: date[key] for key in ('year', 'month', 'day')}
    point = date['year'] + ('-' + date['month'].zfill(2) if date['month'] else '')
    point += '-' + date['day'].zfill(2) if date['day'] else ''
    role = record['roleTitle']['value']
    entry = dict(name=witness['name'], pi=witness['name'], unit=witness['unit'],
        url=witness['url'], sha256=witness['sha256'], observed=witness['observed'],
        quote=role, role=role, json_pointer=witness['record_pointer'], ladder=False,
        appointment_rank='other', kind='own_group', stage2_review=True,
        source_role_observation_point=point,
        structured_role_observation=dict(format='orcid_self_entered_employment_end',
            record_pointer=witness['record_pointer'], source_orcid=witness['url'].split('/')[3],
            source_name=witness['name'], school_name_quote=record['affiliationName']['value'],
            department_name_quote=record['departmentName']['value'], date_field='endDate',
            date=point, precision='day' if date['day'] else 'month' if date['month'] else 'year',
            date_components=components),
        research_group_leadership=dict(format=L.FORMAT, literal_role=role,
            research_unit_quote=record['departmentName']['value']))
    return entry, document


def database(entries, *, exact_original=False):
    connection = sqlite3.connect(':memory:')
    connection.execute('create table captures(sha256 text,text text)')
    connection.execute('create table live(url text,sha256 text,status int,raw_zlib blob,fetched_at text)')
    for entry, document in entries:
        # Mutations are rehashed as coherent new originals: a stale hash alone
        # cannot explain why a false role/person/context is rejected.
        if exact_original:
            witness = next(row for row in WITNESSES if row['name'] == entry['name'])
            raw = (FIXTURES / witness['file']).read_bytes()
            assert json.loads(raw) == document
        else:
            raw = json.dumps(document, ensure_ascii=False).encode()
        entry['sha256'] = hashlib.sha256(raw).hexdigest()
        connection.execute('insert into live values(?,?,?,?,?)', (
            entry['url'], entry['sha256'], 200, zlib.compress(raw), entry['observed']))
    return connection


@pytest.mark.parametrize('number', [0, 1])
def test_exact_original_leadership_preserves_other_and_source_point(charter, number):
    entry, document = original_case(number)
    source = copy.deepcopy(document)
    connection = database([(entry, document)], exact_original=True)
    before = copy.deepcopy(entry)
    assert L.validate('tudarmstadt', entry, connection) == entry['research_group_leadership']
    assert entry == before and document == source
    assert entry['appointment_rank'] == 'other'
    assert entry['source_role_observation_point'] == ('2025-03' if number == 0 else '2025-02-28')
    assert not any(key in entry for key in ('historical_appointment', 'periods', 'years_listed'))


@pytest.mark.parametrize('change', [
    'unsupported_role', 'student_role', 'administrative_group', 'research_office', 'teaching_lab',
    'other_person', 'other_self_source',
    'private', 'other_institution', 'wrong_unit', 'blank_endpoint', 'future_endpoint',
    'wrong_pointer', 'wrong_orcid_url', 'wrong_receipt', 'rank_upgrade', 'ladder_upgrade',
    'interval', 'periods', 'calendar_presence', 'retrieval_year', 'missing_point', 'wrong_kind',
    'unverified_flag', 'professorship_impersonation',
])
def test_source_and_scope_mutations_cannot_authorize_other_rank(charter, change):
    entry, document = original_case(0)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    point = entry['structured_role_observation']
    proof = entry['research_group_leadership']
    if change in ('unsupported_role', 'student_role'):
        role = 'Team Administrator' if change == 'unsupported_role' else 'Student Research Group Leader'
        record['roleTitle']['value'] = entry['role'] = entry['quote'] = proof['literal_role'] = role
    elif change in ('administrative_group', 'research_office', 'teaching_lab'):
        unit = {'administrative_group': 'Finance', 'research_office': 'Research Administration',
                'teaching_lab': 'Teaching Lab'}[change]
        record['departmentName']['value'] = proof['research_unit_quote'] = point['department_name_quote'] = unit
        C.S.get('tudarmstadt')['affiliated_units'].append(dict(code='FIN_SOURCE', name=unit, listings=[]))
        entry['unit'] = 'FIN_SOURCE'
    elif change == 'other_person':
        record['sourceName'] = 'Another Person'
    elif change == 'other_self_source':
        record['source'] = '0000-0000-0000-000X'
    elif change == 'private':
        record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'other_institution':
        record['affiliationName']['value'] = point['school_name_quote'] = 'Another University'
    elif change == 'wrong_unit':
        point['department_name_quote'] = proof['research_unit_quote'] = 'Electrical Engineering and Information Technology'
        entry['unit'] = 'ETIT'
    elif change == 'blank_endpoint':
        record['endDate'] = dict(year='', month='', day='')
    elif change == 'future_endpoint':
        record['endDate']['year'] = point['date_components']['year'] = '2027'
        point['date'] = entry['source_role_observation_point'] = '2027-03'
    elif change == 'wrong_pointer':
        entry['json_pointer'] = point['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'wrong_orcid_url':
        entry['url'] = 'https://example.org/0000-0003-1711-5990/affiliationGroups.json'
    elif change == 'rank_upgrade':
        entry['appointment_rank'] = 'research'
    elif change == 'ladder_upgrade':
        entry['ladder'] = True
    elif change == 'interval':
        entry['historical_appointment'] = dict(start='2018', end='2025')
    elif change == 'periods':
        entry['periods'] = [dict(start='2018', end='2025')]
    elif change == 'calendar_presence':
        entry['years_listed'] = list(range(2018, 2026))
    elif change == 'retrieval_year':
        entry['source_year'] = 2026
    elif change == 'missing_point':
        entry.pop('source_role_observation_point')
    elif change == 'wrong_kind':
        entry['kind'] = 'advises_phd'
    elif change == 'unverified_flag':
        entry['research_group_leadership'] = True
    elif change == 'professorship_impersonation':
        entry['qualified_academic_professorship'] = dict(format='not_a_professorship')
    connection = database([(entry, document)])
    if change == 'wrong_receipt':
        connection.execute('update live set fetched_at=?', ('2025-01-01',))
    with pytest.raises(SystemExit):
        L.validate('tudarmstadt', entry, connection)


def test_native_pi_reader_requires_exact_validated_leadership(charter, monkeypatch):
    pairs = [original_case(i) for i in range(2)]
    connection = database(pairs, exact_original=True)
    entries = [pair[0] for pair in pairs]
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C, 'read', lambda path, default=None: entries if path.name == 'pi-basis-evidence.json' else default)
    before = copy.deepcopy(entries)
    result = C.reviewed_pi_basis('tudarmstadt')
    assert set(result) == {' '.join(C.toks(entry['name'])) for entry in entries}
    assert entries == before and all(row['appointment_rank'] == 'other' for row in entries)
    entries[0].pop('research_group_leadership')
    with pytest.raises(SystemExit, match='original non-ladder'):
        C.reviewed_pi_basis('tudarmstadt')


def test_unverified_other_rank_group_remains_rejected(charter, monkeypatch):
    entry, document = original_case(0)
    entry['research_group_leadership'] = True
    connection = database([(entry, document)])
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C, 'read', lambda path, default=None: [entry] if path.name == 'pi-basis-evidence.json' else default)
    with pytest.raises(SystemExit, match='research group leadership'):
        C.reviewed_pi_basis('tudarmstadt')


@pytest.mark.parametrize('damage', ['body_hash', 'http_status'])
def test_original_receipt_cannot_be_substituted(charter, damage):
    entry, document = original_case(0)
    connection = database([(entry, document)], exact_original=True)
    if damage == 'body_hash':
        connection.execute('update live set raw_zlib=?', (zlib.compress(b'{}'),))
    else:
        connection.execute('update live set status=403')
    with pytest.raises(SystemExit, match='research group leadership'):
        L.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('number', [0, 1])
@pytest.mark.parametrize('mode', ['start', 'end'])
@pytest.mark.parametrize('field', sorted(L.INTERVAL_FIELDS))
def test_neither_original_point_format_can_supply_interval_bounds(charter, number, mode, field):
    entry, document = original_case(number)
    point = entry['structured_role_observation']
    record = document['affiliationGroups']['EMPLOYMENT'][
        int(point['record_pointer'].split('/')[3])]['defaultAffiliation']
    date = record[mode + 'Date']
    point.update(format='orcid_self_entered_employment_' + mode, date_field=mode + 'Date',
                 date_components={key: date[key] for key in ('year', 'month', 'day')})
    point['date'] = date['year'] + ('-' + date['month'].zfill(2) if date['month'] else '')
    point['date'] += '-' + date['day'].zfill(2) if date['day'] else ''
    point['precision'] = 'day' if date['day'] else 'month' if date['month'] else 'year'
    entry['source_role_observation_point'] = point['date']
    connection = database([(entry, document)], exact_original=True)
    assert L.validate('tudarmstadt', entry, connection) == entry['research_group_leadership']
    entry[field] = {'start': '2018', 'end': '2025'} if field == 'historical_appointment' else '2018'
    with pytest.raises(SystemExit, match='research group leadership'):
        L.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('number', [0, 1])
@pytest.mark.parametrize('field', ['unit', 'ladder', 'appointment_rank', 'research_group_leadership',
    'source_name', 'source_orcid', 'date', 'url', 'sha256', 'json_pointer', 'quote', 'observed'])
def test_group_match_binds_same_validated_person_source_point(charter, monkeypatch, number, field):
    entry, document = original_case(number)
    connection = database([(entry, document)], exact_original=True)
    faculty = C.hand_evidence('tudarmstadt', connection, entries=[entry])[
        ' '.join(C.toks(entry['name']))][0]
    assert C._group_role_match(faculty, entry)
    crossed = copy.deepcopy(faculty)
    if field in ('source_name', 'source_orcid', 'date'):
        crossed['structured_role_observation'][field] = 'Different person or point'
    elif field == 'research_group_leadership':
        crossed.pop(field)
    else:
        crossed[field] = True if field == 'ladder' else 'different source or role'
    assert not C._group_role_match(crossed, entry)


@pytest.mark.parametrize('number', [0, 1])
@pytest.mark.parametrize('with_basis', [True, False])
def test_native_classification_uses_exact_original_leadership(charter, monkeypatch, tmp_path, number, with_basis):
    entry, document = original_case(number)
    connection = database([(entry, document)], exact_original=True)
    author = 'https://openalex.org/' + ('A5035795457' if number == 0 else 'A5013517565')
    files = {
        'cs-related-candidates.json': [dict(name=entry['name'], aliases=[], source='openalex_rule', openalex=[author])],
        'dblp-affiliated.json': {'persons': []}, 'census-faculty.json': {'faculty': []},
        'cs-related-hand.json': [entry], 'pi-basis-evidence.json': [entry] if with_basis else [],
    }
    for filename, value in files.items():
        (tmp_path / filename).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.W, 'con', lambda key: connection)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: {'present': True})
    # The exact original computing projections are replayed separately. This
    # test isolates whether native classification uses the validated PI basis.
    monkeypatch.setattr(C, 'share_test', lambda *args: dict(result='computing',
        ids=[author], school_works=20, dblp_indexed=10, share=0.5))
    C.review('tudarmstadt')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    additions = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    assert decision['faculty_evidence'][0]['appointment_rank'] == 'other'
    # The classifier records only the explicit point's year, never a bridged
    # employment span or the 2026 retrieval year.
    assert decision['years_listed'] == [2025]
    if with_basis:
        assert len(additions) == 1 and additions[0]['is_pi'] is True
        assert additions[0]['rank'] == 'other' and additions[0]['years_listed'] == [2025]
        assert additions[0]['pi_basis']['kind'] == 'own_group'
        assert additions[0]['pi_basis']['structured_role_observation'] == entry['structured_role_observation']
        assert additions[0]['sources'][0]['observed'] == entry['source_role_observation_point'].replace('-', '')
    else:
        assert additions == []
