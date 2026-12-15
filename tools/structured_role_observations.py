"""One dated observation from an original, self-entered ORCID employment object.

The date is structured data, never an invented quotation or employment interval.
The hand reader supplies the exact successful URL/hash-verified JSON document.
"""
import copy
import datetime
import re
from urllib.parse import urlsplit

import school_config as S


CAS_INSTITUTE_START = 'orcid_self_entered_cas_institute_department_employment_start'
CAS_INSTITUTE_END = 'orcid_self_entered_cas_institute_department_employment_end'
CAS_INSTITUTES = {
    'ICT': 'Institute of Computing Technology',
    'ISCAS': 'Institute of Software',
    'CASIA': 'Institute of Automation',
    'IIE': 'Institute of Information Engineering',
}


def validate(entry, school, *, document):
    proof = entry.get('structured_role_observation')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry.get('name', 'faculty')}: structured role observation {reason}")

    fields = {'format', 'record_pointer', 'source_orcid', 'source_name', 'school_name_quote',
              'department_name_quote', 'date_field', 'date', 'precision', 'date_components'}
    if (not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') not in {'orcid_self_entered_employment_end',
                                          'orcid_self_entered_employment_start',
                                          'orcid_self_entered_institution_employment_start',
                                          'orcid_self_entered_institution_employment_end',
                                          'orcid_self_entered_unmapped_department_employment_start',
                                          'orcid_self_entered_unmapped_department_employment_end',
                                          CAS_INSTITUTE_START, CAS_INSTITUTE_END}
            or any(field in entry for field in ('historical_appointment', 'dated_listing',
                   'dated_roster', 'dated_role_observation'))):
        fail('needs one supported structured observation, without another date mode or bounds')
    if proof['format'] in {'orcid_self_entered_employment_start',
                           'orcid_self_entered_institution_employment_start',
                           'orcid_self_entered_unmapped_department_employment_start',
                           'orcid_self_entered_unmapped_department_employment_end',
                           CAS_INSTITUTE_START, CAS_INSTITUTE_END} and any(
            field in entry for field in ('start', 'end', 'valid_from', 'valid_to', 'periods',
                'employment_start', 'employment_end', 'start_date', 'end_date',
                'faculty_period', 'faculty_periods', 'appointment_start', 'appointment_end')):
        fail('this role observation cannot supply employment bounds or an interval')
    pointer = proof.get('record_pointer')
    match = re.fullmatch(r'/affiliationGroups/EMPLOYMENT/(0|[1-9]\d*)/defaultAffiliation', pointer or '')
    if not match or pointer != entry.get('json_pointer'):
        fail('needs the exact same employment-record JSON pointer as the role quote')
    oid = proof.get('source_orcid')
    try:
        url = urlsplit(entry.get('url') or '')
    except ValueError:
        fail('needs a valid original endpoint URL')
    if (not isinstance(oid, str) or not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', oid)
            or url.scheme != 'https' or url.netloc != 'orcid.org'
            or url.path != '/' + oid + '/affiliationGroups.json' or url.query or url.fragment):
        fail('needs the exact original ORCID employment endpoint and self-source identifier')
    try:
        record = document['affiliationGroups']['EMPLOYMENT'][int(match[1])]['defaultAffiliation']
    except (TypeError, KeyError, IndexError):
        fail('employment object is absent from the verified original JSON')
    if not isinstance(record, dict):
        fail('needs an original employment object')

    def value(field):
        obj = record.get(field)
        return obj.get('value') if isinstance(obj, dict) else None

    name = proof.get('source_name')
    visibility = record.get('visibility')
    if (not isinstance(name, str) or len(name.split()) < 2 or name != entry.get('name')
            or record.get('sourceName') != name or record.get('source') != oid
            or not isinstance(visibility, dict) or visibility.get('visibility') != 'PUBLIC'
            or value('affiliationType') != 'employment'):
        fail('needs the same explicitly named public self-entered employment record')
    role = value('roleTitle')
    if not isinstance(role, str) or not role.strip() or role != entry.get('quote') or role != entry.get('role'):
        fail('literal role title must remain exactly the same original value')
    institution = proof.get('school_name_quote')
    cas_institute = proof['format'] in {CAS_INSTITUTE_START, CAS_INSTITUTE_END}
    excluded = S.field(S.get(school), 'affiliation.excluded_regex', '')
    if (not isinstance(institution, str) or institution != value('affiliationName')
            or (not cas_institute and not S.aff_rx(school).search(institution))
            or (excluded and re.search(excluded, institution, re.I))):
        fail('needs the named charter school in this same employment object')
    department = proof.get('department_name_quote')
    charter = S.get(school)
    units = {unit['code']: unit for unit in (charter.get('departments') or []) + (charter.get('affiliated_units') or [])}
    unit = units.get(entry.get('unit'))
    normalize = lambda text: re.sub(r'\W+', '', re.sub(r'\([^)]*\)', '', text)).casefold()
    if cas_institute:
        # CAS is a scoped federation, not every institute or UCAS school. This
        # format accepts only its four named charter institutes, with the exact
        # parent academy and institute stored in this same employment object.
        expected = CAS_INSTITUTES.get(entry.get('unit'))
        institute_key = lambda text: re.sub(r'\W+', '', text).casefold()
        if (school != 'cas' or institution not in {'Chinese Academy of Sciences', '中国科学院'}
                or expected is None or unit is None
                or normalize(unit.get('name') or '') != normalize(expected)
                or not isinstance(department, str) or department != value('departmentName')
                or institute_key(department) != institute_key(expected)
                or entry.get('cas_institute_department_context_only') is not True
                or any(field in entry for field in ('institution_context_only', 'unmapped_department_context_only'))):
            fail('CAS split-institute format needs the exact academy and named scoped charter institute in one record')
    elif proof['format'] in {'orcid_self_entered_institution_employment_end',
                           'orcid_self_entered_institution_employment_start'}:
        # This separate format observes only the institution. It cannot supply
        # a department, fill an absent home unit or be used for a named unit.
        original_department = record.get('departmentName')
        if (not isinstance(original_department, dict) or 'value' not in original_department
                or original_department['value'] is not None
                or department is not None or entry.get('unit') != school
                or entry.get('institution_context_only') is not True):
            fail('institution-only format needs the explicit original null department and school-only context')
    elif proof['format'] in {'orcid_self_entered_unmapped_department_employment_start',
                            'orcid_self_entered_unmapped_department_employment_end'}:
        # Preserve a literal source department without inventing a charter-unit
        # mapping. This school-level point must not erase the original unit.
        if (entry.get('unit') != school or entry.get('unmapped_department_context_only') is not True
                or not isinstance(department, str) or not department.strip()
                or department != value('departmentName')
                or any(normalize(department) == normalize(u.get('name') or '') for u in units.values())):
            fail('unmapped-department format needs the literal unregistered department and school-only context')
    elif (not isinstance(department, str) or not department.strip() or department != value('departmentName')
          or unit is None or normalize(department) != normalize(unit.get('name') or '')):
        fail('needs the exact named charter unit in the same employment object')
    expected_field = ('startDate' if proof['format'] in {'orcid_self_entered_employment_start',
        'orcid_self_entered_institution_employment_start',
        'orcid_self_entered_unmapped_department_employment_start', CAS_INSTITUTE_START} else 'endDate')
    if proof.get('date_field') != expected_field:
        fail('the explicit observation format must select its same original role date field')
    components = proof.get('date_components')
    source_date = record.get(expected_field)
    if (not isinstance(components, dict) or set(components) != {'year', 'month', 'day'}
            or not isinstance(source_date, dict)
            or any(not isinstance(components[field], str) or source_date.get(field) != components[field]
                   for field in ('year', 'month', 'day'))):
        fail('date components must be exact fields of this same employment ' + expected_field)
    year, month, day = (components[field] for field in ('year', 'month', 'day'))
    if (not re.fullmatch(r'\d{4}', year) or (month and not re.fullmatch(r'\d{1,2}', month))
            or (day and not re.fullmatch(r'\d{1,2}', day)) or (day and not month)):
        fail('needs valid source date components without filling missing precision')
    try:
        datetime.date(int(year), int(month or '1'), int(day or '1'))
    except ValueError:
        fail('has an invalid source calendar date')
    point = year + (f'-{int(month):02d}' if month else '') + (f'-{int(day):02d}' if day else '')
    precision = 'day' if day else 'month' if month else 'year'
    observed = re.sub(r'\D', '', entry.get('observed') or '')
    digits = point.replace('-', '')
    if (not 2016 <= int(year) <= 2026 or len(observed) < len(digits)
            or digits > observed[:len(digits)] or proof.get('date') != point
            or proof.get('precision') != precision or entry.get('source_role_observation_point', point) != point):
        fail('date must preserve source precision, study window and retrieval order')
    return copy.deepcopy(proof)
