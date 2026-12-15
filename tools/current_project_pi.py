"""Current source-checked project leadership proves responsibility, never a grant or faculty interval."""
import datetime
import hashlib
import json
import re
import zlib
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

import atlas_paths as P
import school_web as W


def _flat(node):
    return ' '.join(node.get_text(' ', strip=True).split())


def _source(db, proof):
    if not isinstance(proof, dict) or any(not isinstance(proof.get(k), str) or not proof[k].strip()
                                          for k in ('url', 'sha256', 'quote', 'observed')):
        raise SystemExit('current_project_pi needs complete original source evidence')
    row = db.execute('select status,sha256,raw_zlib,fetched_at,content_type from live where url=? and sha256=?',
                     (proof['url'], proof['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[2]:
        raise SystemExit('current_project_pi needs its exact successful live original')
    raw = zlib.decompress(row[2])
    if hashlib.sha256(raw).hexdigest() != proof['sha256'] or raw.startswith(b'%PDF'):
        raise SystemExit('current_project_pi needs hash-verified original HTML')
    observed = re.sub(r'\D', '', proof['observed'].split('T')[0])
    actual = re.sub(r'\D', '', row[3].split('T')[0])
    if len(observed) != 8 or observed != actual:
        raise SystemExit('current_project_pi observation must retain the actual source date')
    try:
        date = datetime.date(int(observed[:4]), int(observed[4:6]), int(observed[6:8]))
    except ValueError as exc:
        raise SystemExit('current_project_pi has an invalid observation date') from exc
    if not 2016 <= date.year <= 2026:
        raise SystemExit('current_project_pi observation must be inside the study window')
    text = W.flat(W.extract.blocks(raw, row[4] or 'text/html', proof['url']))
    if proof['quote'] not in text:
        raise SystemExit('current_project_pi quote is absent from the actual original')
    return BeautifulSoup(raw, 'html.parser'), date.year


def validate(key, entry):
    """Validate one literal own-profile PI block or one named institutional PI-table row.

    Appointment is an independently checked current faculty observation. This
    path states no grant start/end, no faculty interval and no new lab entity.
    Historical grant/appointment overlap remains the separate original reader.
    """
    if any(entry.get(k) for k in ('historical_appointment', 'source_asserted_grant_period',
                                 'appointment_overlap_supported_years', 'grant_start', 'grant_end')):
        raise SystemExit('current_project_pi supplies a faculty point only, never grant or appointment bounds')
    proof = entry.get('current_project_evidence')
    role = entry.get('faculty_role_evidence')
    if not isinstance(proof, dict) or proof.get('format') not in ('own_profile_project', 'institutional_pi_table',
            'official_profile_own_decra_project', 'official_linked_sole_investigator_award'):
        raise SystemExit('current_project_pi needs an explicit original source format')
    person, project = proof.get('person_name_as_printed'), entry.get('project_identifier')
    if not all(isinstance(v, str) and v.strip() for v in (person, project)) or len(person.split()) < 2:
        raise SystemExit('current_project_pi needs the complete literal person and named project')
    if not isinstance(role, dict) or person not in role.get('quote', ''):
        raise SystemExit('current_project_pi person is absent from its current faculty role')
    path = P.data('cs-related-hand.json', key)
    hands = json.loads(path.read_text()) if path.exists() else []
    if not any(h.get('name') == entry.get('pi') and h.get('unit') == entry.get('unit')
               and h.get('appointment_rank') == entry.get('appointment_rank')
               and all(h.get(k) == role.get(k) for k in ('url', 'sha256', 'quote', 'observed'))
               and not h.get('historical_appointment') for h in hands):
        raise SystemExit('current_project_pi lacks the matching separately reviewed faculty point')
    db = W.con(key)
    soup, project_year = _source(db, entry)
    faculty_soup, faculty_year = _source(db, role)
    if project_year != faculty_year or entry.get('appointment_supported_years') != [faculty_year]:
        raise SystemExit('current_project_pi supports only its independently observed faculty year')
    if proof['format'] == 'own_profile_project':
        if any(entry[k] != role[k] for k in ('url', 'sha256')):
            raise SystemExit('current_project_pi own-profile block must belong to this exact faculty original')
        label = proof.get('principal_investigator_quote')
        if label not in ('Role: Principal Investigator', 'Role: Chief Investigator'):
            raise SystemExit('current_project_pi needs an explicit independent investigator role')
        quote = entry['quote']
        if project not in quote or label not in quote or quote.index(project) >= quote.index(label):
            raise SystemExit('current_project_pi project and investigator role must share one ordered block')
        tail = quote[quote.index(project) + len(project):quote.index(label)]
        if 'Project title:' in tail or re.search(r'\bCo[- ]Investigator\b', quote, re.I):
            raise SystemExit('current_project_pi cannot borrow another project or a co-investigator role')
    elif proof['format'] in ('official_profile_own_decra_project', 'official_linked_sole_investigator_award'):
        from academic_research_responsibility import official_profile_ownership
        if (key != 'sydney' or entry.get('appointment_rank') != 'research'
                or person != entry.get('pi') or entry.get('name', person) != person):
            raise SystemExit('current_project_pi DECRA proof retains the same named qualified research fellow')
        official_profile_ownership(key, dict(role, name=person), db, proof.get('official_role_ownership'))
        if proof['format'] == 'official_profile_own_decra_project':
            if (any(entry[k] != role[k] for k in ('url', 'sha256'))
                    or not re.search(r'\b' + re.escape(person) + r' is an ARC DECRA Fellow\b', role['quote'])
                    or person.split()[0] + "'s ARC DECRA project, " + project not in entry['quote']):
                raise SystemExit('current_project_pi needs this current official fellow\'s explicitly owned named DECRA project')
        else:
            if (project != 'ARC DECRA' or proof.get('literal_profile_href') != entry['url']
                    or not any(urljoin(role['url'], a.get('href', '')) == entry['url']
                               and a.get('href') == proof['literal_profile_href'] for a in faculty_soup.select('a[href]'))
                    or urlsplit(entry['url']).hostname != 'chentaoyue.github.io'
                    or 'I hold an Australian Research Council Discovery Early Career Researcher Award as Sole Investigator.' not in entry['quote']
                    or not re.search(r'\b' + re.escape(person) + r'\b', _flat(soup))
                    or 'ARC DECRA Fellow The University of Sydney' not in _flat(soup)
                    or 'ARC DECRA Fellow' not in role['quote']):
                raise SystemExit('current_project_pi needs the literal official-to-personal link and explicit own sole-investigator award')
    else:
        values = [proof.get(k) for k in ('table_index', 'header_row_index', 'row_index', 'project_column', 'pi_column')]
        if any(type(v) is not int or v < 0 for v in values):
            raise SystemExit('current_project_pi needs exact nonnegative table coordinates')
        table_index, header_index, row_index, project_column, pi_column = values
        try:
            table = soup.find_all('table')[table_index]
            rows = [r for r in table.find_all('tr') if r.find_parent('table') is table]
            headers = rows[header_index].find_all(['td', 'th'], recursive=False)
            cells = rows[row_index].find_all(['td', 'th'], recursive=False)
            header = _flat(headers[pi_column])
            named_project, named_pi = _flat(cells[project_column]), _flat(cells[pi_column])
            row_quote = _flat(rows[row_index])
        except IndexError as exc:
            raise SystemExit('current_project_pi table coordinates are absent from the actual original') from exc
        if (header_index >= row_index or project_column == pi_column
                or header not in ('PI', 'Principal Investigator') or named_project != project
                or person not in named_pi or entry['quote'] != row_quote):
            raise SystemExit('current_project_pi must bind this project and named PI in the same original row')
    return dict(project_identifier=project, current_project_evidence=proof,
                faculty_role_evidence=role, appointment_supported_years=[faculty_year],
                scope='Independent project responsibility only; no grant duration, faculty interval or project-as-lab claim.')
