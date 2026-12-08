"""Preserve literal own-page identity-link leads; never write scientific decisions."""
import hashlib
import html
import json
import re
from urllib.parse import urljoin
import sqlite3
import zlib
import school_web as W
import atlas_paths as P

root = P.SCRATCH / 'stage5-ntu-20261206'
source = root / 'remaining-primary-research-v2.json'
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
originals = root / 'remaining-ownpage-originals'
originals.mkdir(exist_ok=True)
cases = json.loads(source.read_text())['cases']
targets = {}
for case in cases:
    for card in case['own_card_leads'] + case.get('own_table_leads', []):
        for link in card['links']:
            url = html.unescape(link['href']).strip()
            if (not url.startswith(('http://', 'https://')) or any(s in url for s in
                    ['scholar.google.', 'linkedin.com', 'sciencesites.org', 'time.com', 'knowledge.wharton.',
                     'doi.org/', 'pnas.org/', 'wcms-prod-admin.ntu.edu.sg', 'dr.ntu.edu.sg'])):
                continue
            targets.setdefault(url, []).append(dict(name=case['name'], official_card=card))
    for admission in case['source_admissions']:
        url = admission.get('profile_url')
        if url and 'dr.ntu.edu.sg' not in url:
            targets.setdefault(url, []).append(dict(name=case['name'], source_admission=admission))


# All collection state is private; canonical capture/robots rows are read-only seeds.
W.db_path = lambda key: root / 'remaining-ownpage-captures.sqlite'
collector = W.con('ntu')
canonical = sqlite3.connect('file:' + str(P.data('school-captures.sqlite', 'ntu')) + '?mode=ro', uri=True)
for table in ['robots', 'blocked']:
    for row in canonical.execute('SELECT * FROM ' + table):
        collector.execute('INSERT OR IGNORE INTO ' + table + ' VALUES (' + ','.join('?' for _ in row) + ')', row)
for url in targets:
    row = canonical.execute('SELECT * FROM live WHERE url=?', (url,)).fetchone()
    if row:
        collector.execute('INSERT OR IGNORE INTO live VALUES (' + ','.join('?' for _ in row) + ')', row)
collector.commit()
canonical.close()
# Rehydrate copied block decisions and use ordinary repository policy, no relaxed opt-in.
collector.close()
collector = W.con('ntu')


def fetch(item):
    url, owners = item
    result = dict(url=url, owner_leads=owners)
    try:
        allowed, delay = W.robots_ok(collector, url)
        result['robots_allowed'] = allowed
        result['crawl_delay'] = delay
        if not allowed:
            return dict(result, withheld='robots policy or unavailable policy; not an identity finding')
        response = W.live(collector, url)
        if response is None:
            return dict(result, withheld='host policy block; not an identity finding')
        status, sha, _ = response
        row = collector.execute('SELECT raw_zlib FROM live WHERE url=?', (url,)).fetchone()
        raw = zlib.decompress(row[0]) if row and row[0] else b''
        assert not raw or hashlib.sha256(raw).hexdigest() == sha
        artifact = originals / sha if sha else None
        if artifact:
            artifact.write_bytes(raw)
        text = raw.decode('utf-8', 'replace')
        links = [html.unescape(m.group(1)) for m in re.finditer(r'''href\s*=\s*["']([^"']+)["']''', text, re.I)]
        return dict(result, status=status, sha256=sha, artifact=str(artifact) if artifact else None,
                    literal_identity_link_leads=[u for u in links if re.search('orcid.org/|dblp.org/pid/', u, re.I)],
                    own_relative_navigation=[urljoin(url, u) for u in links if re.search('publications|research|about|cv|team|people', u, re.I)])
    except Exception as exc:
        return dict(result, error=str(exc))


path = root / 'remaining-ownpage-fetch.json'
assert not path.exists() or not json.loads(path.read_text()).get('complete'), path
output = []
receipt = dict(input=str(source), input_sha256=source_hash, targets=len(targets), results=output, complete=False,
               notice='Read-only literal link leads only. Each page owner and individual anchor context require actual review. Shared-page links and contrary owner names cannot bind a PI; missing links or failed/withheld fetches are not negative identity findings.')
for item in sorted(targets.items()):
    output.append(fetch(item))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(item[0], output[-1].get('status'), output[-1].get('withheld', ''), flush=True)
receipt['complete'] = True
path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(targets=len(targets), successful=sum(r.get('status') == 200 for r in output), link_leads=sum(bool(r.get('literal_identity_link_leads')) for r in output), output=str(path))), flush=True)
