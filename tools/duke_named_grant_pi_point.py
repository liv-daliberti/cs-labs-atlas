"""One named Duke grant PI point, retaining the source's qualified appointment.

The grant closed before retrieval. Its stated project dates never become an
employment interval, a current PI claim, a sole-owned group or a new lab.
"""
import copy

from research_group_leadership import INTERVAL_FIELDS


FORMAT = 'duke_official_named_closed_research_grant_pi_v1'
KIND = 'personal_research_funding_responsibility'
NAME = 'Mark L. Palmeri'
ROLE = 'Principal Investigator'
QUALIFIED_ROLE = 'Professor of the Practice in the Department of Biomedical Engineering'
QUALIFIED_YEARS = '2020 - Present'
TITLE = ('mHealth Tympanometer: A Digital Innovation to Address Preventable Childhood Hearing Loss '
         'in Low- and Middle -Income Countries')
ADMIN = 'Biomedical Engineering'
AWARDER = 'University of Arkansas for Medical Sciences'
PROFILE_HREF = '/person/mark.palmeri'
GRANT_HREF = '/grant/302647'
GRANT = dict(url='https://scholars.duke.edu' + GRANT_HREF,
             sha256='2e7153f89c4926a84ba0ffcb34a9830d7f7d97acf8581309995278ccf10a31e0',
             observed='2026-12-15T17:36:50')
RESEARCH = dict(url='https://scholars.duke.edu' + PROFILE_HREF + '/research',
                sha256='5db58e0b687ecba0efcc4d5acf23ee261b76c11575854b4c25633f1e21c8a9bb',
                observed='2026-12-15T17:28:14')
QUALIFICATION = dict(url='https://scholars.duke.edu' + PROFILE_HREF + '/academic-experience',
                     sha256='0e9de61fd8ca3a0cd25778b75f171c4aef252b9e3caba7f02d6bd9982755d563',
                     observed='2026-12-11T18:38:37')
GRANT_PERIOD = dict(start='2022-05-15', end='2026-07-31', start_quote='May 15, 2022',
                    end_quote='July 31, 2026', scope='Source-stated project dates only; not employment bounds.')
POINT = dict(date='2022-05-15', date_quote='May 15, 2022', precision='day',
             kind='explicit_research_project_record')
QUOTE = ('Duke Scholars Principal Investigator Mark L. Palmeri Biomedical Engineering '
         'Administered By Biomedical Engineering Awarded By University of Arkansas for Medical Sciences '
         'Start Date May 15, 2022 End Date July 31, 2026')


def validate(key, entry, connection, proof):
    """Replay the named PI, Duke administrator and explicit Practice qualification.

    The source grant/award start supplies this historical responsibility point.
    The separately printed 2020–Present qualification is retained as source
    context; no employment calendar or December 2026 leadership is inferred.
    """
    from academic_research_responsibility import original, soup, one, flat

    def fail(reason):
        raise SystemExit('Duke named historical grant PI point: ' + reason)

    fields = {'format', 'source_name', 'project_title', 'administering_unit', 'awarder',
              'source_grant_period', 'owned_research_profile', 'qualified_appointment',
              'qualification_role', 'qualification_years_as_printed', 'point'}
    if (key != 'duke' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != FORMAT or proof['source_name'] != NAME
            or entry.get('name') != NAME or entry.get('unit') != key or entry.get('role') != ROLE
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'teaching'
            or proof['project_title'] != TITLE or proof['administering_unit'] != ADMIN
            or proof['awarder'] != AWARDER or proof['source_grant_period'] != GRANT_PERIOD
            or proof['qualification_role'] != QUALIFIED_ROLE
            or proof['qualification_years_as_printed'] != QUALIFIED_YEARS
            or proof['point'] != POINT or entry.get('dated_role_observation') != POINT
            or entry.get('source_role_observation_point') != POINT['date']
            or entry.get('quote') != QUOTE
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or entry.get('lab_units') not in (None, [])
            or any(k in entry for k in ('structured_role_observation', 'research_group_leadership',
                'qualified_academic_professorship', 'academic_project_leadership',
                'teaching_role_observation', 'current_project_evidence', 'project_identifier',
                'source_asserted_grant_period', 'appointment_overlap_supported_years'))):
        fail('needs this named historical project point, original teaching rank and separate source dates')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('PI basis must retain the same qualified subject and funding-responsibility kind')
    if ({k: entry.get(k) for k in GRANT} != GRANT or proof['owned_research_profile'] != RESEARCH
            or proof['qualified_appointment'] != QUALIFICATION):
        fail('needs the exact three original source receipts')
    grant = soup(original(connection, GRANT))
    research = soup(original(connection, RESEARCH))
    qualification = soup(original(connection, QUALIFICATION))
    if flat(one(grant, 'h1.entity-title').get_text(' ', strip=True)) != TITLE:
        fail('named project is absent from its grant original')
    if flat(one(grant, '.entity-type').get_text(' ', strip=True)) != 'Research Grant':
        fail('needs the actual research grant record')
    card = one(grant, 'a.contributor-author-card-link')
    if (card.get('href') != PROFILE_HREF
            or flat(one(card, '.contributor-author-card-text-1st-line').get_text(' ', strip=True)) != ROLE
            or flat(one(card, '.contributor-author-card-text-2nd-line').get_text(' ', strip=True)) != NAME
            or flat(one(card, '.contributor-author-card-text-3rd-line').get_text(' ', strip=True)) != ADMIN):
        fail('PI role, full name and Duke unit must share the same original linked contributor card')
    expected = {'Administered By': ADMIN, 'Awarded By': AWARDER,
                'Start Date': GRANT_PERIOD['start_quote'], 'End Date': GRANT_PERIOD['end_quote']}
    for label, value in expected.items():
        labels = [h for h in grant.select('h2.entity-detail-block-header')
                  if flat(h.get_text(' ', strip=True)) == label]
        if not labels or any(h.find_next_sibling('div') is None
                             or flat(h.find_next_sibling('div').get_text(' ', strip=True)) != value for h in labels):
            fail('grant administrator, awarder and closed project dates must retain their actual distinct labels')
    for document in (research, qualification):
        if (flat(one(document, 'h1 > span.pr-3').get_text(' ', strip=True)) != NAME
                or flat(one(document, '.sub-h1').get_text(' ', strip=True)) != QUALIFIED_ROLE):
            fail('separate faculty originals must retain the same full subject and Practice qualification')
    current = one(qualification, 'h2#current-positions')
    if flat(current.get_text(' ', strip=True)) != 'Current Duke Appointments & Affiliations':
        fail('qualification must be explicitly placed at Duke')
    positions = [d for d in current.parent.find_all('div', recursive=False)
                 if d.select_one('span.t') is not None
                 and flat(d.select_one('span.t').get_text(' ', strip=True)) == QUALIFIED_ROLE]
    if (len(positions) != 1
            or flat(one(positions[0], 'span.y').get_text(' ', strip=True)) != QUALIFIED_YEARS
            or [flat(a.get_text(' ', strip=True)) for a in positions[0].select('a.just-link-color')]
                != [ADMIN, 'Pratt School of Engineering']):
        fail('needs the explicit 2020–Present Practice episode in the same Duke administering unit')
    link = one(research, 'a[href="' + GRANT_HREF + '"]')
    block = link.parent.parent
    spans = block.find_all('span', recursive=False)
    if (flat(link.get_text(' ', strip=True)) != TITLE or len(spans) != 4
            or flat(spans[0].get_text(' ', strip=True)) != 'Research'
            or flat(spans[1].get_text(' ', strip=True)).rstrip(' ·') != ROLE
            or flat(spans[2].get_text(' ', strip=True)).rstrip(' ·') != 'Awarded by ' + AWARDER
            or flat(spans[3].get_text(' ', strip=True)) != '2022 - 2026'):
        fail('owned research profile must link this exact project with its own PI role and project years')
    return copy.deepcopy(proof)
