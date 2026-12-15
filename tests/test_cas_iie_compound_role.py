import copy

import pytest

import cs_related_school as C
import school_config as S
import structured_role_observations as R


def example(kind):
    is_iie = kind == 'iie'
    oid = '0000-0002-0750-6923' if is_iie else '0000-0001-6801-0510'
    name = 'Tingwen Liu' if is_iie else 'Junliang Xing'
    institution = 'Institute of Information Engineering' if is_iie else 'Chinese Academy of Sciences'
    department = None if is_iie else 'National Laboratory of Pattern Recognition, Institute of Automation'
    components = dict(year='2021', month='10', day='31') if is_iie else dict(year='2022', month='02', day='28')
    field = 'startDate' if is_iie else 'endDate'
    pointer = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
    record = dict(source=oid, sourceName=name, visibility=dict(visibility='PUBLIC'),
                  affiliationType=dict(value='employment'), roleTitle=dict(value='Professor'),
                  affiliationName=dict(value=institution), departmentName=dict(value=department),
                  city=dict(value='Beijing'), country=dict(value='CN'),
                  disambiguationSource=dict(value='ROR'),
                  disambiguatedAffiliationSourceId=dict(value='https://ror.org/04r53se39'),
                  startDate=dict(year='2012', month='07', day='11'),
                  endDate=dict(year='', month='', day=''))
    record[field] = copy.deepcopy(components)
    date = '-'.join(components.values())
    proof = dict(format=R.CAS_IIE_ROR_START if is_iie else R.CAS_INSTITUTE_END,
                 record_pointer=pointer, source_orcid=oid, source_name=name,
                 school_name_quote=institution, department_name_quote=department,
                 date_field=field, date=date, precision='day', date_components=components)
    entry = dict(name=name, unit='IIE' if is_iie else 'CASIA',
                 url=f'https://orcid.org/{oid}/affiliationGroups.json', observed='2026-12-15T09:00:00',
                 quote='Professor', role='Professor', ladder=True, appointment_rank='ladder',
                 json_pointer=pointer, source_role_observation_point=date,
                 structured_role_observation=proof)
    if is_iie:
        entry['scoped_institute_identifier_context_only'] = True
        proof['scope_identifier'] = dict(source='ROR', identifier='https://ror.org/04r53se39',
                                        charter_unit='IIE', charter_openalex='I4210156404')
    else:
        entry['cas_institute_department_context_only'] = True
    return entry, dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)]))


@pytest.mark.parametrize('kind,point', [('iie', '20211031'), ('compound', '20220228')])
def test_source_precision_and_qualified_scope_are_single_points(kind, point):
    entry, document = example(kind)
    before = copy.deepcopy((entry, document))
    assert R.validate(entry, 'cas', document=document) == entry['structured_role_observation']
    assert (entry, document) == before
    assert C.faculty_observed(entry) == point
    assert set(C.dated_source_fields(entry)) == {'structured_role_observation', 'retrieved_at'}


@pytest.mark.parametrize('kind', ['iie', 'compound'])
@pytest.mark.parametrize('change', ['person', 'partial_name', 'account', 'private', 'role', 'pointer',
                                    'date', 'precision', 'date_field', 'other_school', 'bounds'])
def test_point_formats_keep_generic_person_role_date_and_interval_guards(kind, change):
    entry, document = example(kind)
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    school = 'cas'
    if change == 'person': entry['name'] = 'Another Person'
    elif change == 'partial_name': entry['name'] = record['sourceName'] = proof['source_name'] = 'Tingwen'
    elif change == 'account': record['source'] = '0000-0001-1111-1111'
    elif change == 'private': record['visibility']['visibility'] = 'PRIVATE'
    elif change == 'role': entry['role'] = entry['quote'] = 'Associate Professor'
    elif change == 'pointer': proof['record_pointer'] = '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
    elif change == 'date': proof['date_components']['year'] = '2025'
    elif change == 'precision': proof['precision'] = 'month'
    elif change == 'date_field': proof['date_field'] = 'endDate' if kind == 'iie' else 'startDate'
    elif change == 'other_school': school = 'hust'
    else: entry['periods'] = []
    with pytest.raises(SystemExit): R.validate(entry, school, document=document)


@pytest.mark.parametrize('change', ['foreign_ror', 'parent_ror', 'identifier_source', 'proof_identifier',
    'wrong_unit', 'named_department', 'missing_department', 'institution', 'city', 'country',
    'missing_context', 'borrowed_context', 'wrong_format'])
def test_iie_scope_cannot_borrow_an_institute_or_parent_identity(change):
    entry, document = example('iie')
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    proof = entry['structured_role_observation']
    if change == 'foreign_ror': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/033dfsn42'
    elif change == 'parent_ror': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/034t30j35'
    elif change == 'identifier_source': record['disambiguationSource']['value'] = 'RINGGOLD'
    elif change == 'proof_identifier': proof['scope_identifier']['identifier'] = 'https://ror.org/033dfsn42'
    elif change == 'wrong_unit': entry['unit'] = 'ISCAS'
    elif change == 'named_department': record['departmentName']['value'] = 'Computer Science'
    elif change == 'missing_department': del record['departmentName']
    elif change == 'institution': record['affiliationName']['value'] = proof['school_name_quote'] = 'Institute of Software'
    elif change == 'city': record['city']['value'] = 'Shanghai'
    elif change == 'country': record['country']['value'] = 'US'
    elif change == 'missing_context': del entry['scoped_institute_identifier_context_only']
    elif change == 'borrowed_context': entry['institution_context_only'] = True
    else: proof['format'] = R.CAS_ISCAS_ROR_START
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('change', ['remove_note', 'remove_unit', 'remove_lineage'])
def test_iie_identifier_must_still_match_the_current_charter(monkeypatch, change):
    entry, document = example('iie')
    charter = copy.deepcopy(S.get('cas'))
    if change == 'remove_note': charter['ids']['ids_note'] = ''
    elif change == 'remove_unit': charter['departments'] = [d for d in charter['departments'] if d['code'] != 'IIE']
    else: charter['ids']['openalex'].remove('I4210156404')
    monkeypatch.setattr(S, 'get', lambda school: charter)
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('department', ['National Laboratory of Pattern Recognition', 'NLPR',
    'NLPR, Institute of Automation', 'Other Laboratory, Institute of Automation',
    'National Laboratory of Pattern Recognition, Shenyang Institute of Automation'])
def test_compound_department_requires_the_exact_named_subunit_and_scoped_institute(department):
    entry, document = example('compound')
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['departmentName']['value'] = department
    entry['structured_role_observation']['department_name_quote'] = department
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)


def test_compound_department_does_not_expand_a_generic_parent_school():
    entry, document = example('compound')
    institution = 'University of Chinese Academy of Sciences'
    document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']['affiliationName']['value'] = institution
    entry['structured_role_observation']['school_name_quote'] = institution
    with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)


@pytest.mark.parametrize('change', [None, 'other_institute', 'parent', 'grid', 'named_department',
                                   'wrong_unit', 'wrong_proof'])
def test_exact_ict_ror_point_never_borrows_a_parent_other_institute_or_grid(change):
    entry, document = example('iie')
    proof = entry['structured_role_observation']
    record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
    entry['name'] = record['sourceName'] = proof['source_name'] = 'Sheng Sun'
    entry['unit'] = 'ICT'
    record['affiliationName']['value'] = proof['school_name_quote'] = 'Institute of Computing Technology'
    proof['format'] = R.CAS_ICT_ROR_START
    proof['scope_identifier'] = dict(source='ROR', identifier='https://ror.org/0090r4d87',
                                     charter_unit='ICT', charter_openalex='I4210090176')
    record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/0090r4d87'
    if change == 'other_institute': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/04r53se39'
    elif change == 'parent': record['disambiguatedAffiliationSourceId']['value'] = 'https://ror.org/034t30j35'
    elif change == 'grid':
        record['disambiguationSource']['value'] = 'GRID'
        record['disambiguatedAffiliationSourceId']['value'] = 'grid.424936.e'
    elif change == 'named_department': record['departmentName']['value'] = proof['department_name_quote'] = 'High Throughput computing Center'
    elif change == 'wrong_unit': entry['unit'] = 'IIE'
    elif change == 'wrong_proof': proof['scope_identifier']['charter_openalex'] = 'I4210156404'
    if change:
        with pytest.raises(SystemExit): R.validate(entry, 'cas', document=document)
    else:
        before = copy.deepcopy((entry, document))
        assert R.validate(entry, 'cas', document=document) == proof and (entry, document) == before
