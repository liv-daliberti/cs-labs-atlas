"""Retain original title pages for the complete combined-affiliation review class.

This is source collection, not acceptance of a paper or author affiliation.
The old private package and failed audit are read-only inputs.
"""
import collections
import gzip
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import urllib.parse
import zlib
from pathlib import Path

import atlas_paths as P
import school_web as W
from pihier.common import school_scope_work, sweep_works
from pihier.names import Name
from pihier.source_metadata import digest, _source_names

out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
out.mkdir(exist_ok=True)
rows = [json.loads(s) for s in gzip.open(P.data('lab_papers.jsonl.gz', 'mbzuai'), 'rt') if s.strip()]
wanted = {r['oa'] for r in rows}
variants = collections.defaultdict(dict)
for work in sweep_works('mbzuai'):
    if work['id'] in wanted:
        variants[work['id']][digest(work)] = work
with sqlite3.connect(P.data('pi-works.sqlite', 'mbzuai').resolve().as_uri() + '?mode=ro', uri=True) as db:
    for identifier, body in db.execute('select id,body from works'):
        if identifier in wanted:
            work = school_scope_work(json.loads(zlib.decompress(body)), 'mbzuai')
            variants[identifier][digest(work)] = work
assert wanted <= variants.keys()
with gzip.open(out / 'all-native-source-variants.json.gz', 'wt') as stream:
    json.dump(variants, stream, ensure_ascii=False)
candidates, unresolved = [], []
for row in rows:
    exact = [w for w in variants[row['oa']].values() if _source_names(w) == row['byline']]
    own = []
    for work in exact:
        for author in work.get('authorships') or []:
            matches_id = (author.get('author') or {}).get('id') == row['authorship']['author_id']
            name = author.get('raw_author_name') or (author.get('author') or {}).get('display_name')
            if matches_id and Name([row['authorship']['raw_name']]).match(name):
                own.append((work, author))
    if not own:
        unresolved.append(dict(pi=row['pi'], oa=row['oa'], reason='native source authorship needs individual replay'))
        continue
    work, author = own[0]
    raw = ' '.join(author.get('raw_affiliation_strings') or [])
    count = len(author.get('institutions') or [])
    if count < 3 and not re.search('[αβγδεζηθλξ]', raw):
        continue
    candidates.append(dict(pi=row['pi'], oa=row['oa'], doi=row.get('doi'), title=row['title'],
                           work_sha256=digest(work), institutions=count, raw_affiliation=raw))
(out / 'affiliation-inventory.json').write_text(json.dumps(dict(candidates=candidates, unresolved_source_rows=unresolved), ensure_ascii=False, indent=2) + '\n')

audit = out.parent.parent.parent / 'mbzuai-independent-dates-20261214/paper-audit-r1'
cache = out / 'affiliation-captures.sqlite'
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
targets = {}
for candidate in candidates:
    work = variants[candidate['oa']][candidate['work_sha256']]
    for location in [work.get('primary_location') or {}] + list(work.get('locations') or []):
        url = location.get('pdf_url')
        if not url:
            continue
        discovery = 'literal PDF location in frozen native source'
        if urllib.parse.urlsplit(url).hostname in {'arxiv.org', 'export.arxiv.org'}:
            match = re.search(r'(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$', urllib.parse.urlsplit(url).path)
            if not match:
                continue
            identifier = match[1]
            url = f'https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/{identifier.split(".")[0]}/{identifier}v1.pdf'
            discovery = 'exact frozen arXiv identifier; approved public bulk original v1, not a claim about later versions'
        target = targets.setdefault(url, dict(url=url, discovery=discovery, claims=[]))
        claim = dict(pi=candidate['pi'], oa=candidate['oa'], work_sha256=candidate['work_sha256'])
        if claim not in target['claims']:
            target['claims'].append(claim)
(out / 'affiliation-targets.json').write_text(json.dumps(list(targets.values()), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(candidate_claims=len(candidates), unresolved_source_rows=len(unresolved), targets=len(targets))), flush=True)
originals = out / 'affiliation-originals'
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
        path = originals / (sha + '.http-body')
        path.write_bytes(raw)
        receipt.update(status=status, sha256=sha, captured=at, content_type=content_type, source_file=str(path))
        if status == 200 and raw.startswith(b'%PDF'):
            for mode, options in [('raw', ['-raw']), ('layout', ['-layout'])]:
                result = subprocess.run(['pdftotext', *options, '-f', '1', '-l', '2', str(path), '-'], capture_output=True, text=True, timeout=90)
                (originals / (sha + '.' + mode + '.txt')).write_text(result.stdout)
                receipt[mode + '_extraction_status'] = result.returncode
    receipts.append(receipt)
    (out / 'affiliation-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    if i % 10 == 0 or i == len(targets):
        print(json.dumps(dict(done=i, total=len(targets), statuses=dict(collections.Counter(str(r['status']) for r in receipts)))), flush=True)
print('Affiliation original collection complete; human source review remains separate.', flush=True)
