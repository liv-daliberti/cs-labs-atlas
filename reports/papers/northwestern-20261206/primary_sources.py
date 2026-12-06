"""Retain publication citations and owned-page links from all 127 PI profiles."""
import csv
import json
import re
import sqlite3
import zlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

import atlas_paths as P
import school_web as W

OUT = Path(__file__).resolve().parent
DENY = {'dblp.org', 'dblp.uni-trier.de', 'dblp.dagstuhl.de', 'orcid.org', 'scholar.google.com', 'web.archive.org'}
PUB = re.compile(r'\b(publications?|papers?|bibliography)\b', re.I)
OWN = re.compile(r'homepage|home page|personal (?:web)?site|website|research (?:group|lab)|laboratory', re.I)
YEAR = re.compile(r'\b(201[6-9]|202[0-6])\b')


def allowed(url):
    h = urlsplit(url).hostname or ''
    return url.startswith(('https://', 'http://')) and not any(h == d or h.endswith('.' + d) for d in DENY) and not re.search(r'\.(?:pdf|jpg|png|zip|pptx?)(?:$|\?)', url, re.I)


def main():
    target = OUT / 'primary-captures.sqlite'
    if not target.exists():
        source = sqlite3.connect(f"file:{P.data('school-captures.sqlite', 'northwestern')}?mode=ro", uri=True)
        with sqlite3.connect(target) as dest:
            source.backup(dest)
        source.close()
    W.db_path = lambda key: target
    c = W.con('northwestern')
    pis = json.loads(P.data('pis.json', 'northwestern').read_text())
    cen = {p['name']: p for p in json.loads(P.data('census-faculty.json', 'northwestern').read_text())['faculty']}
    def previous(name):
        path = OUT / name
        return list(csv.DictReader(path.open())) if path.exists() else []
    receipts = previous('primary-source-pages.csv')
    citations = previous('primary-publication-citations.csv')
    links = previous('publication-source-links.csv')
    completed = {r['pi'] for r in receipts}
    for i, pi in enumerate(pis):
        name = pi['pi']
        if name in completed:
            continue
        official = (cen.get(name) or {}).get('profile_url') or (pi.get('lab') or {}).get('url')
        kind = 'official_profile'
        if not official:
            official = (pi.get('piBasis') or {}).get('url')
            kind = 'faculty_basis_page'
        queue = [(official, kind, '')] if official else []
        seen = set()
        for url, kind, parent in queue:
            url = url.split('#', 1)[0]
            if url in seen or not allowed(url) or len(seen) >= 4:
                continue
            seen.add(url)
            try:
                result = W.live(c, url)
                stored = c.execute('select status,sha256,raw_zlib from live where url=?', (url,)).fetchone()
                status = result[0] if result else 'access_policy_or_host_block'
                sha = stored[1] if stored else ''
                receipts.append(dict(pi=name, url=url, kind=kind, parent_url=parent, status=status, sha256=sha))
                if status != 200 or not stored:
                    continue
                soup = BeautifulSoup(zlib.decompress(stored[2]), 'html.parser')
                main = soup.find('main') or soup
                for a in main.select('a[href]'):
                    label = a.get_text(' ', strip=True)
                    dest = urljoin(url, a.get('href', ''))
                    if PUB.search(label) or OWN.search(label):
                        links.append(dict(pi=name, source_url=url, anchor=label, target_url=dest, sha256=sha))
                    if not allowed(dest) or dest.split('#')[0] == url:
                        continue
                    if kind == 'official_profile' and OWN.search(label) and not any(x in label.lower() for x in ['university website', 'school website']):
                        if len(queue) < 3:
                            queue.append((dest, 'official_linked_homepage', url))
                    elif PUB.search(label) and len(label) < 60 and urlsplit(dest).hostname == urlsplit(url).hostname:
                        if len(queue) < 5:
                            queue.append((dest, 'linked_publication_list', url))
                for li in main.select('li'):
                    if li.find('li'):
                        continue
                    text = li.get_text(' ', strip=True)
                    years = YEAR.findall(text)
                    urls = [urljoin(url, a['href']) for a in li.select('a[href]')]
                    scholarly = any(re.search(r'doi\.org|arxiv\.org|\.pdf(?:$|\?)|acm\.org/doi|ieeexplore|openreview\.net|proceedings', u, re.I) for u in urls)
                    if years and 60 < len(text) < 2000 and (scholarly or text.count(';') >= 2):
                        citations.append(dict(pi=name, years=';'.join(sorted(set(years))), citation_text=text,
                                              paper_links=json.dumps(urls, ensure_ascii=False), source_url=url, source_sha256=sha))
            except Exception as exc:
                receipts.append(dict(pi=name, url=url, kind=kind, parent_url=parent, status='error:' + type(exc).__name__, sha256=''))
                print(name, url, type(exc).__name__, str(exc)[:200], flush=True)
        if not seen:
            receipts.append(dict(pi=name, url=official or '', kind=kind, parent_url='', status='no_usable_live_profile', sha256=''))
        print(json.dumps(dict(done=i + 1, pi=name, pages=len(seen), total_citations=len(citations))), flush=True)
        for filename, rows, fields in [('primary-source-pages.csv', receipts, ['pi', 'url', 'kind', 'parent_url', 'status', 'sha256']),
                                      ('primary-publication-citations.csv', citations, ['pi', 'years', 'citation_text', 'paper_links', 'source_url', 'source_sha256']),
                                      ('publication-source-links.csv', links, ['pi', 'source_url', 'anchor', 'target_url', 'sha256'])]:
            with (OUT / filename).open('w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)
    print('complete', len(pis), len(receipts), len(citations), flush=True)


if __name__ == '__main__':
    main()
