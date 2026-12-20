"""Inventory original current EPFL person cards; never admit or repair a row."""
import collections
import hashlib
import json
import re
import runpy
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import student_recall as R
import visiting_roles as V


BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'current-person-card-inventory.r8.v2.json'
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def main():
    assert Path(P.CODE).resolve() == (BASE / 'candidate').resolve()
    assert not OUT.exists(), 'Preserve previous inventory attempts'
    board_path = BASE / 'research.json'
    board = json.loads(board_path.read_text())
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    candidates = collections.defaultdict(set)
    ignored = ('api.openalex', 'orcid.org', 'dblp.org', '/publications', '/papers',
               '/pubs', '/faculty-members', '/about/overview', '/edic-', '/phdstudents')
    for case in board['cases']:
        binding = case['binding']
        url = binding.get('url') or ''
        if not url or R.THESIS_URL.search(url) or any(x in url for x in ignored):
            continue
        for source in [binding.get('source') or {}] + (binding.get('source') or {}).get('snapshots', []):
            if source.get('status') == 200 and source.get('sha256'):
                candidates[url, source['sha256']].add(binding['pi'])
    for pi, members in native.items():
        for member in members:
            for relation in member.get('relations', []):
                for source in relation.get('sources', []):
                    url = source.get('url') or ''
                    if not url or R.THESIS_URL.search(url) or any(x in url for x in ignored):
                        continue
                    for sha in (source.get('sha256'), source.get('original_sha256')):
                        if sha:
                            candidates[url, sha].add(pi)
    pages = []
    source_attempts = []
    scanned = 0
    for (url, sha), pis in sorted(candidates.items()):
        version = H['original'](url, sha)
        if not version:
            source_attempts.append(dict(url=url, sha256=sha, bindings=sorted(pis), status='original_not_recovered'))
            continue
        if version['year'] not in (2025, 2026):
            source_attempts.append(dict(source=H['summary'](version), status='earlier_source_version'))
            continue
        assert hashlib.sha256(version['raw']).hexdigest() == sha
        scanned += 1
        try:
            decoded = version['raw'].decode('utf-8')
            decoder = 'strict_utf8'
        except UnicodeDecodeError:
            decoded = version['raw']
            decoder = 'document_encoding_fallback_quotes_still_required'
        soup = BeautifulSoup(decoded, 'html.parser')
        source_text = R.page_text(version['raw'])
        cards, seen = [], set()
        for node in soup.select('[itemtype$="/Person"], .contact-list-row'):
            name_node = node.select_one('[itemprop="name"]')
            role_node = node.select_one('[itemprop="jobTitle"]')
            if name_node is None or role_node is None:
                continue
            name = name_node.get_text(' ', strip=True)
            title = role_node.get_text(' ', strip=True)
            href = name_node.get('href')
            if not name or not title or (name, title, href) in seen:
                continue
            seen.add((name, title, href))
            quote = name + ' ' + title
            if R.norm_text(quote) not in source_text:
                raise ValueError(('Person-card text not in original response', url, name, title))
            cards.append(dict(name=name, literal_job_title=title, person_href=href, quote=quote,
                              dom_family='schema_person_or_contact_list'))
        # Another deployed EPFL layout: h3 identity followed by a scoped Position dt/dd.
        for node in soup.select('.card-body'):
            name_node = node.select_one('h3 a[href*="people.epfl.ch"]')
            if name_node is None:
                continue
            label = next((x for x in node.select('dl dt') if x.get_text(' ', strip=True) == 'Position'), None)
            role_node = label.find_next_sibling('dd') if label is not None else None
            if role_node is None:
                continue
            name = name_node.get_text(' ', strip=True)
            title = role_node.get_text(' ', strip=True)
            href = name_node.get('href')
            if not name or not title or (name, title, href) in seen:
                continue
            seen.add((name, title, href))
            quote = name + ' Position ' + title
            if R.norm_text(quote) not in source_text:
                raise ValueError(('Position-card text not in original response', url, name, title))
            cards.append(dict(name=name, literal_job_title=title, person_href=href, quote=quote,
                              dom_family='h3_scoped_position_definition'))
        # This is a shared source-format inventory, not an admission rule.
        selected = cards and any(re.search(r'student|(?<!post)doctoral|doctorant|étudiant|etudiant', c['literal_job_title'], re.I) for c in cards)
        source_attempts.append(dict(source=H['summary'](version), bindings=sorted(pis),
                                    parsed_cards=len(cards), selected=bool(selected), decoder=decoder,
                                    unparsed_person_template=not cards and bool(soup.select('[class*="person-card"],[class*="contact-list"]'))))
        if selected:
            for card in cards:
                card['native_name_matches'] = {
                    pi: [r['name'] for r in native.get(pi, []) if R.name_match(card['name'], r['name'])]
                    for pi in sorted(pis)}
            pages.append(dict(source=H['summary'](version), binding_PIs=sorted(pis),
                              faculty_cards=[c for c in cards if re.search(r'professor', c['literal_job_title'], re.I)],
                              archive_currentness_warning=bool(re.search(r'no longer updated|plus tenue à jour', version['text'], re.I)),
                              headings=[h.get_text(' ', strip=True) for h in soup.select('h1,h2,h3,h4')],
                              cards=cards))
        if scanned % 100 == 0:
            print(json.dumps(dict(scanned=scanned, matching_pages=len(pages))), flush=True)
    visiting = []
    for layer, pi, row in V.rows_of('epfl'):
        signal = V.signal(row)
        if signal:
            visiting.append(dict(layer=layer, pi=pi, name=row['name'], role=row.get('role'),
                                 source_signal=signal, source_record=row))
    result = dict(school='epfl', native_job=33026033,
                  scientific_inputs_changed=False,
                  qualification='Original-byte metadata inventory only. No source ownership, student role, identity, admission, correction or audit verdict is decided by this inventory. Every proposed action needs exact independent source review.',
                  research_board_sha256=hashlib.sha256(board_path.read_bytes()).hexdigest(),
                  students_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest(),
                  scanned_current_source_versions=scanned, pages=pages,
                  source_attempts=source_attempts,
                  researched_visiting_signals=visiting)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(OUT), pages=len(pages), cards=sum(len(p['cards']) for p in pages),
                          visiting_signals=len(visiting))), flush=True)


if __name__ == '__main__':
    main()
