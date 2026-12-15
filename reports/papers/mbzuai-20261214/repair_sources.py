"""Inventory the complete frozen paper population and retain publisher originals.

No source record or native scientific output is edited by this collector.
Network requests use school_web policy, with cached audit originals reused first.
"""
import collections
import gzip
import hashlib
import json
import os
import sqlite3
import urllib.parse
import zlib
from pathlib import Path

import atlas_paths as P
import school_web as W
from pihier.common import ndoi, norm_title


def decoded(body):
    if isinstance(body, str):
        return json.loads(body)
    try:
        body = zlib.decompress(body)
    except zlib.error:
        pass
    return json.loads(body)


out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
out.mkdir(exist_ok=True)
rows = [json.loads(s) for s in gzip.open(P.data('lab_papers.jsonl.gz', 'mbzuai'), 'rt') if s.strip()]
pis = json.loads(P.data('pis.json', 'mbzuai').read_text())
people = json.load(gzip.open(P.data('dblp-dump-persons-school.json.gz', 'mbzuai'), 'rt'))['persons']
owned = {}
for pi in pis:
    titles = collections.defaultdict(list)
    for pid in pi.get('dblp', []):
        for pub in people.get(pid, {}).get('pubs', []):
            if pub.get('type') in {'article', 'inproceedings', 'incollection'} and not pub['key'].startswith(('journals/corr/', 'journals/eccc/')):
                titles[norm_title(pub.get('title'))].append(dict(pid=pid, record=pub))
    owned[pi['pi']] = titles
editions = []
for row in rows:
    pubs = owned[row['pi']].get(norm_title(row['title']), [])
    if row['type'] == 'preprint' and pubs:
        editions.append(dict(pi=row['pi'], oa=row['oa'], title=row['title'], published=pubs))
(out / 'edition-inventory.json').write_text(json.dumps(editions, ensure_ascii=False, indent=2) + '\n')
unique = {row['oa']: row for row in rows}
targets = {}
for row in unique.values():
    doi = ndoi(row.get('doi'))
    if doi and not doi.startswith(('10.48550/', '10.1101/', '10.64898/', '10.2139/')):
        url = 'https://api.crossref.org/works/' + urllib.parse.quote(doi, safe='')
        targets[url] = dict(url=url, doi=doi, oa=row['oa'], kind='publisher_deposit', discovery='exact DOI of the complete frozen native population')
for row in editions:
    for pub in row['published']:
        for value in pub['record'].get('dois', []):
            doi = ndoi(value)
            if doi and not doi.startswith('10.48550/'):
                url = 'https://api.crossref.org/works/' + urllib.parse.quote(doi, safe='')
                targets.setdefault(url, dict(url=url, doi=doi, kind='owned_published_edition', discovery='exact DOI from independently bound owned DBLP bibliography'))
(out / 'targets.json').write_text(json.dumps(list(targets.values()), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(native_links=len(rows), unique_works=len(unique), preprints_with_owned_editions=len(editions), publisher_targets=len(targets))), flush=True)

# Preserve raw native preimages independently from collected publisher responses.
wanted = set(unique)
raw_works = {}
with sqlite3.connect(P.data('pi-works.sqlite', 'mbzuai').resolve().as_uri() + '?mode=ro', uri=True) as db:
    for identifier, body in db.execute('select id,body from works'):
        if identifier in wanted:
            raw_works[identifier] = decoded(body)
if wanted - raw_works.keys():
    with sqlite3.connect(P.data('openalex-sweep.sqlite', 'mbzuai').resolve().as_uri() + '?mode=ro', uri=True) as db:
        for (body,) in db.execute('select body from pages'):
            page = decoded(body)
            for work in page if isinstance(page, list) else page.get('results', []):
                if work['id'] in wanted and work['id'] not in raw_works:
                    raw_works[work['id']] = work
assert wanted <= raw_works.keys(), sorted(wanted - raw_works.keys())
with gzip.open(out / 'native-work-preimages.json.gz', 'wt') as stream:
    json.dump(raw_works, stream, ensure_ascii=False)

audit = out.parent.parent.parent / 'mbzuai-independent-dates-20261214/paper-audit-r1'
cache = out / 'publisher-captures.sqlite'
W.db_path = lambda school: cache
con = W.con('mbzuai')
for source in [P.data('school-captures.sqlite', 'mbzuai'), audit / 'primary-captures.sqlite']:
    with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as old:
        for table in ['robots', 'blocked', 'live']:
            for record in old.execute('select * from ' + table):
                con.execute('insert or ignore into ' + table + ' values (' + ','.join('?' for _ in record) + ')', record)
con.commit()
con.close()
con = W.con('mbzuai')
originals = out / 'originals'
originals.mkdir(exist_ok=True)
receipts = []
for i, target in enumerate(targets.values(), 1):
    W.live(con, target['url'])
    result = con.execute('select status,sha256,raw_zlib,fetched_at,content_type from live where url=?', (target['url'],)).fetchone()
    receipt = dict(target)
    if result is None:
        receipt['status'] = 'policy_or_access_hold'
    else:
        status, sha, body, at, content_type = result
        raw = zlib.decompress(body)
        assert hashlib.sha256(raw).hexdigest() == sha
        (originals / (sha + '.json')).write_bytes(raw)
        receipt.update(status=status, sha256=sha, captured=at, content_type=content_type, source_file=sha + '.json')
    receipts.append(receipt)
    (out / 'publisher-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    if i % 25 == 0 or i == len(targets):
        print(json.dumps(dict(done=i, total=len(targets), statuses=dict(collections.Counter(str(r['status']) for r in receipts)))), flush=True)
print('Publisher source collection complete.', flush=True)
