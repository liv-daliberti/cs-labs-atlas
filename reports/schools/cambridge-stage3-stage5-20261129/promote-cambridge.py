"""Deliver the independently reviewed Cambridge native package with byte guards.

Run in the clean canonical environment after the source decisions have landed.
Source caches already contain the backed-up restorations and exact appended
fetch receipts; this script verifies their integration without replacing them.
"""
import argparse
import datetime
import hashlib
import json
import shutil
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
import overlay_root as O

FILES = ('census-faculty.json', 'listings.json', 'census-report.md', 'collection.json.gz',
         'home-departments-school.json', 'pis.json', 'students.json', 'lab_papers.jsonl.gz',
         'student_papers.jsonl.gz', 'report.json', 'copies.json', 'dblp-ids.json',
         'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--apply', action='store_true')
a = p.parse_args()
assert P.overlay_main() is None, 'Use the ordinary canonical paths.sh environment.'
base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
out = base / 'promotion'
out.mkdir(exist_ok=True)
overlay = base / 'cambridge-overlay'
canonical = json.loads((base / 'canonical-data-paths.json').read_text())['cambridge']
sources = json.loads((base / 'candidate-data-paths.json').read_text())
initial = json.loads((overlay / O.RECEIPT).read_text())
current = O.main_hashes(P.CODE, 'cambridge', layout=P.data_layout())
assert not {k: (v, current.get(k)) for k, v in initial.items() if current.get(k) != v}, 'Canonical native data changed; reconcile first.'
frozen = json.loads((out / 'plan.json').read_text()) if a.apply else None
if frozen:
    assert frozen['applied'] is False
rows = []
for name in FILES:
    source, target = Path(sources[name]), P.data(name, 'cambridge')
    assert str(target) == canonical[name]
    assert source.is_file() and source.resolve().is_relative_to(overlay)
    row = dict(name=name, source=str(source), destination=str(target), source_sha256=sha(source),
               before_sha256=sha(target) if target.exists() else None)
    if frozen:
        prior = next(r for r in frozen['rows'] if r['name'] == name)
        assert row == {k: prior[k] for k in row}, name
    rows.append(row)
# Every newly fetched source/denial is already integrated with unchanged original
# bytes and metadata. Check exact rows rather than comparing SQLite file headers.
source_checks = []
with sqlite3.connect(P.data('labpage-audit-captures.sqlite', 'cambridge').resolve().as_uri() + '?mode=ro', uri=True) as target:
    assert target.execute('select count(*) from source_content_repair_history where session=?',
                          ('codex-cambridge-stage3-stage5-1129',)).fetchone()[0] == 10
    for batch in ('fetch-01', 'fetch-02', 'fetch-03', 'fetch-05', 'fetch-06'):
        source = base / 'web-prep' / batch / 'captures-cambridge.sqlite'
        with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as src:
            src.row_factory = sqlite3.Row
            checked = 0
            for record in src.execute('select * from captures'):
                record = dict(record)
                hit = target.execute('select content from captures where url=? and fetched_at=? and sha256 is ? and error is ? limit 1',
                    (record['url'], record['fetched_at'], record['sha256'], record['error'])).fetchone()
                assert hit is not None, record['url']
                if record.get('content') and record.get('sha256'):
                    body = hit[0]
                    try:
                        body = zlib.decompress(body)
                    except zlib.error:
                        pass
                    assert hashlib.sha256(body).hexdigest() == record['sha256']
                checked += 1
        source_checks.append(dict(batch=batch, checked=checked, source_sha256=sha(source)))
if frozen:
    assert source_checks == frozen['canonical_source_integration']
    for row in rows:
        source, target = Path(row['source']), Path(row['destination'])
        backup = out / 'before' / row['name']
        backup.parent.mkdir(exist_ok=True)
        if target.exists():
            assert not backup.exists()
            shutil.copy2(target, backup)
            row['backup'] = str(backup)
        tmp = target.with_name(target.name + '.cambridge-delivery')
        shutil.copyfile(source, tmp)
        tmp.replace(target)
        assert sha(target) == row['source_sha256']
receipt = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), applied=a.apply, rows=rows,
               canonical_source_integration=source_checks,
               note='Exact scientific bytes and original producer/code provenance retained; publication mtime is new. Private incremental receipts stay with the candidate.')
path = out / ('applied.json' if a.apply else 'plan.json')
assert not path.exists()
path.write_text(json.dumps(receipt, indent=2) + '\n')
print(path)
