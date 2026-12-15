"""One current named CUHK joint-lab directorship, without an appointment interval."""
import copy
import json

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'orcid_self_public_cuhksz_joint_research_lab_directorship_v1'
OID = '0000-0003-3316-5381'
NAME = 'Man-On PUN'
PUBLIC_SHA = '35e8f9d16217f1e330d87862bdbcd3226e53a9b2f2fcf3f90ec9f14f1995a942'
EMP_SHA = '8b832a373324df236c0cd7a69fb5734eb6d632a37b0c31b461f6b736eba7dd4b'
PUBLIC_AT = '2026-12-14T23:24:05'
EMP_AT = '2026-12-14T23:24:11'
POINTER = '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'
LAB = 'CUHK(SZ) - DeRUCCI Joint Laboratory of Smart Home Technology'
QUOTE = ('He is the vice-director of the Shenzhen Key Laboratory of IoT Intelligent Systems and Wireless Network '
         'Technology and the director of a few joint research labs including the ' + LAB + ' established in 2022.')
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
PROOF = 'academic_research_responsibility'
KIND = 'academic_research_group_leadership'


def validate(key, entry, connection, proof):
    """The own current BIO supplies leadership; the 2015 EMP is context only.

    2022 dates the laboratory's establishment, never this person's appointment
    or leadership. A named joint research lab establishes responsibility, not
    sole ownership, a new academic unit, a home or a provider identity.
    """
    from academic_research_responsibility import original

    def fail(reason):
        raise SystemExit('CUHK joint research-lab point: ' + reason)

    fields = {'format', 'source_orcid', 'source_name', 'lab_name', 'leadership_quote',
              'employment_context', 'point'}
    if (key != 'cuhksz' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof['source_orcid'] != OID
            or proof['source_name'] != NAME or entry.get('name') != NAME
            or entry.get('unit') != key or entry.get('role') != 'Director of a joint research laboratory'
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'other'
            or proof['lab_name'] != LAB or proof['leadership_quote'] != QUOTE
            or entry.get('quote') != QUOTE or proof['point'] != POINT
            or entry.get('source_role_observation_point') != '2026'
            or entry.get('json_pointer') != '/biography/biography/value'
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(k in entry for k in ('structured_role_observation', 'dated_role_observation',
                'research_group_leadership', 'qualified_academic_professorship',
                'academic_project_leadership', 'teaching_role_observation', 'current_project_evidence',
                'project_identifier', 'source_asserted_grant_period', 'appointment_overlap_supported_years'))):
        fail('needs the same named qualified director and one current2026 point, without bounds or rank upgrade')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain this exact subject and qualified research-leadership kind')
    receipt = dict(url=f'https://orcid.org/{OID}/public-record.json', sha256=PUBLIC_SHA, observed=PUBLIC_AT)
    if {k: entry.get(k) for k in receipt} != receipt:
        fail('needs its exact successful original PUBLIC receipt')
    context = proof['employment_context']
    expected = dict(original=dict(url=f'https://orcid.org/{OID}/affiliationGroups.json',
                                 sha256=EMP_SHA, observed=EMP_AT), record_pointer=POINTER)
    if context != expected:
        fail('needs the exact same-account employment context, never a current appointment loan')
    try:
        public = json.loads(original(connection, receipt))
        document = json.loads(original(connection, context['original']))
        record = document['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
        names, biography = public['names'], public['biography']
        valid = (public.get('displayName') == NAME and names['visibility']['visibility'] == 'PUBLIC'
            and names['givenNames']['value'] == 'Man-On' and names['familyName']['value'] == 'PUN'
            and biography['visibility']['visibility'] == 'PUBLIC'
            and QUOTE in biography['biography']['value']
            and record['visibility']['visibility'] == 'PUBLIC' and record['source'] == OID
            and record['sourceName'] == NAME and record['affiliationType']['value'] == 'employment'
            and record['affiliationName']['value'] == 'Chinese University of Hong Kong, Shenzhen'
            and record['departmentName']['value'] == 'School of Science and Engineering'
            and record['roleTitle']['value'] == 'Associate Professor'
            and record['startDate']['year'] == '2015')
    except (ValueError, KeyError, TypeError) as exc:
        raise SystemExit('CUHK joint research-lab point: invalid original named PUBLIC/EMP context') from exc
    if not valid:
        fail('same-account full PUBLIC subject and literal current scoped research directorship are absent')
    return copy.deepcopy(proof)
