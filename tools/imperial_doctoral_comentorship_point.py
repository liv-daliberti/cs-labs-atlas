"""One current doctoral co-mentoring observation under an explicit Imperial heading."""
import copy
import json

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'owned_html_imperial_current_doctoral_comentorship_v1'
NAME = 'Jonathan Passerat-Palmbach'
URL = 'https://jopasser.at'
SHA = 'c37bf2c87e489f4e28c00cc969615764dc4c223f8a9f551b3469eb3c266c8f9f'
AT = '2026-12-15T19:33:27'
OID = '0000-0003-3178-9502'
PUBLIC = dict(url=f'https://orcid.org/{OID}/public-record.json',
              sha256='e34f7dfde178f68971e888e09495c59e8e4271075d2accdcaa8a89c54ae2c8fb',
              observed='2026-12-15T18:40:28')
ROLE = ('He is also a research fellow at Imperial College London (BioMedIA) and City, University of London '
        '(CitAI) where he co-supervises MEng, MSc, and PhD students in Privacy-Preserving Machine Learning '
        'and Federated Learning.')
TEACHING = ('Teaching Imperial College London (UK) PhD student supervion Dmitrii Usynin (2020-2025) - '
            'co-supervised with Ben Glocker (ICL) and Georgios Kaissis (TU Munich) Vasilis Siomos (2022-) - '
            'co-supervised with Giacomo Tarroni (City, University of London)')
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
PROOF = 'academic_research_responsibility'
KIND = 'advises_research_theses'


def validate(key, entry, connection, proof):
    """Dual academic hosts remain explicit; the Imperial teaching heading scopes responsibility.

    The ongoing doctoral co-supervision establishes a current responsibility,
    not a student's university of registration or an appointment beginning in
    2022. The separate 2020–2025 entry is completed mentoring history.
    """
    from academic_research_responsibility import flat, one, original, soup

    def fail(reason):
        raise SystemExit('Imperial doctoral co-mentorship point: ' + reason)

    fields = {'format', 'source_name', 'owned_public_record', 'academic_role_quote',
              'imperial_teaching_section_quote', 'point'}
    forbidden = INTERVAL_FIELDS | {
        'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
        'qualified_academic_professorship', 'academic_project_leadership', 'teaching_role_observation',
        'project_identifier', 'source_asserted_grant_period', 'appointment_overlap_supported_years',
        'current_project_evidence', 'lab_units', 'sole_ownership', 'students', 'student_ids',
        'student_registration_institution', 'doctoral_research_mentorship'}
    if (key != 'imperial' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof['source_name'] != NAME
            or proof['owned_public_record'] != PUBLIC or entry.get('name') != NAME
            or entry.get('unit') != key or entry.get('role') != 'Research Fellow (Imperial and City)'
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'research'
            or entry.get('quote') != ROLE or proof['academic_role_quote'] != ROLE
            or proof['imperial_teaching_section_quote'] != TEACHING or proof['point'] != POINT
            or entry.get('source_role_observation_point') != '2026'
            or any(k in entry for k in forbidden) or 'json_pointer' in entry
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])):
        fail('needs the exact qualified dual-host role and one current Imperial-headed doctoral responsibility')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain this qualified co-mentor and research-thesis advising kind')
    receipt = dict(url=URL, sha256=SHA, observed=AT)
    if {k: entry.get(k) for k in receipt} != receipt:
        fail('needs its exact successful original owned HTML receipt')
    document = soup(original(connection, receipt))
    header = flat(one(document, '.portrait-title h2').get_text())
    about = flat(one(document, '#about').get_text())
    teaching = flat(one(document, '#teaching').get_text(' ', strip=True))
    if header != NAME or ROLE not in about or not teaching.startswith(TEACHING):
        fail('named own header, dual-host role or exact Imperial-headed ongoing doctoral record is absent')
    try:
        public = json.loads(original(connection, PUBLIC))
        names = public['names']
        valid = (public.get('displayName') == NAME and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Jonathan'
                 and names['familyName']['value'] == 'Passerat-Palmbach'
                 and any(w.get('source') == OID and w.get('url', {}).get('value') == URL
                         and w.get('visibility', {}).get('visibility') == 'PUBLIC'
                         for w in public['website']['websites']))
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SystemExit('Imperial doctoral co-mentorship point: invalid same-owned PUBLIC website context') from exc
    if not valid:
        fail('same public full-name account does not literally own the exact mentoring page')
    return copy.deepcopy(proof)
