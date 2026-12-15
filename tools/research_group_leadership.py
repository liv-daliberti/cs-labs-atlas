"""One source-bound research leadership claim, retaining appointment rank other.

An exact self-entered public employment record supplies a literal role and one
explicit date point. This is not a general exception for other-rank faculty.
"""
import copy
import hashlib
import json
import re
import sqlite3
import zlib

from bs4 import BeautifulSoup

import atlas_paths as P

from structured_role_observations import validate as structured_role


FORMAT = 'orcid_self_entered_research_leadership_v1'
FOUNDING = 'named_owned_group_founding_with_archived_academic_role_v1'
ROLES = frozenset(('Research Group Leader', 'Group Head'))
# This actual unit's research context was independently read with the original
# Group Head record. A "lab" or "research" substring cannot admit administration.
GROUP_HEAD_RESEARCH_UNITS = frozenset(('Multimedia Communications Lab',))
INTERVAL_FIELDS = frozenset(('start', 'end', 'valid_from', 'valid_to', 'periods',
    'employment_interval', 'historical_appointment', 'employment_start', 'employment_end',
    'start_date', 'end_date', 'faculty_period', 'faculty_periods',
    'appointment_start', 'appointment_end'))


def founding_point(key, entry, connection, proof):
    """One explicit group-founding year, corroborated by that year's academic roster."""
    def fail(reason):
        raise SystemExit('academic group founding: ' + reason)
    fields = {'format', 'founding_quote', 'group', 'cofounder', 'year', 'academic_role_source'}
    expected_quote = ('After my Ph.D.(in 2017), I started working at the University of Sydney and '
                      'established the USYDNLP group in 2019 with Dr. Josiah Poon.')
    point = dict(date='2019', date_quote='2019', precision='year', kind='explicit_research_group_founding_record')
    if (key != 'sydney' or set(proof) != fields or entry.get('name') != 'Caren Han'
            or entry.get('url') != 'https://drcarenhan.github.io/' or entry.get('unit') != 'CS'
            or entry.get('appointment_rank') != 'other' or entry.get('ladder') is not False
            or entry.get('pi') is not None and (entry['pi'] != entry['name']
                or entry.get('kind') != 'own_group' or entry.get('stage2_review') is not True)
            or proof['group'] != 'USYDNLP' or proof['cofounder'] != 'Josiah Poon' or proof['year'] != '2019'
            or proof['founding_quote'] != expected_quote or entry.get('quote') != expected_quote
            or entry.get('role') != expected_quote or entry.get('dated_role_observation') != point
            or entry.get('source_role_observation_point') != '2019'
            or entry.get('structured_role_observation') is not None
            or any(field in entry for field in INTERVAL_FIELDS)
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None):
        fail('needs this named joint group-founding event, original rank other and a single2019 point')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=?and sha256=?',
                             (entry['url'], entry.get('sha256'))).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != entry.get('retrieved_at', entry.get('observed')):
        fail('needs its exact successful owned-source retrieval receipt')
    raw = zlib.decompress(row[1])
    if hashlib.sha256(raw).hexdigest() != entry.get('sha256'):
        fail('owned original source hash differs')
    document = BeautifulSoup(raw, 'html.parser')
    headings = [n for n in document.find_all('h1') if n.get_text(' ', strip=True) == 'Dr Caren Han']
    text = ' '.join(document.get_text(' ', strip=True).split())
    if len(headings) != 1 or expected_quote not in text:
        fail('needs the same named self-source and complete literal founding statement')
    academic = proof['academic_role_source']
    if (not isinstance(academic, dict) or set(academic) != {'capture_url', 'sha256', 'wayback_timestamp',
            'academic_name', 'category', 'research_area', 'cofounder_name'}
            or academic['category'] != 'Academics' or academic['research_area'] != 'AI and machine learning'
            or academic['academic_name'] != 'Dr Caren Han' or academic['cofounder_name'] != 'Dr Josiah Poon'
            or not re.fullmatch(r'2019\d{10}', academic['wayback_timestamp'] or '')
            or not re.fullmatch(r'https://web\.archive\.org/web/' + academic['wayback_timestamp']
                + r'id_/https://(?:www\.)?sydney\.edu\.au/engineering/about/school-of-computer-science/school-staff\.html',
                academic['capture_url'] or '')):
        fail('needs the exact original2019 school academic staff source, not an administrative role alone')
    path = P.data('listings-captures.sqlite', key)
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as original:
        saved = original.execute('select http_status,sha256,raw_zlib,wayback_timestamp from captures where capture_url=?',
                                  (academic['capture_url'],)).fetchone()
    if (not saved or saved[0] != 200 or saved[1] != academic['sha256'] or saved[3] != academic['wayback_timestamp']
            or hashlib.sha256(zlib.decompress(saved[2])).hexdigest() != academic['sha256']):
        fail('archived academic-role original bytes and timestamp must agree')
    roster = BeautifulSoup(zlib.decompress(saved[2]), 'html.parser')
    for person in (academic['academic_name'], academic['cofounder_name']):
        matches = [p for p in roster.find_all('p') if p.get_text(' ', strip=True) == person
                   and (h := p.find_previous('h3')) is not None and h.get_text(' ', strip=True) == academic['category']
                   and (h := p.find_previous('h4')) is not None and h.get_text(' ', strip=True) == academic['research_area']]
        if len(matches) != 1:
            fail('same named people must be in the2019 academic research section, not adjacent professional staff')
    from role_observations import validate as role_point
    role_point(entry, original_texts=[text])
    return copy.deepcopy(proof)


def validate(key, entry, connection):
    proof = entry.get('research_group_leadership')
    if proof is None:
        return None
    if isinstance(proof, dict) and proof.get('format') == 'korea_2022_department_handbook_named_lab_adviser_v1':
        from korea_handbook_responsibility import validate as handbook_responsibility
        return handbook_responsibility(key, entry, connection, proof)
    if isinstance(proof, dict) and proof.get('format') == FOUNDING:
        return founding_point(key, entry, connection, proof)

    def fail(reason):
        raise SystemExit('research group leadership: ' + reason)

    if (not isinstance(proof, dict)
            or set(proof) != {'format', 'literal_role', 'research_unit_quote'}
            or proof.get('format') != FORMAT or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'other'
            or entry.get('qualified_academic_professorship') is not None
            or any(field in entry for field in INTERVAL_FIELDS)
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None):
        fail('needs its exact supported source proof and original rank other')
    name = entry.get('name')
    if (not isinstance(name, str) or len(name.split()) < 2
            or entry.get('pi') is not None and entry['pi'] != name
            or entry.get('pi') is not None and (
                entry.get('kind') != 'own_group' or entry.get('stage2_review') is not True)):
        fail('PI proof must bind the same named own-group subject')
    point = entry.get('structured_role_observation')
    if (not isinstance(point, dict) or point.get('format') not in (
            'orcid_self_entered_employment_start', 'orcid_self_entered_employment_end')
            or entry.get('source_role_observation_point') != point.get('date')):
        fail('needs one exact named-unit structured role point, without an interval')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (entry.get('url'), entry.get('sha256'))).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != entry.get('observed'):
        fail('needs its exact successful original URL/hash and retrieval receipt')
    try:
        raw = zlib.decompress(row[1])
    except zlib.error:
        fail('invalid original source bytes')
    if hashlib.sha256(raw).hexdigest() != entry.get('sha256'):
        fail('original source hash differs')
    try:
        document = json.loads(raw)
    except (ValueError, UnicodeError):
        fail('needs original employment JSON')
    # This validates the same public self-source/person/ORCID/URL/pointer,
    # original role, charter institution/unit and literal date components.
    structured_role(entry, key, document=document)
    record = document['affiliationGroups']['EMPLOYMENT'][
        int(point['record_pointer'].split('/')[3])]['defaultAffiliation']
    role = record['roleTitle']['value']
    unit = record['departmentName']['value']
    if (role not in ROLES or proof['literal_role'] != role
            or proof['research_unit_quote'] != unit):
        fail('must preserve the same-object supported leadership role and unit')
    if role == 'Group Head' and unit not in GROUP_HEAD_RESEARCH_UNITS:
        fail('Group Head needs the same-object academic research-lab unit context')
    return copy.deepcopy(proof)
