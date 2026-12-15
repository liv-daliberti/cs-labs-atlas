"""One dated observation from an original, self-entered ORCID employment object.

The date is structured data, never an invented quotation or employment interval.
The hand reader supplies the exact successful URL/hash-verified JSON document.
"""
import copy
import datetime
import hashlib
import json
import re
import unicodedata
import zlib
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

import atlas_paths as P
import school_config as S


CAS_INSTITUTE_START = 'orcid_self_entered_cas_institute_department_employment_start'
CAS_INSTITUTE_END = 'orcid_self_entered_cas_institute_department_employment_end'
CAS_ISCAS_ROR_START = 'orcid_self_entered_cas_iscas_ror_employment_start'
CAS_IIE_ROR_START = 'orcid_self_entered_cas_iie_ror_employment_start'
CAS_CASIA_ROR_START = 'orcid_self_entered_cas_casia_ror_unmapped_department_employment_start'
CAS_ICT_ROR_START = 'orcid_self_entered_cas_ict_ror_employment_start'
CAS_ICT_GRID_START = 'orcid_self_entered_cas_ict_grid_employment_start'
CAS_COMPLETE_HAN_START = 'orcid_self_entered_cas_complete_han_institute_employment_start'
CAS_SCOPED_ROR_STARTS = {
    CAS_ISCAS_ROR_START: dict(source='ROR', identifier='https://ror.org/033dfsn42',
                            charter_unit='ISCAS', charter_openalex='I4210128818'),
    CAS_IIE_ROR_START: dict(source='ROR', identifier='https://ror.org/04r53se39',
                          charter_unit='IIE', charter_openalex='I4210156404'),
    CAS_ICT_ROR_START: dict(source='ROR', identifier='https://ror.org/0090r4d87',
                          charter_unit='ICT', charter_openalex='I4210090176'),
    CAS_CASIA_ROR_START: dict(source='ROR', identifier='https://ror.org/022c3hy66',
                            charter_unit='CASIA', charter_openalex='I4210112150'),
}
CAS_INSTITUTES = {
    'ICT': 'Institute of Computing Technology',
    'ISCAS': 'Institute of Software',
    'CASIA': 'Institute of Automation',
    'IIE': 'Institute of Information Engineering',
}
PARTIAL_NAME_START = 'orcid_self_entered_www_owned_partial_name_unmapped_department_employment_start'
# One independently inspectable source format, not a general relaxation of the
# ordinary full-name guard. The WWW spells the fuller name; ORCID does not.
PARTIAL_NAME_XML_SHA = '04f4e3f49b392aade57a5e540faecb27c02ff2b749ba8bc0f1fe7b43b6bc4770'
PARTIAL_NAME_PUBLIC_SHA = '952faabc83fcbcd4ce68de2cc3cf96380c39e87c708b5a172df67733a53cac4d'


def partial_name_owner(entry, school, connection, fail):
    proof = entry.get('partial_name_www_ownership')
    fields = {'format', 'selected_person_record', 'original_xml', 'public_record'}
    if (school != 'hust' or entry.get('name') != 'Peng' or connection is None
            or not isinstance(proof, dict) or set(proof) != fields
            or proof['format'] != 'selected_original_www_to_same_public_partial_name_v1'
            or proof['selected_person_record'] != 'https://dblp.org/pid/95/4442-41'):
        fail('partial name needs its selected original WWW and same-account PUBLIC proof')
    xml = proof['original_xml']
    public = proof['public_record']
    oid = '0000-0002-6595-0950'
    if (not isinstance(xml, dict) or set(xml) != {'path', 'sha256'}
            or xml.get('sha256') != PARTIAL_NAME_XML_SHA
            or not isinstance(xml.get('path'), str)
            or not isinstance(public, dict) or set(public) != {'url', 'sha256', 'observed'}
            or public.get('url') != f'https://orcid.org/{oid}/public-record.json'
            or public.get('sha256') != PARTIAL_NAME_PUBLIC_SHA
            or public.get('observed') != '2026-12-15T00:40:01'):
        fail('partial name needs its exact original WWW and PUBLIC locators')
    try:
        path = Path(xml['path']).resolve(strict=True)
        if not path.is_relative_to(P.SCRATCH.resolve()) or path.stat().st_size > 8192:
            fail('partial-name original XML must be a bounded immutable private source')
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != PARTIAL_NAME_XML_SHA:
            fail('partial-name original WWW byte hash mismatch')
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
            fail('partial-name original WWW cannot declare XML entities')
        www = ElementTree.fromstring(raw)
    except (OSError, ValueError, ElementTree.ParseError) as exc:
        fail(f'partial-name original WWW cannot be read: {exc}')
    if (www.tag != 'www' or www.get('key') != 'homepages/95/4442-41'
            or [n.text for n in www.findall('author')] != ['Peng Wang 0041']
            or [n.text for n in www.findall('url')] != [f'https://orcid.org/{oid}']
            or [n.text for n in www.findall('title')] != ['Home Page']):
        fail('partial name needs the exact selected WWW author and literal same-account ownership link')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (public['url'], public['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != public['observed']:
        fail('partial name needs the exact successful PUBLIC original and retrieval receipt')
    try:
        raw = zlib.decompress(row[1])
        if hashlib.sha256(raw).hexdigest() != PARTIAL_NAME_PUBLIC_SHA:
            fail('partial-name PUBLIC original byte hash mismatch')
        document = json.loads(raw)
        names = document['names']
        valid = (document.get('displayName') == 'Peng '
                 and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Peng'
                 and names.get('familyName') is None and names.get('creditName') is None)
    except (ValueError, TypeError, KeyError, zlib.error):
        fail('partial name needs the original public literal partial-name fields')
    if not valid:
        fail('partial name must preserve the literal PUBLIC name without filling a family name')
    role = entry['structured_role_observation']
    if (role.get('source_orcid') != oid or role.get('source_name') != 'Peng'
            or role.get('record_pointer') != '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation'
            or role.get('school_name_quote') != 'Huazhong University of Science and Technology'
            or role.get('department_name_quote') != 'State Key Laboratory of coal combustion'
            or role.get('date') != '2019-12-15' or role.get('date_field') != 'startDate'
            or entry.get('role') != 'Associate Professor'):
        fail('partial-name format is limited to its exact same-record HUST role start point')


def complete_han_name_owner(entry, school, connection, fail):
    """Literal family+given+credit identity, not a Latin or bibliography binding."""
    proof = entry['structured_role_observation']
    identity = proof.get('complete_han_identity')
    oid = proof.get('source_orcid')
    if (school != 'cas' or entry.get('unit') not in CAS_INSTITUTES or connection is None
            or not isinstance(identity, dict) or set(identity) != {'format', 'public_record'}
            or identity['format'] != 'same_account_public_complete_han_name_v1'):
        fail('complete Han name needs its exact same-account public full-name source')
    ref = identity['public_record']
    if (not isinstance(ref, dict) or set(ref) != {'url', 'sha256', 'observed'}
            or ref['url'] != f'https://orcid.org/{oid}/public-record.json'
            or not isinstance(ref['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', ref['sha256'])
            or not isinstance(ref['observed'], str)):
        fail('complete Han name needs the original same-account PUBLIC locator and receipt')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (ref['url'], ref['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != ref['observed']:
        fail('complete Han name needs the exact successful PUBLIC original')
    try:
        raw = zlib.decompress(row[1])
        if hashlib.sha256(raw).hexdigest() != ref['sha256']:
            fail('complete Han PUBLIC original byte hash mismatch')
        document = json.loads(raw)
        names = document['names']
        family, given, credit = (names[field]['value'] for field in ('familyName', 'givenNames', 'creditName'))
        def han(value):
            return isinstance(value, str) and bool(value) and all(
                unicodedata.name(char, '').startswith(('CJK UNIFIED IDEOGRAPH-', 'CJK COMPATIBILITY IDEOGRAPH-'))
                for char in value)
        valid = (names['visibility']['visibility'] == 'PUBLIC' and han(family) and han(given)
                 and credit == family + given and document.get('displayName') == credit
                 and proof['source_name'] == credit and entry.get('name') == credit)
    except (ValueError, TypeError, KeyError, zlib.error):
        fail('complete Han name needs actual public family, given, credit and display fields')
    if not valid:
        fail('complete Han name must exactly retain all public full-name fields without romanization')


def validate_ict_grid_scope(entry, record, charter, unit, connection, fail):
    """Retain an original GRID-labelled institution with its captured crosswalk."""
    proof = entry['structured_role_observation']
    identity = proof.get('scope_identifier')
    fields = {'source', 'identifier', 'charter_unit', 'charter_openalex', 'mapping_original'}
    expected = dict(source='GRID', identifier='grid.424936.e', charter_unit='ICT',
                    charter_openalex='I4210090176')
    ref = identity.get('mapping_original') if isinstance(identity, dict) else None
    if (connection is None or not isinstance(identity, dict) or set(identity) != fields
            or any(identity[k] != v for k, v in expected.items())
            or not isinstance(ref, dict) or set(ref) != {'url', 'sha256', 'observed'}
            or ref.get('url') != 'https://api.openalex.org/institutions/I4210090176'
            or not isinstance(ref.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', ref['sha256'])
            or not isinstance(ref.get('observed'), str)):
        fail('GRID scope needs its exact retained joint institution-identifier original')
    def value(field):
        item = record.get(field)
        return item.get('value') if isinstance(item, dict) else None
    department = value('departmentName')
    source_key = lambda text: re.sub(r'\W+', '', text).casefold()
    expected_name = 'Institute of Computing Technology'
    note = 'Institute of Computing Technology I4210090176 (ROR 0090r4d87;'
    if (entry.get('unit') != 'ICT' or unit is None or unit.get('coverage') != 'full'
            or 'ICT' not in S.computing('cas')
            or source_key(value('affiliationName') or '') != source_key(expected_name)
            or source_key(re.sub(r'\([^)]*\)', '', unit.get('name') or '')) != source_key(expected_name)
            or value('disambiguationSource') != 'GRID'
            or value('disambiguatedAffiliationSourceId') != expected['identifier']
            or value('city') != 'Beijing' or value('country') != 'CN'
            or not isinstance(department, str) or not department.strip()
            or proof.get('department_name_quote') != department
            or re.search(S.field(charter, 'affiliation.excluded_regex', '') or r'(?!)', department, re.I)
            or any(source_key(department) == source_key(name) for code, name in CAS_INSTITUTES.items() if code != 'ICT')
            or expected['charter_openalex'] not in S.field(charter, 'ids.openalex', [])
            or note not in S.field(charter, 'ids.ids_note', '')
            or entry.get('scoped_institute_identifier_context_only') is not True
            or any(field in entry for field in ('institution_context_only', 'unmapped_department_context_only',
                'cas_institute_department_context_only', 'complete_han_institute_context_only'))):
        fail('GRID scope needs the same-record ICT identifier and retained unmapped department')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (ref['url'], ref['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != ref['observed']:
        fail('GRID mapping needs its exact successful original and retrieval receipt')
    try:
        raw = zlib.decompress(row[1])
        if hashlib.sha256(raw).hexdigest() != ref['sha256']:
            fail('GRID mapping original byte hash mismatch')
        doc = json.loads(raw)
        ids = doc['ids']
        valid = (ids.get('grid') == expected['identifier']
                 and ids.get('ror') == 'https://ror.org/0090r4d87'
                 and ids.get('openalex') == 'https://openalex.org/I4210090176'
                 and doc.get('id') == ids['openalex']
                 and doc.get('display_name') == expected_name
                 and doc.get('country_code') == 'CN' and doc['geo'].get('city') == 'Beijing'
                 and set(doc['lineage']) == {'https://openalex.org/I19820366', ids['openalex']})
    except (ValueError, TypeError, KeyError, zlib.error):
        fail('GRID mapping needs its actual joint institute metadata fields')
    if not valid:
        fail('GRID mapping must jointly identify this charter institute, location and CAS lineage')


def validate(entry, school, *, document, connection=None):
    proof = entry.get('structured_role_observation')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry.get('name', 'faculty')}: structured role observation {reason}")

    fields = {'format', 'record_pointer', 'source_orcid', 'source_name', 'school_name_quote',
              'department_name_quote', 'date_field', 'date', 'precision', 'date_components'}
    if isinstance(proof, dict) and proof.get('format') in {*CAS_SCOPED_ROR_STARTS, CAS_ICT_GRID_START}:
        fields.add('scope_identifier')
    if isinstance(proof, dict) and proof.get('format') == CAS_COMPLETE_HAN_START:
        fields.add('complete_han_identity')
    if (not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') not in {'orcid_self_entered_employment_end',
                                          'orcid_self_entered_employment_start',
                                          'orcid_self_entered_institution_employment_start',
                                          'orcid_self_entered_institution_employment_end',
                                          'orcid_self_entered_unmapped_department_employment_start',
                                          'orcid_self_entered_unmapped_department_employment_end',
                                          CAS_INSTITUTE_START, CAS_INSTITUTE_END, CAS_ISCAS_ROR_START, CAS_IIE_ROR_START, CAS_ICT_ROR_START, CAS_CASIA_ROR_START, CAS_ICT_GRID_START, CAS_COMPLETE_HAN_START, PARTIAL_NAME_START}
            or any(field in entry for field in ('historical_appointment', 'dated_listing',
                   'dated_roster', 'dated_role_observation'))):
        fail('needs one supported structured observation, without another date mode or bounds')
    if proof['format'] in {'orcid_self_entered_employment_start',
                           'orcid_self_entered_institution_employment_start',
                           'orcid_self_entered_unmapped_department_employment_start',
                           'orcid_self_entered_unmapped_department_employment_end',
                           CAS_INSTITUTE_START, CAS_INSTITUTE_END, CAS_ISCAS_ROR_START, CAS_IIE_ROR_START, CAS_ICT_ROR_START, CAS_CASIA_ROR_START, CAS_ICT_GRID_START, CAS_COMPLETE_HAN_START, PARTIAL_NAME_START} and any(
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
    partial = proof['format'] == PARTIAL_NAME_START
    complete_han = proof['format'] == CAS_COMPLETE_HAN_START
    if complete_han:
        complete_han_name_owner(entry, school, connection, fail)
    if partial:
        partial_name_owner(entry, school, connection, fail)
    elif 'partial_name_www_ownership' in entry:
        fail('partial-name ownership proof requires its distinct bounded format')
    visibility = record.get('visibility')
    if (not isinstance(name, str) or (not (partial or complete_han) and len(name.split()) < 2) or name != entry.get('name')
            or record.get('sourceName') != name or record.get('source') != oid
            or not isinstance(visibility, dict) or visibility.get('visibility') != 'PUBLIC'
            or value('affiliationType') != 'employment'):
        fail('needs the same explicitly named public self-entered employment record')
    role = value('roleTitle')
    if not isinstance(role, str) or not role.strip() or role != entry.get('quote') or role != entry.get('role'):
        fail('literal role title must remain exactly the same original value')
    institution = proof.get('school_name_quote')
    cas_institute = proof['format'] in {CAS_INSTITUTE_START, CAS_INSTITUTE_END}
    scoped_identifier = proof['format'] in {*CAS_SCOPED_ROR_STARTS, CAS_ICT_GRID_START}
    if not scoped_identifier and 'scoped_institute_identifier_context_only' in entry:
        fail('identifier-only institute context requires its distinct bounded format')
    if not complete_han and 'complete_han_institute_context_only' in entry:
        fail('complete Han institute context requires its distinct bounded format')
    excluded = S.field(S.get(school), 'affiliation.excluded_regex', '')
    if (not isinstance(institution, str) or institution != value('affiliationName')
            or (not (cas_institute or scoped_identifier) and not S.aff_rx(school).search(institution))
            or (excluded and re.search(excluded, institution, re.I))):
        fail('needs the named charter school in this same employment object')
    department = proof.get('department_name_quote')
    charter = S.get(school)
    units = {unit['code']: unit for unit in (charter.get('departments') or []) + (charter.get('affiliated_units') or [])}
    unit = units.get(entry.get('unit'))
    normalize = lambda text: re.sub(r'\W+', '', re.sub(r'\([^)]*\)', '', text)).casefold()
    if complete_han:
        original_department = record.get('departmentName')
        expected = CAS_INSTITUTES.get(entry.get('unit'))
        han_institutes = {'ICT': '中国科学院计算技术研究所', 'ISCAS': '中国科学院软件研究所',
                          'CASIA': '中国科学院自动化研究所', 'IIE': '中国科学院信息工程研究所'}
        institutions = {f'{expected} Chinese Academy of Sciences',
                        f'Chinese Academy of Sciences {expected}', han_institutes.get(entry.get('unit'))}
        if entry.get('unit') == 'ICT':
            institutions.add('Institute of Computing Technology (ICT), CAS China')
        # Preserve every qualifier in a source institution label. Only curated
        # charter display names may shed their parenthetical Chinese spelling.
        institution_key = lambda text: re.sub(r'\W+', '', text).casefold()
        source_department = original_department.get('value') if isinstance(original_department, dict) else None
        department_valid = (isinstance(original_department, dict) and 'value' in original_department
            and department == source_department and (source_department is None
                or isinstance(source_department, str) and bool(source_department.strip())))
        if (school != 'cas' or expected is None or unit is None
                or unit.get('coverage') != 'full' or entry.get('unit') not in S.computing(school)
                or normalize(unit.get('name') or '') != normalize(expected)
                or institution_key(institution) not in {institution_key(name) for name in institutions if name}
                or not department_valid
                or (isinstance(department, str) and excluded and re.search(excluded, department, re.I))
                or any(normalize(department or '') == normalize(name) for code, name in CAS_INSTITUTES.items()
                       if code != entry.get('unit'))
                or entry.get('complete_han_institute_context_only') is not True
                or any(field in entry for field in ('institution_context_only',
                    'unmapped_department_context_only', 'cas_institute_department_context_only',
                    'scoped_institute_identifier_context_only'))):
            fail('complete Han institute point needs the literal scoped full computing institute and preserved source department')
    elif proof['format'] == CAS_ICT_GRID_START:
        if school != 'cas':
            fail('ICT GRID scope is confined to the CAS charter')
        validate_ict_grid_scope(entry, record, charter, unit, connection, fail)
    elif scoped_identifier:
        # A bare institute label is retained literally. The same original ROR
        # must identify this exact charter institute, never the CAS parent.
        identity = CAS_SCOPED_ROR_STARTS[proof['format']]
        expected = CAS_INSTITUTES[identity['charter_unit']]
        note = (f"{expected} {identity['charter_openalex']} "
                f"(ROR {identity['identifier'].rsplit('/', 1)[-1]};")
        original_department = record.get('departmentName')
        source_department = (original_department.get('value')
                             if isinstance(original_department, dict) else None)
        if proof['format'] == CAS_CASIA_ROR_START:
            # The source names its laboratory, not a null department. Preserve
            # that literal qualifier while binding only the institute identity.
            department_valid = (isinstance(original_department, dict)
                and isinstance(source_department, str) and bool(source_department.strip())
                and department == source_department
                and not any(normalize(department) == normalize(name)
                    for code, name in CAS_INSTITUTES.items() if code != 'CASIA')
                and not (excluded and re.search(excluded, department, re.I)))
        else:
            department_valid = (isinstance(original_department, dict)
                and 'value' in original_department and source_department is None and department is None)
        if (school != 'cas' or entry.get('unit') != identity['charter_unit'] or unit is None
                or normalize(unit.get('name') or '') != normalize(expected)
                or institution != expected
                or proof.get('scope_identifier') != identity
                or value('disambiguationSource') != identity['source']
                or value('disambiguatedAffiliationSourceId') != identity['identifier']
                or value('city') != 'Beijing' or value('country') != 'CN'
                or not department_valid
                or identity['charter_openalex'] not in S.field(charter, 'ids.openalex', [])
                or note not in S.field(charter, 'ids.ids_note', '')
                or entry.get('scoped_institute_identifier_context_only') is not True
                or any(field in entry for field in ('institution_context_only',
                    'unmapped_department_context_only', 'cas_institute_department_context_only'))):
            fail('scoped identifier format needs the same-record literal institute/ROR and exact charter identity')
    elif cas_institute:
        # CAS is a scoped federation, not every institute or UCAS school. This
        # format accepts only its four named charter institutes, with the exact
        # parent academy and institute stored in this same employment object.
        expected = CAS_INSTITUTES.get(entry.get('unit'))
        institute_key = lambda text: re.sub(r'\W+', '', text).casefold()
        department_matches = (isinstance(department, str) and expected is not None
            and (institute_key(department) == institute_key(expected)
                 or (entry.get('unit') == 'CASIA' and institute_key(department) == institute_key(
                     'National Laboratory of Pattern Recognition, Institute of Automation'))))
        if (school != 'cas' or institution not in {'Chinese Academy of Sciences', '中国科学院'}
                or expected is None or unit is None
                or normalize(unit.get('name') or '') != normalize(expected)
                or not isinstance(department, str) or department != value('departmentName')
                or not department_matches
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
                            'orcid_self_entered_unmapped_department_employment_end', PARTIAL_NAME_START}:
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
        'orcid_self_entered_unmapped_department_employment_start', CAS_INSTITUTE_START, CAS_ISCAS_ROR_START, CAS_IIE_ROR_START, CAS_ICT_ROR_START, CAS_CASIA_ROR_START, CAS_ICT_GRID_START, CAS_COMPLETE_HAN_START,
        PARTIAL_NAME_START} else 'endDate')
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
