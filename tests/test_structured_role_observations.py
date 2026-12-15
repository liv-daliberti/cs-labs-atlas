import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import cs_related_school as C
import structured_role_observations as R


def example():
    record = dict(source='0000-0002-6406-1983', sourceName='Ming Li', visibility=dict(visibility='PUBLIC'),
                  affiliationType=dict(value='employment'), roleTitle=dict(value='Associate Professor'),
                  affiliationName=dict(value='Sun Yat-sen University'),
                  departmentName=dict(value='School of Electronics and Information Technology'),
                  startDate=dict(year='2017', month='04', day=''), endDate=dict(year='2018', month='02', day=''))
    document = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)]))
    pointer = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
    entry = dict(name='Ming Li', unit='SEIT', role='Associate Professor', quote='Associate Professor',
                 url='https://orcid.org/0000-0002-6406-1983/affiliationGroups.json', observed='2026-12-14T04:34:57',
                 json_pointer=pointer, ladder=True, appointment_rank='ladder',
                 structured_role_observation=dict(format='orcid_self_entered_employment_end', record_pointer=pointer,
                     source_orcid=record['source'], source_name='Ming Li', school_name_quote='Sun Yat-sen University',
                     department_name_quote='School of Electronics and Information Technology', date_field='endDate',
                     date='2018-02', precision='month', date_components=dict(year='2018', month='02', day='')))
    return entry, document


def test_ended_role_is_one_month_precision_point_and_keeps_raw_objects():
    entry, document = example()
    before = copy.deepcopy((entry, document))
    point = R.validate(entry, 'sysu', document=document)
    assert (entry, document) == before and point == entry['structured_role_observation']
    assert C.faculty_observed(entry) == '201802'
    assert C.dated_source_fields(entry) == dict(structured_role_observation=point, retrieved_at=entry['observed'])
    assert 'historical_appointment' not in C.dated_source_fields(entry)


def start_example():
    entry, document = example()
    entry['structured_role_observation'].update(format='orcid_self_entered_employment_start',
        date_field='startDate', date='2017-04', precision='month',
        date_components=dict(year='2017', month='04', day=''))
    return entry, document


@pytest.mark.parametrize('components,date,precision', [
    (dict(year='2020', month='09', day='01'), '2020-09-01', 'day'),
    (dict(year='2020', month='09', day=''), '2020-09', 'month'),
    (dict(year='2020', month='', day=''), '2020', 'year'),
])
def test_explicit_start_is_one_exact_point_without_extending_missing_end(components, date, precision):
    entry, document = start_example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['startDate'] = copy.deepcopy(components)
    record['endDate'] = dict(year='', month='', day='')
    entry['structured_role_observation'].update(date=date, precision=precision, date_components=components)
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'sysu', document=document) == entry['structured_role_observation']
    assert (entry, document) == before
    assert C.faculty_observed(entry) == date.replace('-', '')
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}


def unmapped_example():
    entry, document = start_example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['departmentName']['value'] = 'Department of Biomedical Information Research'
    entry.update(unit='sysu', unmapped_department_context_only=True)
    entry['structured_role_observation'].update(format='orcid_self_entered_unmapped_department_employment_start',
        department_name_quote=record['departmentName']['value'])
    return entry, document


def test_unmapped_department_is_retained_without_a_charter_unit_or_role_interval():
    entry, document = unmapped_example()
    before = copy.deepcopy((entry, document))
    result = R.validate(entry, 'sysu', document=document)
    assert (entry, document) == before
    assert result['department_name_quote'] == 'Department of Biomedical Information Research'
    assert result['date'] == '2017-04'
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}


@pytest.mark.parametrize('change', ['drop_department', 'invent_department', 'adopt_unit', 'drop_context', 'known_unit', 'fill_end'])
def test_school_only_department_point_cannot_drop_or_adopt_source_unit(change):
    entry, document = unmapped_example()
    if change == 'drop_department': entry['structured_role_observation']['department_name_quote'] = None
    elif change == 'invent_department': entry['structured_role_observation']['department_name_quote'] = 'Computer Science'
    elif change == 'adopt_unit': entry['unit'] = 'SEIT'
    elif change == 'drop_context': entry.pop('unmapped_department_context_only')
    elif change == 'known_unit':
        unit = 'School of Electronics and Information Technology'
        document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['departmentName']['value'] = unit
        entry['structured_role_observation']['department_name_quote'] = unit
    else: entry['end'] = '2026'
    with pytest.raises(SystemExit): R.validate(entry, 'sysu', document=document)


def unmapped_end_example():
    entry, document = unmapped_example()
    entry['structured_role_observation'].update(format='orcid_self_entered_unmapped_department_employment_end',
        date_field='endDate', date='2018-02', precision='month',
        date_components=dict(year='2018', month='02', day=''))
    return entry, document


def test_unmapped_end_retains_one_exact_month_point_and_source_department():
    entry, document = unmapped_end_example()
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'sysu', document=document) == entry['structured_role_observation']
    assert (entry, document) == before
    assert C.faculty_observed(entry) == '201802'


@pytest.mark.parametrize('change', ['wrong_date_field', 'wrong_unit', 'drop_department', 'invent_department',
    'start', 'end', 'periods', 'valid_from', 'employment_start', 'faculty_period'])
def test_unmapped_end_cannot_invent_dates_or_adopt_a_unit_or_interval(change):
    entry, document = unmapped_end_example()
    if change == 'wrong_date_field': entry['structured_role_observation']['date_field'] = 'startDate'
    elif change == 'wrong_unit': entry['unit'] = 'SEIT'
    elif change == 'drop_department': entry['structured_role_observation']['department_name_quote'] = None
    elif change == 'invent_department': entry['structured_role_observation']['department_name_quote'] = 'School of Computing'
    else: entry[change] = [] if change == 'periods' else '2026'
    with pytest.raises(SystemExit): R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('change', ['date_field', 'end_components', 'format', 'person', 'unit',
    'source', 'role', 'calendar', 'precision', 'future', 'before_window', 'missing_record'])
def test_start_point_cannot_borrow_a_different_role_person_unit_date_or_precision(change):
    entry, document = start_example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    if change == 'date_field':
        proof['date_field'] = 'endDate'
    elif change == 'end_components':
        proof.update(date_components=copy.deepcopy(record['endDate']), date='2018-02')
    elif change == 'format':
        proof['format'] = 'orcid_self_entered_employment_end'
    elif change == 'person':
        record['sourceName'] = 'Another Person'
    elif change == 'unit':
        entry['unit'] = 'CSE'
    elif change == 'source':
        record['source'] = '0000-0002-1111-1111'
    elif change == 'role':
        entry['role'] = entry['quote'] = 'Professor'
    elif change == 'calendar':
        record['startDate'] = proof['date_components'] = dict(year='2020', month='02', day='30')
        proof.update(date='2020-02-30', precision='day')
    elif change == 'precision':
        proof.update(date='2017-04-01', precision='day')
    elif change == 'future':
        proof['date_components']['year'] = record['startDate']['year'] = '2027'
        proof['date'] = '2027-04'
    elif change == 'before_window':
        proof['date_components']['year'] = record['startDate']['year'] = '2015'
        proof['date'] = '2015-04'
    elif change == 'missing_record':
        del record['startDate']
    with pytest.raises(SystemExit):
        R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('field', ['start', 'end', 'valid_from', 'valid_to', 'periods',
    'employment_start', 'employment_end', 'start_date', 'end_date', 'faculty_period',
    'faculty_periods', 'appointment_start', 'appointment_end'])
def test_even_empty_employment_bound_fields_cannot_turn_start_point_into_an_interval(field):
    entry, document = start_example()
    entry[field] = [] if field.endswith('s') else ''
    with pytest.raises(SystemExit, match='cannot supply employment bounds'):
        R.validate(entry, 'sysu', document=document)


def test_start_hand_reader_binds_exact_original_receipt_and_retains_qualified_role():
    entry, document = start_example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['roleTitle']['value'] = 'Visiting Associate Professor'
    entry.update(quote='Visiting Associate Professor', role='Visiting Associate Professor',
                 ladder=False, appointment_rank='visiting')
    raw = json.dumps(document).encode()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)', (entry['url'], 200, entry['sha256'], zlib.compress(raw), entry['observed']))
    checked = C.hand_evidence('sysu', db, entries=[entry])['ming li'][0]
    assert checked['quote'] == 'Visiting Associate Professor' and checked['appointment_rank'] == 'visiting'
    assert C.faculty_observed(checked) == '201704'
    db.execute('update live set fetched_at=?', ('2026-12-13T00:00:00',))
    with pytest.raises(SystemExit, match='retrieval must match'):
        C.hand_evidence('sysu', db, entries=[entry])


def test_structured_observation_never_removes_a_role_qualification():
    entry, document = example()
    role = 'Visiting Associate Professor'
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['roleTitle']['value'] = role
    entry.update(role=role, quote=role, ladder=False, appointment_rank='visiting')
    before = copy.deepcopy(entry)
    assert R.validate(entry, 'sysu', document=document)['date'] == '2018-02'
    assert entry == before and entry['appointment_rank'] == 'visiting' and entry['ladder'] is False


@pytest.mark.parametrize('field', ['historical_appointment', 'dated_listing', 'dated_roster', 'dated_role_observation'])
def test_even_an_empty_competing_date_mode_is_rejected(field):
    entry, document = example()
    entry[field] = {}
    with pytest.raises(SystemExit, match='one supported structured observation'):
        R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('change', ['record', 'person', 'self_source', 'institution', 'unit', 'role', 'private',
                                  'education', 'different_endpoint', 'query', 'another_date', 'invented_day',
                                  'invalid_day', 'missing_month', 'future', 'before_window', 'bounds', 'wrong_field',
                                  'invalid_url', 'invalid_visibility'])
def test_date_cannot_be_borrowed_or_fabricated(change):
    entry, document = example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    if change == 'record':
        proof['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'person':
        record['sourceName'] = 'Another Person'
    elif change == 'self_source':
        record['source'] = '0000-0002-1111-1111'
    elif change == 'institution':
        record['affiliationName']['value'] = proof['school_name_quote'] = 'National Sun Yat-sen University'
    elif change == 'unit':
        entry['unit'] = 'CSE'
    elif change == 'role':
        entry['quote'] = 'Professor'
    elif change == 'private':
        record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'education':
        record['affiliationType']['value'] = 'education'
    elif change == 'different_endpoint':
        entry['url'] = 'https://orcid.org/0000-0002-6406-1983/public-record.json'
    elif change == 'query':
        entry['url'] += '?other=record'
    elif change == 'another_date':
        entry['dated_role_observation'] = dict(date='2018', date_quote='2018', kind='publication')
    elif change == 'invented_day':
        proof.update(date='2018-02-01', precision='day')
    elif change == 'invalid_day':
        record['endDate']['day'] = proof['date_components']['day'] = '30'
        proof.update(date='2018-02-30', precision='day')
    elif change == 'missing_month':
        record['endDate'].update(month='', day='1')
        proof['date_components'].update(month='', day='1')
    elif change == 'future':
        record['endDate']['year'] = proof['date_components']['year'] = '2027'
        proof['date'] = '2027-02'
    elif change == 'before_window':
        record['endDate']['year'] = proof['date_components']['year'] = '2015'
        proof['date'] = '2015-02'
    elif change == 'bounds':
        proof['start'] = '2017-04'
    elif change == 'wrong_field':
        proof['date_field'] = 'lastModified'
    elif change == 'invalid_url':
        entry['url'] = 'https://[invalid'
    elif change == 'invalid_visibility':
        record['visibility'] = ['PUBLIC']
    with pytest.raises(SystemExit):
        R.validate(entry, 'sysu', document=document)


def test_hand_reader_binds_original_url_hash_and_same_record_without_joined_date_quote():
    entry, document = example()
    raw = json.dumps(document).encode()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)', (entry['url'], 200, entry['sha256'], zlib.compress(raw), entry['observed']))
    checked = C.hand_evidence('sysu', db, entries=[entry])['ming li'][0]
    assert C.faculty_observed(checked) == '201802'
    assert checked['quote'] == 'Associate Professor'
    assert checked['structured_role_observation']['date_components'] == dict(year='2018', month='02', day='')
    db.execute('update live set fetched_at=?', ('2017-12-31T00:00:00',))
    with pytest.raises(SystemExit, match='retrieval must match its exact original receipt'):
        C.hand_evidence('sysu', db, entries=[entry])
    db.execute('update live set fetched_at=?', (entry['observed'],))
    db.execute('update live set url=?', ('https://example.org/same-bytes',))
    with pytest.raises(SystemExit, match='exact successful original URL/hash'):
        C.hand_evidence('sysu', db, entries=[entry])


def institution_example(mode="end"):
    entry, document = example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['departmentName']['value'] = None
    entry.update(unit='sysu', institution_context_only=True)
    entry['structured_role_observation'].update(format='orcid_self_entered_institution_employment_end',
                                               department_name_quote=None)
    if mode == 'start':
        entry['structured_role_observation'].update(format='orcid_self_entered_institution_employment_start',
            date_field='startDate', date='2017-04', precision='month',
            date_components=dict(year='2017', month='04', day=''))
    return entry, document


def cas_institute_example(mode='end'):
    entry, document = example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['affiliationName']['value'] = 'Chinese Academy of Sciences'
    record['departmentName']['value'] = 'Institute of Computing Technology'
    entry.update(unit='ICT', cas_institute_department_context_only=True)
    entry['structured_role_observation'].update(format=R.CAS_INSTITUTE_END,
        school_name_quote='Chinese Academy of Sciences', department_name_quote='Institute of Computing Technology')
    if mode == 'start':
        entry['structured_role_observation'].update(format=R.CAS_INSTITUTE_START,
            date_field='startDate', date='2017-04', precision='month',
            date_components=dict(year='2017', month='04', day=''))
    return entry, document


@pytest.mark.parametrize('mode', ['start', 'end'])
@pytest.mark.parametrize('institution', ['Chinese Academy of Sciences', '中国科学院'])
@pytest.mark.parametrize('unit,department', list(R.CAS_INSTITUTES.items()))
def test_cas_split_parent_and_named_institute_supply_only_the_exact_role_point(mode, institution, unit, department):
    entry, document = cas_institute_example(mode)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['affiliationName']['value'] = entry['structured_role_observation']['school_name_quote'] = institution
    record['departmentName']['value'] = entry['structured_role_observation']['department_name_quote'] = department
    entry['unit'] = unit
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'cas', document=document) == entry['structured_role_observation']
    assert (entry, document) == before
    assert C.faculty_observed(entry) == ('201704' if mode == 'start' else '201802')
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}


@pytest.mark.parametrize('institution', ['University of Chinese Academy of Sciences', 'CAS',
    'Chinese Academy of Social Sciences', 'Chinese Academy of Sciences; MIT', 'Sun Yat-sen University'])
def test_cas_split_format_cannot_expand_the_parent_institution(institution):
    entry, document = cas_institute_example()
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['affiliationName']['value'] = institution
    entry['structured_role_observation']['school_name_quote'] = institution
    with pytest.raises(SystemExit, match='CAS split-institute'):
        R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('change', ['another_school', 'unknown_institute', 'ucas_school', 'foreign_institute', 'foreign_qualifier',
    'wrong_unit', 'missing_institute', 'borrowed_institute', 'borrowed_date', 'different_person',
    'different_self_source', 'private_role', 'role_qualification', 'no_context', 'competing_context'])
@pytest.mark.parametrize('mode', ['start', 'end'])
def test_cas_split_format_cannot_borrow_or_broaden_its_named_role_context(change, mode):
    entry, document = cas_institute_example(mode)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    school = 'cas'
    if change == 'another_school': school = 'hust'
    elif change == 'unknown_institute': entry['unit'] = 'OTHER'
    elif change == 'ucas_school':
        entry['unit'] = 'UCASCS'
        record['departmentName']['value'] = proof['department_name_quote'] = 'School of Computer Science and Technology, UCAS'
    elif change == 'foreign_institute':
        entry['unit'] = 'CASIA'
        record['departmentName']['value'] = proof['department_name_quote'] = 'Shenyang Institute of Automation'
    elif change == 'foreign_qualifier':
        record['departmentName']['value'] = proof['department_name_quote'] = 'Institute of Computing Technology (Shanghai)'
    elif change == 'wrong_unit': entry['unit'] = 'ISCAS'
    elif change == 'missing_institute': record['departmentName']['value'] = None
    elif change == 'borrowed_institute':
        document['affiliationGroups']['EMPLOYMENT'].append(copy.deepcopy(document['affiliationGroups']['EMPLOYMENT'][0]))
        record['departmentName']['value'] = 'Institute of Software'
    elif change == 'borrowed_date':
        other = 'endDate' if mode == 'start' else 'startDate'
        proof.update(date_field=other, date_components=copy.deepcopy(record[other]))
    elif change == 'different_person': record['sourceName'] = 'Someone Else'
    elif change == 'different_self_source': record['source'] = '0000-0000-0000-0000'
    elif change == 'private_role': record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'role_qualification': record['roleTitle']['value'] = 'Visiting Associate Professor'
    elif change == 'no_context': entry.pop('cas_institute_department_context_only')
    elif change == 'competing_context': entry['institution_context_only'] = True
    with pytest.raises(SystemExit):
        R.validate(entry, school, document=document)


def test_cas_split_format_cannot_turn_an_added_charter_institute_into_scoped_cas(monkeypatch):
    entry, document = cas_institute_example()
    charter = copy.deepcopy(R.S.get('cas'))
    unit = next(u for u in charter['departments'] if u['code'] == 'ICT')
    unit['name'] = 'Shenyang Institute of Automation'
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['departmentName']['value'] = unit['name']
    entry['structured_role_observation']['department_name_quote'] = unit['name']
    monkeypatch.setattr(R.S, 'get', lambda school: charter)
    with pytest.raises(SystemExit, match='CAS split-institute'):
        R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('mode', ['start', 'end'])
@pytest.mark.parametrize('field', ['start', 'end', 'periods', 'employment_start', 'employment_end', 'faculty_period'])
def test_cas_split_role_point_never_exports_an_interval(mode, field):
    entry, document = cas_institute_example(mode)
    entry[field] = [] if field == 'periods' else ''
    with pytest.raises(SystemExit, match='cannot supply employment bounds'):
        R.validate(entry, 'cas', document=document)


def test_cas_split_hand_reader_replays_exact_original_receipt_and_preserves_role_qualifier():
    entry, document = cas_institute_example()
    role = 'Visiting Associate Professor'
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['roleTitle']['value'] = role
    entry.update(role=role, quote=role, ladder=False, appointment_rank='visiting')
    raw = json.dumps(document).encode()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)', (entry['url'], 200, entry['sha256'], zlib.compress(raw), entry['observed']))
    checked = C.hand_evidence('cas', db, entries=[entry])['ming li'][0]
    assert checked['quote'] == role and checked['appointment_rank'] == 'visiting' and checked['ladder'] is False
    assert C.faculty_observed(checked) == '201802'
    db.execute('update live set fetched_at=?', ('2026-12-13T00:00:00',))
    with pytest.raises(SystemExit, match='retrieval must match'):
        C.hand_evidence('cas', db, entries=[entry])


def test_existing_named_unit_format_still_rejects_a_generic_cas_parent_field():
    entry, document = cas_institute_example()
    entry['structured_role_observation']['format'] = 'orcid_self_entered_employment_end'
    with pytest.raises(SystemExit, match='named charter school'):
        R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('mode', ['start', 'end'])
def test_explicit_institution_only_end_keeps_unknown_department_and_one_point(mode):
    entry, document = institution_example(mode)
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'sysu', document=document)['date'] == ('2017-04' if mode == 'start' else '2018-02')
    assert (entry, document) == before
    assert C.faculty_observed(entry) == ('201704' if mode == 'start' else '201802')
    assert entry['structured_role_observation']['department_name_quote'] is None


@pytest.mark.parametrize('change', ['named_department', 'empty_department', 'missing_department',
                                  'malformed_department', 'invented_quote', 'named_unit',
                                  'missing_context_flag', 'false_context_flag'])
@pytest.mark.parametrize('mode', ['start', 'end'])
def test_institution_only_format_cannot_invent_or_erase_a_unit(change, mode):
    entry, document = institution_example(mode)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    if change == 'named_department':record['departmentName']['value'] = 'Computer Science'
    elif change == 'empty_department':record['departmentName']['value'] = ''
    elif change == 'missing_department':del record['departmentName']
    elif change == 'malformed_department':record['departmentName'] = 'Computer Science'
    elif change == 'invented_quote':entry['structured_role_observation']['department_name_quote'] = 'Computer Science'
    elif change == 'named_unit':entry['unit'] = 'SEIT'
    elif change == 'missing_context_flag':del entry['institution_context_only']
    elif change == 'false_context_flag':entry['institution_context_only'] = False
    with pytest.raises(SystemExit, match='institution-only'):
        R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('change', ['person', 'self_source', 'school', 'role', 'date', 'visibility', 'pointer', 'endpoint'])
@pytest.mark.parametrize('mode', ['start', 'end'])
def test_institution_only_format_retains_all_original_person_school_role_date_guards(change, mode):
    entry, document = institution_example(mode)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    if change == 'person':record['sourceName'] = 'Someone Else'
    elif change == 'self_source':record['source'] = '0000-0000-0000-0000'
    elif change == 'school':record['affiliationName']['value'] = 'National Sun Yat-sen University'
    elif change == 'role':record['roleTitle']['value'] = 'Visiting Professor'
    elif change == 'date':entry['structured_role_observation']['date'] = '2026-12'
    elif change == 'visibility':record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'pointer':entry['json_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'endpoint':entry['url'] = 'https://example.org/affiliationGroups.json'
    with pytest.raises(SystemExit):
        R.validate(entry, 'sysu', document=document)


def test_named_unit_format_still_rejects_original_null_department():
    entry, document = example()
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['departmentName']['value'] = None
    entry['structured_role_observation']['department_name_quote'] = None
    with pytest.raises(SystemExit, match='named charter unit'):
        R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('mode', ['start', 'end'])
def test_institution_only_format_requires_an_explicit_null_value_key(mode):
    entry, document = institution_example(mode)
    del document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['departmentName']['value']
    with pytest.raises(SystemExit, match='institution-only'):
        R.validate(entry, 'sysu', document=document)


@pytest.mark.parametrize('components,date,precision', [
    (dict(year='2024', month='07', day='01'), '2024-07-01', 'day'),
    (dict(year='2024', month='07', day=''), '2024-07', 'month'),
    (dict(year='2024', month='', day=''), '2024', 'year'),
])
def test_institution_start_keeps_only_original_precision_and_no_department(components, date, precision):
    entry, document = institution_example('start')
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['startDate'] = copy.deepcopy(components)
    record['endDate'] = dict(year='', month='', day='')
    entry['structured_role_observation'].update(date=date, precision=precision, date_components=components)
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'sysu', document=document) == entry['structured_role_observation']
    assert (entry, document) == before and C.faculty_observed(entry) == date.replace('-', '')
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}
    assert entry['unit'] == 'sysu' and entry['structured_role_observation']['department_name_quote'] is None


@pytest.mark.parametrize('field', ['start', 'end', 'valid_from', 'valid_to', 'periods',
    'employment_start', 'employment_end', 'start_date', 'end_date', 'faculty_period',
    'faculty_periods', 'appointment_start', 'appointment_end'])
def test_institution_start_cannot_supply_even_empty_interval_fields(field):
    entry, document = institution_example('start')
    entry[field] = [] if field.endswith('s') else ''
    with pytest.raises(SystemExit, match='cannot supply employment bounds'):
        R.validate(entry, 'sysu', document=document)


def test_institution_start_hand_reader_binds_exact_original_receipt_and_preserves_qualification():
    entry, document = institution_example('start')
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    record['roleTitle']['value'] = 'Visiting Associate Professor'
    entry.update(role='Visiting Associate Professor', quote='Visiting Associate Professor',
                 ladder=False, appointment_rank='visiting')
    raw = json.dumps(document).encode()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)',
               (entry['url'], 200, entry['sha256'], zlib.compress(raw), entry['observed']))
    checked = C.hand_evidence('sysu', db, entries=[entry])['ming li'][0]
    assert checked['quote'] == 'Visiting Associate Professor' and checked['appointment_rank'] == 'visiting'
    assert C.faculty_observed(checked) == '201704' and entry['institution_context_only'] is True
    assert checked['unit'] == 'sysu' and checked['structured_role_observation']['department_name_quote'] is None
    db.execute('update live set fetched_at=?', ('2026-12-13T00:00:00',))
    with pytest.raises(SystemExit, match='retrieval must match'):
        C.hand_evidence('sysu', db, entries=[entry])
    db.execute('update live set fetched_at=?', (entry['observed'],))
    db.execute('update live set url=?', ('https://example.org/same-bytes',))
    with pytest.raises(SystemExit, match='exact successful original URL/hash'):
        C.hand_evidence('sysu', db, entries=[entry])


@pytest.fixture
def partial_name_example(tmp_path, monkeypatch):
    oid = '0000-0002-6595-0950'
    xml = (b'<www key="homepages/95/4442-41"><author>Peng Wang 0041</author>'
           b'<title>Home Page</title><url>https://orcid.org/0000-0002-6595-0950</url></www>')
    public = dict(displayName='Peng ', names=dict(visibility=dict(visibility='PUBLIC'),
                  givenNames=dict(value='Peng'), familyName=None, creditName=None))
    raw = json.dumps(public).encode()
    xml_path = tmp_path / 'original-www.xml'
    xml_path.write_bytes(xml)
    monkeypatch.setattr(R.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(R, 'PARTIAL_NAME_XML_SHA', hashlib.sha256(xml).hexdigest())
    monkeypatch.setattr(R, 'PARTIAL_NAME_PUBLIC_SHA', hashlib.sha256(raw).hexdigest())
    pointer = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    parts = dict(year='2019', month='12', day='15')
    record = dict(source=oid, sourceName='Peng', visibility=dict(visibility='PUBLIC'),
                  affiliationType=dict(value='employment'), roleTitle=dict(value='Associate Professor'),
                  affiliationName=dict(value='Huazhong University of Science and Technology'),
                  departmentName=dict(value='State Key Laboratory of coal combustion'), startDate=parts)
    document = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation={}), dict(defaultAffiliation=record)]))
    entry = dict(name='Peng', unit='hust', url=f'https://orcid.org/{oid}/affiliationGroups.json',
        observed='2026-12-15T00:40:07', quote='Associate Professor', role='Associate Professor',
        ladder=True, appointment_rank='ladder', json_pointer=pointer, unmapped_department_context_only=True,
        source_role_observation_point='2019-12-15', structured_role_observation=dict(
            format=R.PARTIAL_NAME_START, record_pointer=pointer, source_orcid=oid, source_name='Peng',
            school_name_quote=record['affiliationName']['value'], department_name_quote=record['departmentName']['value'],
            date_field='startDate', date='2019-12-15', precision='day', date_components=copy.deepcopy(parts)),
        partial_name_www_ownership=dict(format='selected_original_www_to_same_public_partial_name_v1',
            selected_person_record='https://dblp.org/pid/95/4442-41',
            original_xml=dict(path=str(xml_path), sha256=R.PARTIAL_NAME_XML_SHA),
            public_record=dict(url=f'https://orcid.org/{oid}/public-record.json',
                               sha256=R.PARTIAL_NAME_PUBLIC_SHA, observed='2026-12-15T00:40:01')))
    db = sqlite3.connect(':memory:')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    source = entry['partial_name_www_ownership']['public_record']
    db.execute('insert into live values(?,?,?,?,?)', (source['url'], 200, source['sha256'], zlib.compress(raw), source['observed']))
    yield entry, document, db, public, xml_path
    db.close()


def test_partial_self_name_preserved_with_original_www_ownership_and_public_account(partial_name_example):
    entry, document, db, _, _ = partial_name_example
    before = copy.deepcopy((entry, document))
    result = R.validate(entry, 'hust', document=document, connection=db)
    assert result['source_name'] == 'Peng' and entry['name'] == 'Peng'
    assert result['date'] == '2019-12-15' and C.faculty_observed(entry) == '20191215'
    assert (entry, document) == before


@pytest.mark.parametrize('change', ['account', 'name', 'source_name', 'record', 'date', 'role', 'school',
    'unit', 'department', 'www_ref', 'www_sha', 'public_sha', 'receipt', 'status', 'bytes',
    'missing_proof', 'old_format', 'no_connection', 'outside_scratch', 'interval'])
def test_partial_name_cannot_borrow_another_actor_role_or_original(partial_name_example, change, tmp_path):
    entry, document, db, _, xml_path = partial_name_example
    point = entry['structured_role_observation']
    proof = entry['partial_name_www_ownership']
    if change == 'account': point['source_orcid'] = '0000-0002-1111-1111'
    elif change == 'name': entry['name'] = 'Peng Wang'
    elif change == 'source_name': point['source_name'] = 'Peng Wang'
    elif change == 'record': point['record_pointer'] = entry['json_pointer'] = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
    elif change == 'date':
        point.update(date='2020-12-15', date_components=dict(year='2020', month='12', day='15'))
        document['affiliationGroups']['EMPLOYMENT'][1]['defaultAffiliation']['startDate']['year'] = '2020'
    elif change == 'role': entry['role'] = entry['quote'] = 'Professor'
    elif change == 'school': point['school_name_quote'] = 'Another University'
    elif change == 'unit': entry['unit'] = 'CS'
    elif change == 'department': point['department_name_quote'] = 'Computer Science'
    elif change == 'www_ref': proof['selected_person_record'] = 'https://dblp.org/pid/95/4442-42'
    elif change == 'www_sha': proof['original_xml']['sha256'] = '0' * 64
    elif change == 'public_sha': proof['public_record']['sha256'] = '0' * 64
    elif change == 'receipt': db.execute("update live set fetched_at='2026-12-14T00:00:00'")
    elif change == 'status': db.execute('update live set status=404')
    elif change == 'bytes': xml_path.write_bytes(xml_path.read_bytes() + b' ')
    elif change == 'missing_proof': entry.pop('partial_name_www_ownership')
    elif change == 'old_format': point['format'] = 'orcid_self_entered_unmapped_department_employment_start'
    elif change == 'no_connection': db = None
    elif change == 'outside_scratch': proof['original_xml']['path'] = str(tmp_path.parent / 'not-private.xml')
    else: entry['end'] = '2026'
    with pytest.raises(SystemExit): R.validate(entry, 'hust', document=document, connection=db)


@pytest.mark.parametrize('change', ['author', 'link', 'key', 'duplicate_author', 'not_www', 'invalid_xml', 'entity'])
def test_partial_name_checks_xml_semantics_even_for_a_hash_verified_fragment(partial_name_example, monkeypatch, change):
    entry, document, db, _, path = partial_name_example
    raw = path.read_bytes()
    if change == 'author': raw = raw.replace(b'Peng Wang 0041', b'Another Person')
    elif change == 'link': raw = raw.replace(b'6595-0950', b'6595-0951')
    elif change == 'key': raw = raw.replace(b'4442-41', b'4442-42')
    elif change == 'duplicate_author': raw = raw.replace(b'</author>', b'</author><author>Other Person</author>')
    elif change == 'not_www': raw = raw.replace(b'www', b'article')
    elif change == 'invalid_xml': raw = raw[:-3]
    else: raw = b'<!DOCTYPE www [<!ENTITY actor "Peng">]>' + raw
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(R, 'PARTIAL_NAME_XML_SHA', digest)
    entry['partial_name_www_ownership']['original_xml']['sha256'] = digest
    with pytest.raises(SystemExit): R.validate(entry, 'hust', document=document, connection=db)


@pytest.mark.parametrize('change', ['given_name', 'family_name', 'display', 'private', 'missing_names', 'invalid_json', 'hash_mismatch'])
def test_partial_name_checks_public_literal_fields_and_original_bytes(partial_name_example, monkeypatch, change):
    entry, document, db, public, _ = partial_name_example
    if change == 'given_name': public['names']['givenNames']['value'] = 'Another'
    elif change == 'family_name': public['names']['familyName'] = dict(value='Wang')
    elif change == 'display': public['displayName'] = 'Peng Wang'
    elif change == 'private': public['names']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'missing_names': public.pop('names')
    raw = b'not JSON' if change == 'invalid_json' else json.dumps(public).encode()
    if change == 'hash_mismatch': raw += b' '
    else:
        digest = hashlib.sha256(raw).hexdigest()
        monkeypatch.setattr(R, 'PARTIAL_NAME_PUBLIC_SHA', digest)
        entry['partial_name_www_ownership']['public_record']['sha256'] = digest
        db.execute('update live set sha256=?', (digest,))
    db.execute('update live set raw_zlib=?', (zlib.compress(raw),))
    with pytest.raises(SystemExit): R.validate(entry, 'hust', document=document, connection=db)


def test_partial_name_new_mode_runs_through_native_hand_reader(partial_name_example):
    entry, document, db, _, _ = partial_name_example
    raw = json.dumps(document).encode()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    db.execute('create table captures (sha256 text,text text)')
    db.execute('insert into live values(?,?,?,?,?)', (entry['url'], 200, entry['sha256'], zlib.compress(raw), entry['observed']))
    checked = C.hand_evidence('hust', db, entries=[entry])['peng'][0]
    assert checked['quote'] == 'Associate Professor'
    assert checked['structured_role_observation']['source_name'] == 'Peng'
    assert C.faculty_observed(checked) == '20191215'
    assert not any(k in checked for k in ('start', 'end', 'years_listed', 'home_department'))


def test_generic_format_still_rejects_single_token_without_any_ownership_exception(partial_name_example):
    entry, document, db, _, _ = partial_name_example
    entry['structured_role_observation']['format'] = 'orcid_self_entered_unmapped_department_employment_start'
    entry.pop('partial_name_www_ownership')
    with pytest.raises(SystemExit, match='same explicitly named public self-entered'):
        R.validate(entry, 'hust', document=document, connection=db)
