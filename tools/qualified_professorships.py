"""A narrow, raw-source witness for TU cooperation professorships (rank other).

This verifies one institutional HTML family, not a Professor substring or a
home-department assignment. Independent own-group evidence remains mandatory.
"""
import hashlib
import re
import unicodedata
import zlib
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

FORMAT = 'tudarmstadt_qualified_academic_professorship_v1'


def _flat(value):
    return ' '.join(unicodedata.normalize('NFC', value).split()) if isinstance(value, str) else ''


def _same(left, right):
    return _flat(left).casefold() == _flat(right).casefold()


def validate(key, entry, connection):
    proof = entry.get('qualified_academic_professorship')
    if proof is None:
        return None

    def fail(message):
        raise SystemExit('qualified academic professorship: ' + message)

    if (key != 'tudarmstadt' or not isinstance(proof, dict)
            or proof.get('format') != FORMAT or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'other'
            or proof.get('source_unit') != 'ETIT' or entry.get('unit') != 'ETIT'
            or any(entry.get(field) is not None for field in (
                'historical_appointment', 'dated_role_observation', 'dated_listing',
                'dated_roster', 'structured_role_observation'))):
        fail('needs the supported qualified institutional role, original rank other and no inferred dates')
    name = entry.get('pi') or entry.get('name')
    if (not isinstance(name, str) or not _same(name, proof.get('name', ''))
            or entry.get('name') and not _same(name, entry['name'])):
        fail('person binding differs')
    if entry.get('pi') and entry.get('kind') != 'own_group':
        fail('rank other requires separately verified academic own-group evidence')
    profile, group = proof.get('profile'), proof.get('academic_group')
    if not isinstance(profile, dict) or not isinstance(group, dict):
        fail('needs exact named profile and academic group source witnesses')

    def original(source):
        url, sha = source.get('url'), source.get('sha256')
        try:
            parsed = urlsplit(url) if isinstance(url, str) else None
            port = parsed.port if parsed else None
        except ValueError:
            fail('invalid source URL')
        if (not parsed or parsed.scheme != 'https' or parsed.fragment or parsed.query
                or not (parsed.hostname or '').endswith('.tu-darmstadt.de')
                or parsed.username or parsed.password or port
                or not isinstance(sha, str) or not re.fullmatch('[0-9a-f]{64}', sha)):
            fail('needs an exact institutional HTTPS URL and raw hash')
        row = connection.execute('select status, raw_zlib from live where url=? and sha256=?', (url, sha)).fetchone()
        if not row or row[0] != 200 or not row[1]:
            fail('exact successful original is missing')
        try:
            raw = zlib.decompress(row[1])
        except zlib.error:
            fail('invalid original bytes')
        if hashlib.sha256(raw).hexdigest() != sha:
            fail('raw source hash differs')
        soup = BeautifulSoup(raw, 'html.parser')
        return soup, _flat(soup.get_text(' ', strip=True))

    person_dom, person_text = original(profile)
    group_dom, group_text = original(group)
    headings = person_dom.select('h1 [itemprop="name"]')
    if len(headings) != 1 or not _same(headings[0].get_text(' ', strip=True), name):
        fail('profile must have exactly this own full name')
    title, role_quote = profile.get('qualified_title'), profile.get('role_quote')
    if (title not in ('Kooperationsprofessor', 'Kooperationsprofessorin')
            or not isinstance(role_quote, str) or _flat(role_quote) not in person_text
            or not re.search(r'\b' + re.escape(title) + r'\b', role_quote)
            or 'Technische Universität Darmstadt' not in role_quote):
        fail('needs the literal qualified TU academic professorship, not an industry title')
    if not _same(entry.get('role', ''), title):
        fail('must retain the literal qualified academic title')
    bridges = [a for a in person_dom.select('a[href]')
               if _same(a.get_text(' ', strip=True), 'Homepage des Lehrstuhls')]
    if len(bridges) != 1 or urljoin(profile['url'], bridges[0]['href']) != group['url']:
        fail('own named profile must link to this exact academic unit')
    unit = group.get('unit_name')
    if (not isinstance(unit, str) or len(unit.strip()) < 4
            or unit.casefold() in ('unknown', 'unresolved', 'other')):
        fail('needs the actual named academic unit')
    group_headings = [h for h in group_dom.select('h1')
                      if _flat(h.get_text(' ', strip=True)).startswith(unit)]
    if len(group_headings) != 1:
        fail('academic group title differs')
    academic_quote, research_quote = group.get('academic_role_quote'), group.get('research_group_quote')
    if (not isinstance(academic_quote, str) or _flat(academic_quote) not in group_text
            or name not in academic_quote or 'cooperation professorship' not in academic_quote
            or 'holding a professorship at TU Darmstadt' not in academic_quote
            or not isinstance(research_quote, str) or _flat(research_quote) not in group_text
            or not research_quote.startswith('Our research group ')):
        fail('needs explicit named TU professorship and separate own academic research-group statements')
    professors, scientific_section = [], False
    for table in group_dom.select('table'):
        section = None
        for row in table.select('tr'):
            header = row.find('th', colspan=True)
            if header:
                section = _flat(header.get_text(' ', strip=True))
                scientific_section |= section == 'Scientific Staff'
                continue
            if section == 'Professors' and row.get('itemtype') == 'https://schema.org/Person':
                professors.append(row)
    if len(professors) != 1 or not scientific_section:
        fail('academic own-group attribution is ambiguous or lacks the actual academic staff section')
    professor = professors[0]
    names, areas = professor.select('[itemprop="name"]'), professor.select('.working-areas')
    if (len(names) != 1 or not _same(names[0].get_text(' ', strip=True), name)
            or len(areas) != 1 or not _same(areas[0].get_text(' ', strip=True), unit)):
        fail('named academic professor row or own unit differs')
    expected = group if entry.get('pi') else profile
    expected_quote = research_quote if entry.get('pi') else role_quote
    if (entry.get('url') != expected['url'] or entry.get('sha256') != expected['sha256']
            or _flat(entry.get('quote', '')) != _flat(expected_quote)):
        fail('operative role/group evidence must match its exact witness source and quote')
    return proof
