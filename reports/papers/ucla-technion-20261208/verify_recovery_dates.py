"""Require dated source evidence or a reviewed per-PI entry for OA recoveries."""
import datetime
import gzip
import hashlib
import json
import sqlite3
import sys
import zlib

import atlas_paths as P
from pihier.common import POST_SNAPSHOT_CUTOFF, work_sha

school = sys.argv[1]
root = P.SCRATCH / 'ucla-technion-papers-20261208'
source = P.data('dblp-recovered.jsonl.gz', school)
with gzip.open(source, 'rt') as stream:
    rows = [json.loads(line) for line in stream if line.strip()]
needed = {row.get('evidence', {}).get('oa') for row in rows if row.get('evidence', {}).get('basis') == 'openalex_authorship'} - {None}
facts = {}
cache = root / f'{school}-authorworks-source.sqlite'
with sqlite3.connect(cache.as_uri() + '?mode=ro', uri=True) as con:
    for wid, digest, body in con.execute('select id,sha256,body from records'):
        if wid in needed:
            work = json.loads(zlib.decompress(body))
            assert work_sha(work) == digest
            facts.setdefault(wid, dict(created_date=work.get('created_date'), sha256=digest, source=str(cache)))
extra_path = root / f'{school}-recovery-date-source.json'
extra = json.loads(extra_path.read_text())
for wid, entry in extra['records'].items():
    assert work_sha(entry['record']) == entry['sha256']
    facts.setdefault(wid, dict(created_date=entry['record'].get('created_date'), sha256=entry['sha256'], source=str(extra_path)))
review_path = P.data('post-snapshot-works.json', school)
reviewed = set()
for entry in (json.loads(review_path.read_text()).get('works') or {}).values() if review_path.exists() else []:
    if entry.get('reviewed_by') and entry.get('why') and entry.get('record') and work_sha(entry['record']) == entry.get('sha256'):
        reviewed.add((entry['pi'], entry['work']))
before, after, unproven = [], [], []
for row in rows:
    evidence = row.get('evidence') or {}
    if evidence.get('basis') != 'openalex_authorship':
        continue
    wid = evidence.get('oa')
    date = (facts.get(wid) or {}).get('created_date')
    try:
        created = datetime.date.fromisoformat(str(date or '')[:10])
    except ValueError:
        unproven.append(dict(pi=row['pi'], work=wid, reason='creation date not established'))
        continue
    if created <= datetime.date.fromisoformat(POST_SNAPSHOT_CUTOFF):
        before.append(dict(pi=row['pi'], work=wid, **facts[wid]))
    elif (row['pi'], wid) in reviewed:
        after.append(dict(pi=row['pi'], work=wid, **facts[wid]))
    else:
        unproven.append(dict(pi=row['pi'], work=wid, reason='newer record lacks a reviewed per-PI work entry'))
result = dict(school=school, status='pass' if not unproven else 'needs source review',
              interpretation='Creation-date check only; identity, appointment, paper type and independent source review remain separate',
              before_cutoff_rows=len(before), reviewed_newer_rows=len(after), unproven=unproven,
              source_sha256={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in (source, cache, extra_path, review_path) if path.exists()},
              evidence=before + after)
(root / f'{school}-recovery-date-validation.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key not in ('evidence', 'source_sha256')}))
assert not unproven, 'New OA recoveries need creation-date evidence or per-work review'
