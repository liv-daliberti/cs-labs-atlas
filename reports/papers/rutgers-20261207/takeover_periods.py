"""Apply individually reviewed chronology, verifying the retained original bytes."""
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P

OUT = Path(os.environ['RUTGERS_REPORT'])
SESSION = 'codex-rutgers-takeover-1207'


def main():
    sources = {(r['pi'], r['url']): r for r in json.loads((OUT / 'takeover-sources.json').read_text())}
    retained = OUT / 'takeover-retained-website-sources.json.gz'
    if retained.exists():
        with gzip.open(retained, 'rt') as f:
            for r in json.load(f):
                sources.setdefault((r['pi'], r['url']), r)
    for line in (OUT / 'history-results.jsonl').read_text().splitlines():
        r = json.loads(line)
        for p in r['pages']:
            if p.get('status') == 200:
                sources.setdefault((r['pi'], p['url']), dict(pi=r['pi'], **p))
    databases = [sqlite3.connect((OUT / 'history-captures.sqlite').as_uri() + '?mode=ro', uri=True),
                 sqlite3.connect(P.data('school-captures.sqlite', 'rutgers').as_uri() + '?mode=ro', uri=True)]
    path = P.reviewed_path('census-overrides-school.json', 'rutgers', code=OUT.parents[2])
    overrides = json.loads(path.read_text())
    reviewed = []
    originals = {}
    for d in json.loads((OUT / 'takeover-period-decisions.json').read_text()):
        r = sources[(d['pi'], d['url'])]
        assert r.get('status') == 200 and 'truncated' not in (r.get('note') or ''), d
        text = ' '.join(r['text'].split())
        quotes = []
        for pattern in d['quote_patterns']:
            match = re.search(pattern, text, re.I)
            assert match, ('Exact appointment passage missing', d['pi'], pattern)
            quotes.append(match.group())
        sha = r['sha256']
        if r.get('raw_base64'):
            raw = base64.b64decode(r['raw_base64'])
        else:
            row = databases[0].execute('select body from pages where sha256=? and status=200', (sha,)).fetchone()
            if not row:
                row = databases[1].execute('select raw_zlib from live where sha256=? and status=200', (sha,)).fetchone()
            assert row, ('Original source bytes missing', d['pi'], sha)
            raw = zlib.decompress(row[0])
        assert hashlib.sha256(raw).hexdigest() == sha
        originals[sha] = dict(url=d['url'], sha256=sha, raw_base64=base64.b64encode(raw).decode())
        evidence = dict(url=d['url'], sha256=sha, quote=' '.join(quotes),
                        observed=r.get('at'), kind='faculty_start', reviewed_by=SESSION, reviewed_on='2026-12-07')
        target = overrides.setdefault(d['pi'], {})
        if d.get('kind') == 'year_proof':
            proof = dict(evidence, observed=d['observed'], kind='dept_listing:' + d.get('department', 'CS'), rank=d['rank'])
            proofs = target.setdefault('year_proofs', [])
            if not any(p.get('url') == proof['url'] and p.get('observed') == proof['observed'] for p in proofs):
                proofs.append(proof)
            reviewed.append(dict(pi=d['pi'], year_proof=proof, why=d['why']))
        else:
            period = dict(start=d['start'], end=d.get('end'), asof=d['asof'], evidence=[evidence],
                          reviewed=SESSION + ' original appointment chronology review', why=d['why'])
            periods = target.setdefault('periods', [])
            if not any(p.get('start') == period['start'] and p.get('end') == period['end'] and p.get('asof') == period['asof'] for p in periods):
                periods.append(period)
            reviewed.append(dict(pi=d['pi'], **period))
    path.write_text(json.dumps(overrides, indent=1, ensure_ascii=False) + '\n')
    (OUT / 'takeover-period-review.json').write_text(json.dumps(reviewed, indent=2, ensure_ascii=False) + '\n')
    with gzip.open(OUT / 'takeover-period-originals.json.gz', 'wt') as f:
        json.dump(list(originals.values()), f, ensure_ascii=False)
    print('Reviewed original chronology repairs', len(reviewed), 'faculty', len({r['pi'] for r in reviewed}), flush=True)


if __name__ == '__main__':
    main()
