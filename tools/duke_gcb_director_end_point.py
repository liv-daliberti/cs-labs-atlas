"""A retrospective Duke research-team directorship at its literal employment end.

The same owned account describes the former team responsibility and explicitly
dates the matching Director role. Neither its current employer nor the earlier
episode start becomes a Duke PI point or an employment calendar.
"""
import copy
import json

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'orcid_owned_duke_gcb_research_director_employment_end_v1'
KIND = 'academic_research_group_leadership'
NAME = 'Hilmar Lapp'
ORCID = '0000-0001-9107-0714'
ROLE = 'Director of Informatics'
SCHOOL = 'Duke University'
DEPARTMENT = 'Center for Genomic and Computational Biology'
POINTER = '/affiliationGroups/EMPLOYMENT/3/defaultAffiliation'
EMP = dict(url=f'https://orcid.org/{ORCID}/affiliationGroups.json',
           sha256='07d3d0f8770ee8b8b3a99c837af5e7c7cfa63b5e69571fc0d3b5f87688c19458',
           observed='2026-12-15T18:14:02')
PUBLIC = dict(url=f'https://orcid.org/{ORCID}/public-record.json',
              sha256='0c791a00b4a63f0eea24220ea97130629aee82fd45f8534ff42941a4c320aeae',
              observed='2026-12-15T18:13:56')
LEADERSHIP = ("Prior to joining Neuromatch, I led the informatics team at Duke's Center "
              'for Genomic and Computational Biology (GCB).')
START = dict(year='2014', month='06', day='01')
END = dict(year='2025', month='09', day='30')
POINT = dict(date='2025-09-30', precision='day', kind='same_owned_employment_end')
STRUCTURED = dict(format='orcid_self_entered_unmapped_department_employment_end',
                  record_pointer=POINTER, source_orcid=ORCID, source_name=NAME,
                  school_name_quote=SCHOOL, department_name_quote=DEPARTMENT,
                  date_field='endDate', date=POINT['date'], precision='day',
                  date_components=END)


def validate(key, entry, connection, proof):
    """Bind the past GCB team statement only to the matching source role endpoint."""
    from academic_research_responsibility import original
    from structured_role_observations import validate as structured_role

    def fail(reason):
        raise SystemExit('Duke GCB historical director end point: ' + reason)

    fields = {'format', 'source_name', 'owned_public_record', 'employment_record_pointer',
              'leadership_quote', 'qualified_role', 'scoped_research_team', 'point'}
    if (key != 'duke' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof.get('source_name') != NAME
            or proof.get('owned_public_record') != PUBLIC
            or proof.get('employment_record_pointer') != POINTER
            or proof.get('leadership_quote') != LEADERSHIP
            or proof.get('qualified_role') != ROLE
            or proof.get('scoped_research_team') != DEPARTMENT
            or proof.get('point') != POINT or entry.get('name') != NAME
            or entry.get('unit') != key or entry.get('role') != ROLE
            or entry.get('quote') != ROLE or entry.get('json_pointer') != POINTER
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'other'
            or entry.get('unmapped_department_context_only') is not True
            or entry.get('structured_role_observation') != STRUCTURED
            or entry.get('source_role_observation_point') != POINT['date']
            or {k: entry.get(k) for k in EMP} != EMP
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or entry.get('lab_units') not in (None, [])
            or any(k in entry for k in ('dated_role_observation', 'historical_appointment',
                'research_group_leadership', 'qualified_academic_professorship',
                'academic_project_leadership', 'doctoral_research_mentorship',
                'teaching_role_observation', 'current_project_evidence', 'project_identifier',
                'source_asserted_grant_period', 'appointment_overlap_supported_years'))):
        fail('needs this exact historical endpoint, original other rank and separate source receipts')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('the PI basis must retain the same qualified research-team responsibility')
    try:
        public = json.loads(original(connection, PUBLIC))
        employment = json.loads(original(connection, EMP))
        names = public['names']
        biography = public['biography']
        text = biography['biography']['value']
        role = employment['affiliationGroups']['EMPLOYMENT'][3]['defaultAffiliation']
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise SystemExit('Duke GCB historical director end point: invalid exact owned originals') from exc
    if not all(isinstance(value, dict) for value in (names, biography, role)):
        fail('needs original name, biography and employment objects')
    if (public.get('displayName') != NAME or (names.get('visibility') or {}).get('visibility') != 'PUBLIC'
            or (names.get('givenNames') or {}).get('value') != 'Hilmar'
            or (names.get('familyName') or {}).get('value') != 'Lapp'
            or (biography.get('visibility') or {}).get('visibility') != 'PUBLIC'
            or not isinstance(text, str) or text.count(LEADERSHIP) != 1):
        fail('needs the complete named public account and its literal retrospective Duke team statement')
    for field, expected in (('startDate', START), ('endDate', END)):
        if not isinstance(role.get(field), dict) or any(role[field].get(k) != v for k, v in expected.items()):
            fail('the matching role must retain its actual source episode endpoints')
    if structured_role(entry, key, document=employment, connection=connection) != STRUCTURED:
        fail('the dated role must be this same named self-entered Duke GCB employment end')
    return copy.deepcopy(proof)
