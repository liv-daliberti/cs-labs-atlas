"""Two exact owned current Imperial research-responsibility observations.

These retain qualified research rank and one observed point. A personally
awarded programme and leading a named academic group are distinct proofs;
neither creates an ordinary appointment, career interval or sole-owned lab.
"""
import copy

from research_group_leadership import INTERVAL_FIELDS

GROUP = 'owned_html_imperial_data_observatory_direction_v1'
FUNDING = 'owned_html_imperial_personal_career_research_fellowship_v1'
PROOF = 'academic_research_responsibility'
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
CASES = {
    GROUP: dict(
        name='Ovidiu Șerban', public_name='Ovidiu Serban', oid='0000-0001-5359-3661',
        url='https://ovidiu.roboslang.org/',
        sha256='682c1ca176b3d7f8db698e084d5c9944f3cec2ced434afe930b0f659b5fce771',
        observed='2026-12-15T19:33:48',
        public_sha='d0c1aa2dcde4e1b1ecac0523f67254d34d818e6a63d2570d443313f3016e97f0',
        public_at='2026-12-15T17:22:45', role='Research Fellow',
        kind='academic_research_group_leadership',
        quote=('Ovidiu Șerban (ʃerban) is a Research Fellow at the Data Science Institute (DSI), '
               'Imperial College London and lead of the Data Observatory group.'),
        responsibility='lead of the Data Observatory group',
        programme='Data Observatory group'),
    FUNDING: dict(
        name='Shamsuddeen Hassan Muhammad', public_name='Shamsuddeen Hassan Muhammad',
        oid='0000-0001-7708-0799', url='https://shmuhammadd.github.io',
        sha256='641218007a9c8a7dcf0c7342cd05cc51dfaf64f97fb9b014c342b6287b645332',
        observed='2026-12-15T19:34:20',
        public_sha='357ace293abb0977d42c745afed6c2bd05f810d1921b1b1cea3934ecb9bc54c4',
        public_at='2026-12-15T17:34:44',
        role='Google DeepMind Academic Fellow, Royal Society Career Development Fellow and AI2050 Fellow',
        kind='personal_research_funding_responsibility',
        quote=('I am a Google DeepMind Academic Fellow, Royal Society Career Development Fellow '
               'and AI2050 Fellow at Imperial College London.'),
        responsibility=('Honoured to be awarded a Royal Society Career Development Fellowship, worth £707,552, '
                        'to support my research on natural language processing for African and other low-resource languages.'),
        programme='Royal Society Career Development Fellowship'),
}


def ownership(case):
    return dict(format='orcid_self_public_literal_site_v1', source_orcid=case['oid'],
                source_name=case['public_name'], public_record=dict(
                    url='https://orcid.org/' + case['oid'] + '/public-record.json',
                    sha256=case['public_sha'], observed=case['public_at']), website_index=0, links=[])


def entry(fmt):
    """Exact hand observation; the independently reviewed source case supplies its meaning."""
    case = CASES[fmt]
    return dict(name=case['name'], unit='imperial', role=case['role'], quote=case['quote'],
                url=case['url'], sha256=case['sha256'], observed=case['observed'],
                ladder=False, appointment_rank='research', source_role_observation_point='2026',
                academic_research_responsibility=dict(format=fmt, source_name=case['name'],
                    ownership=ownership(case), responsibility_quote=case['responsibility'],
                    programme_name=case['programme'], point=copy.deepcopy(POINT)))


def validate(key, observation, connection, proof):
    from academic_research_responsibility import flat, one, original, ownership as owns, soup

    def fail(reason):
        raise SystemExit('Imperial owned research point: ' + reason)

    fields = {'format', 'source_name', 'ownership', 'responsibility_quote', 'programme_name', 'point'}
    if not isinstance(proof, dict) or proof.get('format') not in CASES:
        fail('unsupported exact owned research-responsibility proof')
    case = CASES[proof['format']]
    banned = INTERVAL_FIELDS | {
        'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
        'qualified_academic_professorship', 'academic_project_leadership', 'teaching_role_observation',
        'project_identifier', 'source_asserted_grant_period', 'current_project_evidence',
        'appointment_overlap_supported_years', 'lab_units', 'sole_ownership', 'students', 'student_ids',
        'advises_students', 'doctoral_research_mentorship', 'dblp', 'orcid', 'openalex', 'json_pointer'}
    if (key != 'imperial' or set(proof) != fields or proof['source_name'] != case['name']
            or proof['ownership'] != ownership(case) or proof['point'] != POINT
            or proof['responsibility_quote'] != case['responsibility']
            or proof['programme_name'] != case['programme']
            or observation.get('name') != case['name'] or observation.get('unit') != key
            or observation.get('role') != case['role'] or observation.get('quote') != case['quote']
            or observation.get('ladder') is not False or observation.get('appointment_rank') != 'research'
            or observation.get('source_role_observation_point') != '2026'
            or observation.get('source_year') is not None or observation.get('years_listed') not in (None, [])
            or any(k in observation for k in banned)):
        fail('needs this same qualified person, literal responsibility and current point without transfers')
    if observation.get('pi') is not None and (observation['pi'] != case['name']
            or observation.get('kind') != case['kind'] or observation.get('stage2_review') is not True):
        fail('basis must retain the same person and distinct responsibility kind')
    receipt = {k: case[k] for k in ('url', 'sha256', 'observed')}
    if {k: observation.get(k) for k in receipt} != receipt:
        fail('needs the exact successful original own-page receipt')
    owns(observation, connection, proof['ownership'], key)
    document = soup(original(connection, receipt))
    if proof['format'] == GROUP:
        header = flat(one(document, '#profile h2[itemprop="name"]').get_text(' ', strip=True))
        role = flat(one(document, '#profile h3[itemprop="jobTitle"]').get_text(' ', strip=True))
        about = one(document, '#about')
        paragraphs = [flat(n.get_text(' ', strip=True)) for n in about.find_all('p')]
        if (header != case['name'] or role != case['role']
                or not any(p.startswith(case['quote']) for p in paragraphs)):
            fail('same named academic profile must explicitly lead its Imperial research group')
    else:
        heading = one(document, 'h1.hero-name')
        for degree in heading.select('.hero-degree'):
            degree.decompose()
        name = flat(heading.get_text(' ', strip=True))
        hero = flat(one(document, '.hero-role').get_text(' ', strip=True))
        body = one(document, '.clearfix')
        paragraphs = [flat(n.get_text(' ', strip=True)) for n in body.find_all('p')]
        awards = [(flat(tr.find('th').get_text(' ', strip=True)),
                   flat(tr.find('td').get_text(' ', strip=True)))
                  for tr in body.select('.news tr') if tr.find('th') and tr.find('td')]
        if (name != case['name'] or 'Imperial College London' not in hero
                or 'Royal Society Career Development Fellow' not in hero
                or not any(p.startswith(case['quote']) for p in paragraphs)
                or ('Jun 21, 2026', case['responsibility']) not in awards):
            fail('same own current Imperial role and personally awarded NLP research funding must both remain')
    return copy.deepcopy(proof)
