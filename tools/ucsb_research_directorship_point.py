"""Two exact owned UCSB research directorships, retaining qualified rank other.

Each proof establishes one current 2026 research-responsibility observation.
Neither the 1996 employment start nor the 2006 faculty arrival dates it.
"""
import copy
from research_group_leadership import INTERVAL_FIELDS

FORMAT = 'owned_ucsb_named_research_directorship_current_point_v1'
KIND = 'academic_research_group_leadership'
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
CASES = {
    'Scott T Grafton': dict(
        oid='0000-0003-4015-3151',
        public=dict(url='https://orcid.org/0000-0003-4015-3151/public-record.json',
            sha256='7f120421747b48b8e4832102348438090bdf1b42c320e2ec82ace5d9b01ef76e', observed='2026-12-15T17:50:08'),
        original=dict(url='https://labs.psych.ucsb.edu/grafton/scott/',
            sha256='73330e7bfb169a73d82253a2c3072f0660c029675e463e39bb9a295f22fecc01', observed='2026-12-15T18:01:31'),
        role='Distinguished Recall Professor',
        group='Action Lab',
        quote='The Action Lab is directed by Scott Grafton MD.',
        research='Data modeling approaches include conventional multivariate methods, machine learning and representational similarity.',
        qualification=dict(url='https://psych.ucsb.edu/people/emeriti/scott-grafton',
            sha256='1c4a73ce5284e756cc1c21519c8992213b2c9f02fe718f4a3f6bc9ad788b6fd2', observed='2026-12-15T18:10:01')),
    'Matthew B. Jones': dict(
        oid='0000-0003-0077-4738',
        public=dict(url='https://orcid.org/0000-0003-0077-4738/public-record.json',
            sha256='2f5dcde69a4c5e79db8c9345a662609e23c899818739f6201ec6ead4d601e8c1', observed='2026-12-15T17:43:50'),
        original=dict(url='http://matt.magisa.org',
            sha256='d13f17fb65600e0e23fd740cd3855e0428d4fa847870b99985f791eee480723b', observed='2026-12-15T18:00:50'),
        role='Director of Informatics Research and Development',
        group='NCEAS Informatics Research and Development',
        quote='Director of Informatics Research and Development',
        research='My research focuses on environmental informatics, and particularly software for management, integration, analysis, and modeling of heterogeneous environmental data.',
        qualification=None),
}


def validate(key, entry, connection, proof):
    from academic_research_responsibility import original, ownership, soup, flat

    def fail(reason):
        raise SystemExit('UCSB named research directorship: ' + reason)

    fields = {'format', 'ownership', 'group', 'point', 'academic_qualification'}
    case = CASES.get(entry.get('name'))
    if (key != 'ucsb' or case is None or not isinstance(proof, dict) or set(proof) != fields
            or proof['format'] != FORMAT or proof['group'] != case['group'] or proof['point'] != POINT
            or entry.get('unit') != key or entry.get('role') != case['role']
            or entry.get('quote') != case['quote'] or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'other' or entry.get('source_role_observation_point') != '2026'
            or entry.get('lab_units') not in (None, [])
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(k in entry for k in ('structured_role_observation', 'dated_role_observation',
                'research_group_leadership', 'qualified_academic_professorship', 'academic_project_leadership',
                'teaching_role_observation', 'current_project_evidence', 'project_identifier',
                'source_asserted_grant_period', 'appointment_overlap_supported_years'))):
        fail('needs the exact named qualified subject and one current 2026 responsibility point without bounds')
    if entry.get('pi') is not None and (entry['pi'] != entry['name'] or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain the same qualified subject and research-leadership kind')
    if {k: entry.get(k) for k in case['original']} != case['original']:
        fail('needs its exact successful owned original receipt')
    binding = proof['ownership']
    expected = dict(format='orcid_self_public_literal_site_v1', source_orcid=case['oid'],
        source_name=entry['name'], public_record=case['public'], website_index=0, links=[])
    if binding != expected or ownership(entry, connection, binding, key) != case['oid']:
        fail('needs the same fully named own PUBLIC literal website, without a provider-wide identity transfer')
    document = soup(original(connection, case['original']))
    text = flat(document.get_text(' ', strip=True))
    if case['quote'] not in text or case['research'] not in text:
        fail('same owned original must actually assert this research directorship and computing method')
    if entry['name'] == 'Scott T Grafton':
        if proof['academic_qualification'] != case['qualification'] or 'UCSB, Santa Barbara CA' not in text:
            fail('Action Lab must retain its actual UCSB context and separate qualified faculty original')
        qualified = soup(original(connection, case['qualification']))
        if (len([n for n in qualified.select('h1') if flat(n.get_text(' ', strip=True)) == 'Scott Grafton']) != 1
                or len([n for n in qualified.select('h2') if flat(n.get_text(' ', strip=True)) == case['role']]) != 1):
            fail('same official subject must retain the actual Distinguished Recall Professor qualifier')
    else:
        if (proof['academic_qualification'] is not None
                or len([n for n in document.select('h1') if flat(n.get_text(' ', strip=True)) == 'Matthew Jones']) != 1
                or not any(a.get('href') == 'http://www.nceas.ucsb.edu' and flat(a.get_text(' ', strip=True)) == 'NCEAS'
                           for a in document.select('a[href]'))
                or not any(a.get('href') == 'http://orcid.org/' + case['oid'] for a in document.select('a[href]'))
                or 'jones@nceas.ucsb.edu' not in text
                or 'scientific workflow systems' not in text or 'open-source scientific workflow system' not in text):
            fail('owned research programme must retain its explicit NCEAS affiliation, own account and software research')
    return copy.deepcopy(proof)
