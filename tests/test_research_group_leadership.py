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
