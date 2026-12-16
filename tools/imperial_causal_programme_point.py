"""One owned current Imperial fellowship to lead a causal-discovery programme."""
import copy

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'owned_html_imperial_causal_research_fellowship_programme_v1'
NAME = 'Fabrizio Russo'
URL = 'https://briziorusso.github.io/'
SHA = 'e9e825694f00de8fe8938b263ef01884f9dabacb8b54deebde9d438488998307'
AT = '2026-12-15T18:56:37'
HEADER = 'Dr. Fabrizio Russo'
RANK = 'Research Fellow (AI)'
ROLE = ('Currently, I am a Research Fellow in the Department of Computing and the Imperial Policy Forum '
        'at Imperial College London.')
LEADERSHIP = ('I was awarded this two-year fellowship to lead CausAlly: Collaborative Causal Discovery '
              'for AI-Aided Decision-Making, continuing my research in contestable causal discovery.')
PROGRAMME = 'CausAlly: Collaborative Causal Discovery for AI-Aided Decision-Making'
QUOTE = ROLE + ' ' + LEADERSHIP
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
PROOF = 'academic_research_responsibility'
KIND = 'academic_research_group_leadership'


def validate(key, entry, connection, proof):
    """Retain qualified research rank and one explicit current funded programme.

    The two-year award is a literal source assertion, not employment bounds.
    Completing a doctorate and leading CArLA in 2025 are separate observations;
    neither supplies a start for the current CausAlly responsibility.
    """
    from academic_research_responsibility import flat, one, original, soup

    def fail(reason):
        raise SystemExit('Imperial causal research-programme point: ' + reason)

    fields = {'format', 'source_name', 'owned_header_quote', 'academic_role_quote',
              'programme_leadership_quote', 'programme_name', 'point'}
    forbidden = INTERVAL_FIELDS | {
        'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
        'qualified_academic_professorship', 'academic_project_leadership', 'teaching_role_observation',
        'project_identifier', 'source_asserted_grant_period', 'appointment_overlap_supported_years',
        'current_project_evidence', 'lab_units', 'sole_ownership', 'students', 'student_ids',
        'advises_students', 'doctoral_research_mentorship'}
    if (key != 'imperial' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof['source_name'] != NAME
            or entry.get('name') != NAME or entry.get('unit') != key
            or entry.get('role') != RANK or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'research' or entry.get('quote') != QUOTE
            or proof['owned_header_quote'] != HEADER or proof['academic_role_quote'] != ROLE
            or proof['programme_leadership_quote'] != LEADERSHIP or proof['programme_name'] != PROGRAMME
            or proof['point'] != POINT or entry.get('source_role_observation_point') != '2026'
            or any(k in entry for k in forbidden) or 'json_pointer' in entry
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])):
        fail('needs the exact qualified current research-fellowship programme, without rank or date loans')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain the same qualified programme subject and research-leadership kind')
    receipt = dict(url=URL, sha256=SHA, observed=AT)
    if {k: entry.get(k) for k in receipt} != receipt:
        fail('needs its exact successful original owned HTML receipt')
    document = soup(original(connection, receipt))
    header = flat(one(document, '.author__name').get_text(' ', strip=True))
    rank = flat(one(document, '.author__bio').get_text(' ', strip=True))
    # Inline links end immediately before the original full stop/comma.
    # Preserve that literal DOM punctuation instead of inserting separators.
    body = flat(one(document, '.page__content').get_text())
    if header != HEADER or rank != RANK or QUOTE not in body:
        fail('named own header, qualified role or same-host fellowship programme is absent')
    return copy.deepcopy(proof)
