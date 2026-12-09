"""Retain bounded primary-paper email proposals; never admit an identity."""
import collections
import gzip
import hashlib
import json
import re

import atlas_paths as P
from dblp_recover import polite_get, page1_text
from pi_hierarchy import norm_title
from title_only_binding import name_compatible

root = P.SCRATCH / 'snu-papers-20261209'
contacts = json.loads((root / 'official-email-proposals.json').read_text())
persons = json.load(gzip.open(P.data('dblp-dump-persons-school.json.gz', 'snu'), 'rt'))['persons']
already = {r['pi'] for r in json.loads((root / 'homepage-identifier-proposals.json').read_text())['proposals']}
cache = root / 'primary-email-papers'
cache.mkdir(exist_ok=True)
attempts, proposals = [], []
blocked = False
for name, contact in contacts.items():
    if name in already or blocked:
        continue
    candidates = {pid: r for pid, r in persons.items() if not r.get('disambiguation')
                  and name_compatible(r['names'], contact['aliases'])}
    owner = collections.defaultdict(set)
    for pid, rec in candidates.items():
        for pub in rec['pubs']:
            owner[pub['key']].add(pid)
    for pid, rec in sorted(candidates.items()):
        pubs = sorted([p for p in rec['pubs'] if re.fullmatch(r'journals/corr/abs-\d{4}-\d{4,5}', p['key'])
                       and 2016 <= (p.get('year') or 0) <= 2026 and owner[p['key']] == {pid}],
                      key=lambda p: p['year'], reverse=True)[:2]
        for pub in pubs:
            if len(attempts) >= 120:
                break
            arxiv = pub['key'].split('abs-')[1].replace('-', '.')
            url = f'https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/{arxiv.split(".")[0]}/{arxiv}v1.pdf'
            dest = cache / (arxiv + 'v1.pdf')
            if dest.exists():
                body, status = dest.read_bytes(), 200
            else:
                response = polite_get(url)
                status = response.status_code if response is not None else None
                body = response.content if response is not None else b''
                if status == 200 and body.startswith(b'%PDF'):
                    dest.write_bytes(body)
            attempt = dict(pi=name, pid=pid, key=pub['key'], url=url, status=status)
            attempts.append(attempt)
            if status in (401, 403, 429):
                blocked = True
                break
            if status != 200 or not body.startswith(b'%PDF'):
                continue
            text = page1_text(body)
            (cache / (arxiv + 'v1.page1.txt')).write_text(text)
            attempt.update(sha256=hashlib.sha256(body).hexdigest(), text_sha256=hashlib.sha256(text.encode()).hexdigest())
            email = contact['email'].lower()
            normalized = norm_title(text)
            if (email in re.sub(r'\s+', '', text.lower())
                    and norm_title(pub['title']) in normalized
                    and any(norm_title(re.sub(r'\s+\d{4}$', '', n)) in normalized for n in rec['names'])):
                proposals.append(dict(pi=name, pid=pid, record_names=rec['names'], orcid=rec.get('orcid') or [],
                                      contact=contact, publication=pub, primary=attempt, page1_text=text))
                print(json.dumps(dict(pi=name, pid=pid, key=pub['key'], email=email)), flush=True)
                break
        if blocked:
            break
    (root / 'primary-email-proposals.json').write_text(json.dumps(dict(proposals=proposals, attempts=attempts, provider_held=blocked), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(attempts=len(attempts), proposals=len(proposals), provider_held=blocked)), flush=True)
