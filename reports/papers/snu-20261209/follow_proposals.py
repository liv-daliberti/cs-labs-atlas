"""Propose exact professor/publication hrefs and ordinary stored redirect targets."""
import hashlib
import json
import re
import sqlite3
import zlib
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import atlas_paths as P
import school_config as S

root = P.SCRATCH / 'snu-papers-20261209'
assert P.CODE.resolve() == (root / 'private-snu').resolve()
targets = json.loads((root / 'homepage-targets.json').read_text())
db = sqlite3.connect(P.data('school-captures.sqlite', 'snu'))
have = {url: (status, sha, raw) for url, status, sha, raw in db.execute('select url,status,sha256,raw_zlib from live')}
pending_hosts = {urlsplit(r['url']).hostname for r in targets if r['url'] not in have}
skip = re.compile(r'dblp\.|orcid\.|scholar\.google|linkedin|facebook|twitter|accounts\.google|youtube|doi\.org|login|sign.?in', re.I)
label = re.compile(r'professor|principal investigator|\bPI\b|people|team|members|publications|\bCV\b|about me|biography|교수|논문|연구책임자', re.I)
out = {}
for parent in targets:
    url = parent['url']
    if url not in have:
        continue
    status, sha, packed = have[url]
    if not packed:
        continue
    raw = zlib.decompress(packed)
    assert hashlib.sha256(raw).hexdigest() == sha
    candidates = []
    if status in (301, 302, 303, 307, 308):
        response = json.loads(raw)
        if response.get('location'):
            candidates.append((urljoin(url, response['location']), 'literal HTTP Location', 'ordinary redirect'))
    elif status == 200:
        soup = BeautifulSoup(raw, 'html.parser')
        hits = []
        for a in soup.find_all('a', href=True):
            text = ' '.join(a.get_text(' ', strip=True).split())
            if label.search(text) and len(text) <= 100:
                target = urljoin(url, a['href']).split('#')[0]
                if urlsplit(target).hostname == urlsplit(url).hostname:
                    hits.append((target, text, 'literal same-host professor/publication link'))
        # Separate professor pages and publication lists are the useful depth.
        hits.sort(key=lambda r: (not bool(re.search(r'professor|\bPI\b|교수|principal', r[1], re.I)), len(r[0])))
        candidates.extend(list(dict.fromkeys(hits))[:4])
        for m in soup.find_all('meta'):
            if str(m.get('http-equiv', '')).lower() == 'refresh':
                match = re.search(r'(?i)url\s*=\s*(.+)$', str(m.get('content') or ''))
                if match:
                    candidates.append((urljoin(url, match.group(1).strip(' \"\'')), 'literal meta refresh', 'ordinary page redirect'))
    for target, literal, why in candidates:
        host = urlsplit(target).hostname or ''
        if (not target.startswith(('http://', 'https://')) or target in have or skip.search(target)
                or S.host_use('snu', host) != 'live' or host in pending_hosts):
            continue
        if host == 'sites.google.com':
            prefix = '/'.join(urlsplit(url).path.split('/')[:3])
            if not urlsplit(target).path.startswith(prefix + '/'):
                continue
        out.setdefault(target, dict(pi=parent['pi'], url=target, source_url=url, sha256=sha,
                                    literal=literal, why=why, status='proposal_only'))
rows = list(out.values())
(root / 'follow-url-proposals.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(proposed=len(rows), deferred_pending_hosts=len(pending_hosts))))
for r in rows:
    print(json.dumps(r, ensure_ascii=False))
