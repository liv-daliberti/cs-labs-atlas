"""Pin reviewed sources and retain original owned identity evidence before native build."""
import base64
import csv
import datetime
import gzip
import hashlib
import json
import os
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P

OUT = Path(os.environ['RUTGERS_REPORT'])


def main():
    decisions = json.loads((OUT / 'review-decisions.json').read_text())
    aliases = json.loads((OUT / 'name-aliases.json').read_text())
    wanted = list(aliases.values()) + list(decisions.get('primary_identity_review', {}).values())
    wanted += [e for ps in decisions['owned_bibliographies'].values() for e in ps.values()]
    cache = sqlite3.connect((OUT / 'history-captures.sqlite').as_uri() + '?mode=ro', uri=True)
    original = sqlite3.connect(P.data('school-captures.sqlite', 'rutgers').as_uri() + '?mode=ro', uri=True)
    profiles=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))['profiles']
    retained = {}
    for proof in wanted:
        sha = proof['sha256']
        if sha in retained:
            continue
        if proof.get('source_type')=='official_bulk_profile':
            raw=profiles[proof['url']]['body'].encode()
            assert hashlib.sha256(raw).hexdigest()==sha
            retained[sha]=dict(url=proof['url'],sha256=sha,raw_base64=base64.b64encode(raw).decode(),source_type='official_bulk_profile')
            continue
        row = cache.execute('select body from pages where sha256=? and status=200', (sha,)).fetchone()
        if not row:
            row = original.execute('select raw_zlib from live where sha256=? and status=200', (sha,)).fetchone()
        assert row, ('Primary original unavailable', proof['url'])
        raw = zlib.decompress(row[0])
        assert hashlib.sha256(raw).hexdigest() == sha
        retained[sha] = dict(url=proof['url'], sha256=sha, raw_base64=base64.b64encode(raw).decode())
    with gzip.open(OUT / 'identity-primary-originals.json.gz', 'wt') as f:
        json.dump(list(retained.values()), f, ensure_ascii=False)
    inventory = list(csv.DictReader((OUT / 'papers.csv').open()))
    initial = list(csv.DictReader((OUT / 'initial-papers.csv').open()))
    def same(a, b):
        return a['pi'] == b['pi'] and (any(a[k] and a[k] == b[k] for k in ['openalex', 'doi', 'dblp']) or (a['title'] == b['title'] and a['year'] == b['year']))
    by_pi = {}
    for row in inventory:
        by_pi.setdefault(row['pi'], []).append(row)
    expected_pis=len(json.loads(Path(json.loads((OUT/'receipt.json').read_text())['inputs']['pis.json']['path']).read_text()))
    assert len(by_pi) == expected_pis and all(any(same(a, b) for b in by_pi[a['pi']]) for a in initial)
    with gzip.open(OUT / 'frozen-source-papers.csv.gz', 'wb') as f:
        f.write((OUT / 'papers.csv').read_bytes())
    names = ['identity-bindings-school.json', 'census-overrides-school.json', 'post-snapshot-works.json', 'paper-claim-review.json']
    paths = {name: P.reviewed_path(name, 'rutgers', code=OUT.parents[2]) for name in names}
    for name in ['dblp-persons.json.gz', 'integration-dblp-xml.json.gz', 'openalex-source-works.jsonl.gz', 'all-years-api-proposals.json.gz', 'all-years-api-source-works.jsonl.gz', 'review-decisions.json', 'history-decisions.json', 'frozen-source-papers.csv.gz', 'identity-primary-originals.json.gz', 'owned-doi-identity-records.json.gz']:
        paths['report/' + name] = OUT / name
    paths={name:path for name,path in paths.items() if path.exists()}
    manifest = {name: dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size) for name, path in paths.items()}
    doc = dict(school='rutgers', frozen_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), pi_count=expected_pis,
               original_inventory_associations_preserved=len(initial), source_associations=len(inventory), identity_originals=len(retained), files=manifest)
    (OUT / 'source-freeze.json').write_text(json.dumps(doc, indent=2) + '\n')
    print('Frozen', len(inventory), 'source associations,',expected_pis,'PIs,', len(retained), 'owned primary originals')


if __name__ == '__main__':
    main()
