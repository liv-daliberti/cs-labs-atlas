import copy

import pytest

import cs_related_school as C
import school_config as S
import structured_role_observations as R


def example():
    oid = '0009-0008-4305-0290'
    pointer = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
    record = dict(source=oid, sourceName='Qing Xia', visibility=dict(visibility='PUBLIC'),
                  affiliationType=dict(value='employment'), roleTitle=dict(value='Associate Professor'),
                  affiliationName=dict(value='Institute of Software'), departmentName=dict(value=None),
                  city=dict(value='Beijing'), country=dict(value='CN'),
                  disambiguationSource=dict(value='ROR'),
                  disambiguatedAffiliationSourceId=dict(value='https://ror.org/033dfsn42'),
                  startDate=dict(year='2024', month='11', day='01'),
                  endDate=dict(year='', month='', day=''))
    entry = dict(name='Qing Xia', unit='ISCAS', url=f'https://orcid.org/{oid}/affiliationGroups.json',
                 observed='2026-12-15T05:50:16', quote='Associate Professor', role='Associate Professor',
                 ladder=True, appointment_rank='ladder', json_pointer=pointer,
                 source_role_observation_point='2024-11-01', scoped_institute_identifier_context_only=True,
                 structured_role_observation=dict(format=R.CAS_ISCAS_ROR_START, record_pointer=pointer,
                     source_orcid=oid, source_name='Qing Xia', school_name_quote='Institute of Software',
                     department_name_quote=None, date_field='startDate', date='2024-11-01', precision='day',
                     date_components=dict(year='2024', month='11', day='01'),
                     scope_identifier=dict(source='ROR', identifier='https://ror.org/033dfsn42',
                         charter_unit='ISCAS', charter_openalex='I4210128818')))
    return entry, dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)]))


def test_literal_identifier_observes_only_one_scoped_role_point():
    entry, document = example()
    before = copy.deepcopy((entry, document))
    point = R.validate(entry, 'cas', document=document)
    assert (entry, document) == before and point == entry['structured_role_observation']
    assert point['school_name_quote'] == 'Institute of Software' and point['department_name_quote'] is None
    assert C.faculty_observed(entry) == '20241101'
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}
    assert 'faculty_periods' not in point


@pytest.mark.parametrize('change', ['foreign_ror', 'parent_ror', 'id_source', 'missing_identifier',
    'missing_department', 'named_department', 'changed_institution', 'foreign_city', 'foreign_country',
    'borrowed_identifier_proof', 'wrong_unit', 'missing_context', 'invented_department_context',
    'wrong_person', 'partial_person', 'wrong_account', 'private', 'role_upgrade', 'wrong_pointer',
    'foreign_date', 'invented_precision', 'wrong_field', 'other_school'])
def test_no_foreign_identifier_person_role_date_or_department_borrowing(change):
    entry, document = example()
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    school = 'cas'
    if change == 'foreign_ror': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/04r53se39'
    elif change == 'parent_ror': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/034t30j35'
    elif change == 'id_source': record['disambiguationSource']['value'] = 'GRID'
    elif change == 'missing_identifier': del record['disambiguatedAffiliationSourceId']
    elif change == 'missing_department': del record['departmentName']
    elif change == 'named_department': record['departmentName']['value'] = 'Computer Science'
    elif change == 'changed_institution': record['affiliationName']['value'] = proof['school_name_quote'] = 'Institute of Applied Software'
    elif change == 'foreign_city': record['city']['value'] = 'Guangzhou'
    elif change == 'foreign_country': record['country']['value'] = 'US'
    elif change == 'borrowed_identifier_proof': proof['scope_identifier']['identifier'] = 'https://ror.org/034t30j35'
    elif change == 'wrong_unit': entry['unit'] = 'ICT'
    elif change == 'missing_context': del entry['scoped_institute_identifier_context_only']
    elif change == 'invented_department_context': entry['institution_context_only'] = True
    elif change == 'wrong_person': record['sourceName'] = 'Another Person'
    elif change == 'partial_person': entry['name'] = record['sourceName'] = proof['source_name'] = 'Qing'
    elif change == 'wrong_account': record['source'] = '0000-0001-1111-1111'
    elif change == 'private': record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'role_upgrade': entry['quote'] = entry['role'] = 'Professor'
    elif change == 'wrong_pointer': proof['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'foreign_date': proof['date_components'] = dict(year='2025', month='11', day='01')
    elif change == 'invented_precision': proof['precision'] = 'month'
    elif change == 'wrong_field': proof['date_field'] = 'endDate'
    else: school = 'hust'
    with pytest.raises(SystemExit): R.validate(entry, school, document=document)


@pytest.mark.parametrize('field', ['start', 'end', 'periods', 'faculty_periods', 'employment_start', 'employment_end'])
def test_identifier_does_not_create_an_appointment_interval(field):
    entry, document = example()
    entry[field] = [] if field.endswith('s') else ''
    with pytest.raises(SystemExit, match='cannot supply employment bounds'):
        R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('change', ['remove_note', 'remove_institute', 'remove_lineage', 'excluded_institution'])
def test_identity_is_checked_against_current_scoped_charter(monkeypatch, change):
    entry, document = example()
    charter = copy.deepcopy(S.get('cas'))
    if change == 'remove_note': charter['ids']['ids_note'] = ''
    elif change == 'remove_institute': charter['departments'] = [d for d in charter['departments'] if d['code'] != 'ISCAS']
    elif change == 'remove_lineage': charter['ids']['openalex'].remove('I4210128818')
    else: charter['affiliation']['excluded_regex'] = 'Institute of Software'
    monkeypatch.setattr(S, 'get', lambda school: charter)
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)


def test_generic_abbreviated_institution_still_needs_the_normal_school_guard():
    entry, document = example()
    del entry['scoped_institute_identifier_context_only']
    entry['unit'] = 'cas'
    entry['institution_context_only'] = True
    entry['structured_role_observation']['format'] = 'orcid_self_entered_institution_employment_start'
    del entry['structured_role_observation']['scope_identifier']
    with pytest.raises(SystemExit, match='named charter school'):
        R.validate(entry, 'cas', document=document)


def test_generic_reader_cannot_carry_the_distinct_identifier_flag():
    entry, document = example()
    entry['structured_role_observation']['format'] = R.CAS_INSTITUTE_START
    del entry['structured_role_observation']['scope_identifier']
    with pytest.raises(SystemExit, match='distinct bounded format'):
        R.validate(entry, 'cas', document=document)
