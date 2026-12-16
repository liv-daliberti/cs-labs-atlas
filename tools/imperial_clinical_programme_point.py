"""One current qualified clinical research-programme direction, never a lab or period."""
import copy
import json

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'orcid_self_public_imperial_clinical_research_programme_direction_v1'
OID = '0000-0003-0158-1831'
NAME = 'Colin Bicknell'
PUBLIC_SHA = 'b2074c6a0015c56712a917f23b878354a54f3c75bb4beb307945d7a5b56d19ca'
PUBLIC_AT = '2026-12-15T18:29:39'
ROLE = 'He is a Clinical Reader in the Department of Surgery and Cancer, Imperial College London.'
LEADERSHIP = ('He directs a translational aortic clinical research programme involving application of technology, '
              'generation of high performing teams and clinical treatments for aortic disease.')
QUOTE = ROLE + ' ' + LEADERSHIP
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
PROOF = 'academic_research_responsibility'
KIND = 'academic_research_group_leadership'


def validate(key, entry, connection, proof):
    """The named own BIO binds clinical rank and academic programme direction.

    Consultant and Head of Specialty are clinical service, not this proof's
    research responsibility. The programme is not a single PI lab, and the
    current assertion supplies no employment start, continuity or student.
    """
    from academic_research_responsibility import original

    def fail(reason):
        raise SystemExit('Imperial clinical research-programme point: ' + reason)

    fields = {'format', 'source_orcid', 'source_name', 'academic_role_quote',
              'research_programme_leadership_quote', 'point'}
    forbidden = INTERVAL_FIELDS | {
        'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
        'qualified_academic_professorship', 'academic_project_leadership', 'teaching_role_observation',
        'current_project_evidence', 'project_identifier', 'source_asserted_grant_period',
        'appointment_overlap_supported_years', 'lab_units', 'sole_ownership', 'students',
        'student_ids', 'advises_students', 'doctoral_research_mentorship'}
    if (key != 'imperial' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof['source_orcid'] != OID
            or proof['source_name'] != NAME or entry.get('name') != NAME
            or entry.get('unit') != key or entry.get('role') != 'Clinical Reader'
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'other'
            or proof['academic_role_quote'] != ROLE
            or proof['research_programme_leadership_quote'] != LEADERSHIP
            or entry.get('quote') != QUOTE or proof['point'] != POINT
            or entry.get('source_role_observation_point') != '2026'
            or entry.get('json_pointer') != '/biography/biography/value'
            or any(k in entry for k in forbidden)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])):
        fail('needs the exact qualified academic role and same-host research programme at one current point')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain this exact subject and qualified academic research-leadership kind')
    receipt = dict(url=f'https://orcid.org/{OID}/public-record.json', sha256=PUBLIC_SHA, observed=PUBLIC_AT)
    if {k: entry.get(k) for k in receipt} != receipt:
        fail('needs its exact successful original PUBLIC receipt')
    try:
        public = json.loads(original(connection, receipt))
        names, biography = public['names'], public['biography']
        bio = ' '.join(biography['biography']['value'].split())
        valid = (public.get('displayName') == NAME and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Colin' and names['familyName']['value'] == 'Bicknell'
                 and biography['visibility']['visibility'] == 'PUBLIC'
                 and bio.startswith('Colin Bicknell is a Consultant Vascular Surgeon')
                 and QUOTE in bio)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SystemExit('Imperial clinical research-programme point: invalid owned PUBLIC subject/BIO') from exc
    if not valid:
        fail('named public subject or same-current-host academic research-programme direction is absent')
    return copy.deepcopy(proof)
