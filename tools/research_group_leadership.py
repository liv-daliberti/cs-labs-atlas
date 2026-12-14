"""One source-bound research leadership claim, retaining appointment rank other.

An exact self-entered public employment record supplies a literal role and one
explicit date point. This is not a general exception for other-rank faculty.
"""
import copy
import hashlib
import json
import zlib

from structured_role_observations import validate as structured_role


FORMAT = 'orcid_self_entered_research_leadership_v1'
ROLES = frozenset(('Research Group Leader', 'Group Head'))
# This actual unit's research context was independently read with the original
# Group Head record. A "lab" or "research" substring cannot admit administration.
GROUP_HEAD_RESEARCH_UNITS = frozenset(('Multimedia Communications Lab',))
INTERVAL_FIELDS = frozenset(('start', 'end', 'valid_from', 'valid_to', 'periods',
    'employment_interval', 'historical_appointment', 'employment_start', 'employment_end',
    'start_date', 'end_date', 'faculty_period', 'faculty_periods',
    'appointment_start', 'appointment_end'))


def validate(key, entry, connection):
    proof = entry.get('research_group_leadership')
    if proof is None:
        return None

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
