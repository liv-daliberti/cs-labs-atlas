"""Unresolved roster observations are evidence containers, never person identities.

The reviewed census-name-aliases file may retain genuinely unlinked observations
in source_identity_groups. They join the ordinary school-wide exclusion audit;
neither a group ID nor its displayed label can enter a person export.
"""
import gzip
import hashlib
import json
import re
from pathlib import Path

import atlas_paths as P

KIND = 'unresolved_source_name_group'
PREFIX = 'roster-source-group:'
LABEL = ' [unresolved source group '


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def group_id(group):
    return PREFIX + digest({k: v for k, v in group.items() if k != 'id'})


def read(path, default):
    path = Path(path)
    return json.loads(path.read_text()) if path.is_file() else default


def source_key(row):
    return (row.get('capture_url', row.get('url')), row.get('sha256'),
            row.get('name_listed'), row.get('profile'), row.get('quote'))


def load(key, rows=None, document=None):
    document = document if document is not None else read(P.data('census-name-aliases.json', key), {})
    if not isinstance(document, dict):
        raise ValueError('source identity groups: reviewed document must be an object')
    groups = document.get('source_identity_groups') or []
    if not groups:
        return []
    if document.get('school') != key:
        raise ValueError('source identity groups: school mismatch')
    rows = rows if rows is not None else read(P.data('rows.json', key), [])
    actual = {digest(row): row for row in rows}
    resolved = {source_key(e) for item in document.get('source_names') or [] for e in item['evidence']}
    assigned, ids = set(), set()
    for group in groups:
        if (group.get('kind') != KIND or group.get('school') != key or not group.get('unit')
                or not group.get('printed_name') or not group.get('reason')
                or group.get('reason_code') != 'unresolved_source_identity'
                or not group.get('worker')):
            raise ValueError('source identity group: missing explicit identity review')
        if group.get('id') != group_id(group) or group['id'] in ids:
            raise ValueError('source identity group: wrong or duplicate content ID')
        ids.add(group['id'])
        attempts = group.get('sources_tried')
        if not isinstance(attempts, list) or not attempts or any(
                not isinstance(e, dict) or not e.get('url') or not e.get('result')
                or not re.fullmatch(r'[0-9a-f]{64}', e.get('sha256') or '') for e in attempts):
            raise ValueError('source identity group: actual source-search receipts required')
        observations = group.get('observations')
        if not isinstance(observations, list) or len(observations) < 2:
            raise ValueError('source identity group: at least two unresolved observations required')
        for row in observations:
            fingerprint = digest(row)
            if fingerprint not in actual or actual[fingerprint] != row:
                raise ValueError('source identity group: stale or invented source observation')
            if fingerprint in assigned:
                raise ValueError('source identity group: observation assigned more than once')
            assigned.add(fingerprint)
            if row.get('dept') != group['unit'] or row.get('name_listed') != group['printed_name']:
                raise ValueError('source identity group: unit or literal name changed')
            if row.get('profile') or row.get('homepage') or source_key(row) in resolved:
                raise ValueError('source identity group: person pointer or resolved source must be reviewed separately')
            if not all(row.get(field) for field in ('capture_url', 'sha256', 'quote', 'observed', 'rank')):
                raise ValueError('source identity group: incomplete literal role/date evidence')
    return groups


def partition(key, rows):
    groups = load(key, rows)
    held = {digest(row) for group in groups for row in group['observations']}
    retained = [row for row in rows if digest(row) not in held]
    # Repeated references to the exact same capture are observations, not people.
    held_count = sum(digest(row) in held for row in rows)
    summary = dict(source_observations=len(rows), retained_observations=len(retained),
                   unresolved_observations=held_count, unresolved_groups=len(groups),
                   group_population_sha256=digest(groups), rows_sha256=digest(rows))
    assert len(rows) == len(retained) + held_count
    return retained, groups, summary


def candidate(group):
    return dict(name=group['printed_name'] + LABEL + group['unit'] + ':' + group['id'][-10:] + ']',
                aliases=[], source=KIND, source_group_id=group['id'],
                source_record=group, observations=len(group['observations']))


def selector(value):
    group = value.get('source_record') or {}
    identifier = value.get('source_group_id')
    if (value.get('source') == KIND and isinstance(identifier, str)
            and identifier.startswith(PREFIX) and group.get('id') == identifier
            and group.get('kind') == KIND and group_id(group) == identifier):
        return identifier
    return None


def has_group_markers(value):
    record = value.get('source_record') or {}
    return (value.get('source') == KIND or record.get('kind') == KIND
            or any(isinstance(identifier, str) and identifier.startswith(PREFIX)
                   for identifier in (value.get('source_id'), value.get('source_group_id'), record.get('id'))))


def exclusion(value):
    group = value['source_record']
    identifier = selector(value)
    if not identifier:
        raise ValueError('source identity group: invalid candidate selector')
    return dict(name=value['name'], aliases=[], source=KIND, source_id=identifier,
                source_group_id=identifier, source_record=group,
                decision='excluded_unresolved', reason=group['reason'],
                reason_code='unresolved_source_identity', sources_tried=group['sources_tried'],
                faculty_evidence=[], years_listed=[], cs_basis={})


def covers(value, decision):
    identifier = selector(value)
    return bool(identifier and decision.get('source') == KIND
                and decision.get('source_group_id') == identifier
                and decision.get('source_id') == identifier
                and decision.get('decision') == 'excluded_unresolved'
                and decision.get('source_record') == value['source_record']
                and decision.get('reason_code') == 'unresolved_source_identity'
                and decision.get('reason') == value['source_record']['reason']
                and decision.get('sources_tried') == value['source_record']['sources_tried'])


def reject_person_export(value):
    if isinstance(value, dict):
        if value.get('source') == KIND or value.get('kind') == KIND:
            raise ValueError('unresolved source group cannot enter a person export')
        for field, child in value.items():
            reject_person_export(field)
            reject_person_export(child)
    elif isinstance(value, list):
        for child in value:
            reject_person_export(child)
    elif isinstance(value, str) and (value.startswith(PREFIX) or LABEL in value):
        raise ValueError('unresolved source group is not a person or bibliography identifier')


def reject_source_record_admission(census, overrides):
    records = census.get('faculty', []) if isinstance(census, dict) else census
    def values(value):
        return value if isinstance(value, list) else [value] if value else []
    def names_of(row):
        return {value for field in ('name', 'reviewed_profile_name', 'actual_name', 'display_name')
                for value in values(row.get(field))} | set(values(row.get('aliases')))
    def strong_ids(row):
        identifiers = set()
        for field in ('collection_person_id', 'dblp', 'openalex', 'orcid', 'profile_url'):
            for value in values(row.get(field)):
                if not isinstance(value, str):
                    continue
                value = value.rstrip('/')
                if field in ('dblp', 'openalex', 'orcid'):
                    value = re.sub(r'^https?://(?:www\.)?(?:dblp\.org/pid/|openalex\.org/|orcid\.org/)', '', value)
                    if field == 'dblp':
                        value = re.sub(r'\.html$', '', value)
                elif field == 'profile_url':
                    from census_build import person_pointer
                    value = person_pointer(value) or value
                identifiers.add((field, value))
        return identifiers
    held = [row for row in records if row.get('source_record_only')]
    names = {value for row in held for value in (row['name'], row.get('reviewed_profile_name')) if value}
    identifiers = {value for row in held for value in
                   (strong_ids(row) | strong_ids(overrides.get(row['name']) or {}))}
    for row in records:
        override = overrides.get(row['name']) or {}
        if row.get('is_pi') or override.get('is_pi'):
            if (names.intersection(names_of(row) | names_of(override))
                    or identifiers.intersection(strong_ids(row) | strong_ids(override))):
                raise ValueError('Source-only observation needs resolved person identity before PI admission: ' + row['name'])
    for name, override in overrides.items():
        if (name in names and (strong_ids(override) or names_of(override))
                or names.intersection(names_of(override)) or identifiers.intersection(strong_ids(override))):
            raise ValueError('Source-only observation cannot supply a name-keyed identity override: ' + name)


def gate_findings(key, candidates, decisions):
    try:
        groups = load(key)
    except (KeyError, TypeError, ValueError) as exc:
        return ['source identity groups: ' + str(exc)], {}
    expected = {g['id']: candidate(g) for g in groups}
    seen, bad = set(), []
    for value in candidates:
        if value.get('source') != KIND:
            if has_group_markers(value):
                bad.append('source identity groups: malformed typed candidate')
            continue
        identifier = selector(value)
        if identifier not in expected or expected[identifier] != value or identifier in seen:
            bad.append('source identity groups: stale, unexpected or duplicate candidate')
            continue
        seen.add(identifier)
        related = [d for d in decisions if d.get('source_id') == identifier or d.get('name') == value['name']]
        if len(related) != 1 or not covers(value, related[0]):
            bad.append(value['name'] + ': exact typed source-group exclusion required')
    if seen != set(expected):
        bad.append('source identity groups: candidate population does not cover every reviewed group')
    for decision in decisions:
        identifier = decision.get('source_id') or ''
        if has_group_markers(decision):
            if identifier not in expected or not covers(expected[identifier], decision):
                bad.append('source identity groups: orphan or inconsistent typed decision')
    census = read(P.data('census-faculty.json', key), {})
    document = read(P.data('census-name-aliases.json', key), {})
    if groups or 'source_identity_groups' in document or (isinstance(census, dict) and 'source_observation_partition' in census):
        rows = read(P.data('rows.json', key), [])
        _, _, summary = partition(key, rows)
        if census.get('source_observation_partition') != summary:
            bad.append('source identity groups: census observation partition missing or stale')
        try:
            collection_path = P.data('collection.json.gz', key)
            if collection_path.is_file():
                with gzip.open(collection_path, 'rt') as stream:
                    reject_person_export(json.load(stream))
            for name in ('census-faculty.json', 'census-additions.json', 'listings.json', 'pis.json', 'faculty-periods.json',
                         'students.json', 'census-overrides-school.json'):
                value = read(P.data(name, key), {})
                reject_person_export(value.get('faculty', []) if name == 'census-faculty.json' else value)
        except ValueError as exc:
            bad.append(str(exc))
    records = census.get('faculty', []) if isinstance(census, dict) else census
    if any(row.get('source_record_only') for row in records):
        try:
            import census_overrides as CO
            reject_source_record_admission(list(records) + read(P.data('census-additions.json', key), []), CO.section(key))
        except ValueError as exc:
            bad.append(str(exc))
    return bad, dict(unresolved_roster_source_groups=len(groups),
                     unresolved_roster_source_observations=sum(len(g['observations']) for g in groups))
