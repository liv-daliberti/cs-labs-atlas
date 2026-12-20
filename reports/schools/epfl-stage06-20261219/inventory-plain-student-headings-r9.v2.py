"""Find current roster layouts beyond person cards; no names are admitted."""
import collections
import json
import re
import runpy
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'plain-student-heading-inventory.r9.v2.json'
H = runpy.run_path(str(BASE / 'recall_evidence.py'))
REPORT = Path(__file__).resolve().parent
HEAD = re.compile(r'(?i)^(?:(?:our|current|former|past|previous|visiting|external|remote|research|summer|graduate|undergraduate|master.?s?|msc|ms|bachelor.?s?|bsc|bs|doctoral|ph\.?d\.?|semester|projects?|students?|interns?|recent|graduates?|assistants?|researchers?|scholars?|and|other|alumni|people|the|lab|team)[\s,/&:()–—-]*)+$')


def hashes(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ('sha256', 'original_sha256') and isinstance(child, str) and re.fullmatch('[a-f0-9]{64}', child):
                yield child
            else:
                yield from hashes(child)
    elif isinstance(value, list):
        for child in value:
            yield from hashes(child)


def main():
    assert not OUT.exists(), 'Preserve all inventory attempts'
    assert Path(P.CODE).resolve() == (BASE / 'candidate').resolve()
    known = set()
    for filename in ('independent-current-person-card-source-facts.json', 'independent-current-person-card-source-facts.v2.json', 'independent-r8-error-source-cohort-review.json', 'independent-r9-precision-error-source-class-facts.json'):
        known.update(hashes(json.loads((REPORT / filename).read_text())))
    candidates = collections.defaultdict(set)
    for pi, bindings in H['by'].items():
        for binding in bindings:
            url = binding.get('url') or ''
            if not url or R.THESIS_URL.search(url) or any(x in url for x in ('people.epfl.ch/', 'api.openalex', 'orcid.org', 'dblp.org', '/publications', '/papers', '/pubs', '/about/overview', '/faculty-members', '/phdstudents', '/notes-de-cours')):
                continue
            src = binding.get('source') or {}
            for v in [src] + src.get('snapshots', []):
                if v.get('status') == 200 and v.get('sha256'):
                    candidates[url, v['sha256']].add(pi)
    pages = []
    missing = []
    seen = set()
    for (url, sha), pis in sorted(candidates.items()):
        v = H['original'](url, sha)
        if not v:
            missing.append(dict(url=url, sha256=sha, pis=sorted(pis), status='helper_unrecovered_not_absence'))
            continue
        if v['year'] not in (2025, 2026) or (v['url'], sha) in seen:
            continue
        seen.add((v['url'], sha))
        soup = BeautifulSoup(v['raw'], 'html.parser')
        main = soup.find('main') or soup.find(id='content') or soup
        headings = []
        for node in main.find_all(re.compile('^h[1-6]$')):
            label = node.get_text(' ', strip=True)
            if node.find_parent(['header', 'nav', 'footer']):
                continue
            if len(label) > 130 or not re.search(r'(?i)student|intern|master|doctoral|ph\.?d|semester|bachelor', label) or not HEAD.fullmatch(label):
                continue
            heads_before = [x.get_text(' ', strip=True) for x in node.find_all_previous(re.compile('^h[1-6]$'), limit=4)]
            headings.append(dict(heading=label, tag=node.name, preceding_headings=heads_before, former_context=bool(re.search(r'(?i)former|past|previous|alumni', ' '.join([label] + heads_before)))))
        if headings:
            standard = len(main.select('[itemtype$="/Person"], .contact-list-row, .card-body'))
            pages.append(dict(source=H['summary'](v), bound_pis=sorted(pis), standard_person_cards=standard, heading_inventory=headings, has_existing_independent_source_hash=sha in known, qualification='Headings only; no roster completeness, currentness, owner/student role or admission conclusion. Earlier independent receipts remain scoped to their own source/context judgments.'))
    payload = dict(school='epfl', status='layout_inventory_only', native_bindings=R.bindings('epfl'), source_pages=pages, helper_unrecovered=missing, scientific_inputs_changed=False)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(registered_pages=len(candidates), recovered_recent_pages=len(seen), roster_heading_pages=len(pages), missing=len(missing))))
    for row in pages:
        if not row['standard_person_cards']:
            print(json.dumps(dict(source=row['source'], pis=row['bound_pis'], headings=[h['heading'] for h in row['heading_inventory']]), ensure_ascii=False))


if __name__ == '__main__':
    main()
