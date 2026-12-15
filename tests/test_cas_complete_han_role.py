import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import cs_related_school as C
import school_config as S
import structured_role_observations as R


def example():
    oid = '0000-0001-9747-391X'
    public = dict(displayName='张启超', names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='启超'), familyName=dict(value='张'), creditName=dict(value='张启超')))
    ref = dict(url=f'https://orcid.org/{oid}/public-record.json', observed='2026-12-15T08:18:21')
    raw = json.dumps(public, ensure_ascii=False).encode()
    ref['sha256'] = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table live(url text,sha256 text,status integer,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)',
               (ref['url'], ref['sha256'], 200, zlib.compress(raw), ref['observed']))
    pointer = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    record = dict(source=oid, sourceName='张启超', visibility=dict(visibility='PUBLIC'),
        affiliationType=dict(value='employment'), roleTitle=dict(value='Associate Professor'),
        affiliationName=dict(value='Institute of Automation Chinese Academy of Sciences'),
        departmentName=dict(value=None), startDate=dict(year='2019', month='10', day='01'),
        endDate=dict(year='', month='', day=''))
    document = dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=dict(sourceName='Other Person')),
                                                    dict(defaultAffiliation=record)]))
    entry = dict(name='张启超', unit='CASIA', url=f'https://orcid.org/{oid}/affiliationGroups.json',
        observed='2026-12-15T08:18:27', quote='Associate Professor', role='Associate Professor',
        ladder=True, appointment_rank='ladder', json_pointer=pointer,
        source_role_observation_point='2019-10-01', complete_han_institute_context_only=True,
        structured_role_observation=dict(format=R.CAS_COMPLETE_HAN_START,
            record_pointer=pointer, source_orcid=oid, source_name='张启超',
            school_name_quote=record['affiliationName']['value'], department_name_quote=None,
            date_field='startDate', date='2019-10-01', precision='day',
            date_components=dict(year='2019', month='10', day='01'),
            complete_han_identity=dict(format='same_account_public_complete_han_name_v1', public_record=ref)))
    return entry, document, public, db


def replace_public(entry, public, db):
    ref = entry['structured_role_observation']['complete_han_identity']['public_record']
    raw = json.dumps(public, ensure_ascii=False).encode()
    ref['sha256'] = hashlib.sha256(raw).hexdigest()
    db.execute('update live set sha256=?,raw_zlib=?', (ref['sha256'], zlib.compress(raw)))


def test_full_han_point_is_literal_and_does_not_bind_an_english_bibliography():
    entry, document, public, db = example()
    before = copy.deepcopy((entry, document, public))
    point = R.validate(entry, 'cas', document=document, connection=db)
    assert point == entry['structured_role_observation'] and (entry, document, public) == before
    assert point['source_name'] == '张启超' and C.faculty_observed(entry) == '20191001'
    assert C.dated_source_fields(entry)['structured_role_observation']['complete_han_identity'] == point['complete_han_identity']
    assert 'Qichao' not in json.dumps(point) and 'openalex' not in point and 'dblp' not in point
    assert point['department_name_quote'] is None


@pytest.mark.parametrize('change', ['private', 'missing_given', 'missing_family', 'missing_credit',
    'surname_credit', 'different_full_name', 'latin_given', 'display_name', 'traditional_conversion'])
def test_actual_public_full_name_is_required_without_romanization(change):
    entry, document, public, db = example()
    names = public['names']
    if change == 'private': names['visibility']['visibility'] = 'PRIVATE'
    elif change == 'missing_given': names['givenNames'] = None
    elif change == 'missing_family': names['familyName'] = None
    elif change == 'missing_credit': names['creditName'] = None
    elif change == 'surname_credit': names['creditName']['value'] = public['displayName'] = '张'
    elif change == 'different_full_name':
        names['givenNames']['value'] = '晓'; names['familyName']['value'] = '王'
        names['creditName']['value'] = public['displayName'] = '王晓'
    elif change == 'latin_given': names['givenNames']['value'] = 'Qichao'
    elif change == 'display_name': public['displayName'] = 'Qichao Zhang'
    else:
        entry['name'] = entry['structured_role_observation']['source_name'] = '張啟超'
        document['affiliationGroups']['EMPLOYMENT'][1]['defaultAffiliation']['sourceName'] = '張啟超'
    replace_public(entry, public, db)
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document, connection=db)


@pytest.mark.parametrize('change', ['no_connection', 'wrong_public_account', 'wrong_hash', 'wrong_observed',
    'not_success', 'corrupt_original', 'english_entry', 'partial_entry', 'wrong_self_source',
    'private_employment', 'wrong_role', 'wrong_pointer', 'borrowed_year', 'end_date', 'interval',
    'wrong_school', 'wrong_unit', 'parent_only', 'foreign_institute', 'erased_department',
    'missing_department', 'missing_context', 'borrowed_context', 'generic_format', 'extra_identity_field'])
def test_no_account_scope_role_date_or_provider_identity_borrowing(change):
    entry, document, public, db = example()
    proof = entry['structured_role_observation']; ref = proof['complete_han_identity']['public_record']
    record = document['affiliationGroups']['EMPLOYMENT'][1]['defaultAffiliation']
    school = 'cas'
    if change == 'no_connection': db = None
    elif change == 'wrong_public_account': ref['url'] = 'https://orcid.org/0000-0001-1111-1111/public-record.json'
    elif change == 'wrong_hash': ref['sha256'] = '0' * 64
    elif change == 'wrong_observed': ref['observed'] = '2026-12-14T08:18:21'
    elif change == 'not_success': db.execute('update live set status=403')
    elif change == 'corrupt_original': db.execute('update live set raw_zlib=?', (zlib.compress(b'{}'),))
    elif change == 'english_entry': entry['name'] = proof['source_name'] = record['sourceName'] = 'Qichao Zhang'
    elif change == 'partial_entry': entry['name'] = proof['source_name'] = record['sourceName'] = '张'
    elif change == 'wrong_self_source': record['source'] = '0000-0001-1111-1111'
    elif change == 'private_employment': record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'wrong_role': entry['role'] = entry['quote'] = 'Professor'
    elif change == 'wrong_pointer': proof['record_pointer'] = entry['json_pointer'] = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
    elif change == 'borrowed_year': proof['date_components']['year'] = '2026'
    elif change == 'end_date': proof['date_field'] = 'endDate'
    elif change == 'interval': entry['periods'] = []
    elif change == 'wrong_school': school = 'hust'
    elif change == 'wrong_unit': entry['unit'] = 'ISCAS'
    elif change == 'parent_only': record['affiliationName']['value'] = proof['school_name_quote'] = 'Chinese Academy of Sciences'
    elif change == 'foreign_institute': record['affiliationName']['value'] = proof['school_name_quote'] = 'Shenyang Institute of Automation Chinese Academy of Sciences'
    elif change == 'erased_department': record['departmentName']['value'] = 'NLPR'
    elif change == 'missing_department': del record['departmentName']
    elif change == 'missing_context': del entry['complete_han_institute_context_only']
    elif change == 'borrowed_context': entry['institution_context_only'] = True
    elif change == 'generic_format': proof['format'] = 'orcid_self_entered_institution_employment_start'
    else: proof['complete_han_identity']['english_alias'] = 'Qichao Zhang'
    with pytest.raises(SystemExit): R.validate(entry, school, document=document, connection=db)


@pytest.mark.parametrize('change', ['not_computing', 'not_full', 'missing_unit'])
def test_census_computing_unit_context_is_checked_against_charter(monkeypatch, change):
    entry, document, public, db = example()
    charter = copy.deepcopy(S.get('cas'))
    if change == 'not_computing': charter['census']['computing_departments'].remove('CASIA')
    elif change == 'not_full': next(d for d in charter['departments'] if d['code'] == 'CASIA')['coverage'] = 'affiliated'
    else: charter['departments'] = [d for d in charter['departments'] if d['code'] != 'CASIA']
    monkeypatch.setattr(S, 'get', lambda school: charter)
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document, connection=db)


def test_complete_han_institute_retains_unmapped_department_without_a_home_mapping():
    entry, document, public, db = example()
    document['affiliationGroups']['EMPLOYMENT'][1]['defaultAffiliation']['departmentName']['value'] = 'NLPR'
    entry['structured_role_observation']['department_name_quote'] = 'NLPR'
    point = R.validate(entry, 'cas', document=document, connection=db)
    assert point['department_name_quote'] == 'NLPR' and entry['unit'] == 'CASIA'
    assert 'home_department' not in point and 'english_alias' not in point


def test_complete_han_ict_source_preserves_its_literal_named_cas_label():
    entry, document, public, db = example()
    record = document['affiliationGroups']['EMPLOYMENT'][1]['defaultAffiliation']
    entry['unit'] = 'ICT'
    label = 'Institute of Computing Technology (ICT), CAS China'
    record['affiliationName']['value'] = entry['structured_role_observation']['school_name_quote'] = label
    assert R.validate(entry, 'cas', document=document, connection=db)['school_name_quote'] == label
    wrong = 'Institute of Computing Technology (Shenyang), CAS China'
    record['affiliationName']['value'] = entry['structured_role_observation']['school_name_quote'] = wrong
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document, connection=db)
