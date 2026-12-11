"""Read exact previously discovered WHU roster captures into private storage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_config as SC
import school_web as W

root = P.SCRATCH / 'whu-s4l-resume-20261211'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--resume-database', type=Path)
parser.add_argument('--resume-sha256')
args = parser.parse_args()
out = root / ('capture-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
private = out / 'captures.sqlite'
original = P.data('school-captures.sqlite', 'whu')
if args.resume_database:
    assert args.resume_database.resolve().is_relative_to(root.resolve())
    assert hashlib.sha256(args.resume_database.read_bytes()).hexdigest() == args.resume_sha256
    original = args.resume_database
with sqlite3.connect(original.resolve().as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(private) as b:
    a.backup(b)
W.db_path = lambda key: private
db = W.con('whu')
charter = SC.get('whu')
assert any(h['host'] == 'cs.whu.edu.cn' and h['use'] == 'wayback-only' for h in charter['hosts'])
manifest = Path(__file__).with_name('known-captures.json')
rows = json.loads(manifest.read_text())
assert len(rows) == 20
priority = ['20210128080133', '20191211051622', '20220308171643', '20220706223104',
            '20220108012246', '20210419082345', '20190515080533']
rows = sorted(rows, key=lambda r: (priority.index(r['timestamp']) if r['timestamp'] in priority else len(priority), r['timestamp']))
receipts = []
for row in rows:
    assert row['original'].startswith(('http://cs.whu.edu.cn/', 'http://cs.whu.edu.cn:80/', 'https://cs.whu.edu.cn/'))
    assert row['timestamp'][:4] in ('2019', '2021', '2022')
    print('EXACT_CAPTURE', row['timestamp'], row['original'], flush=True)
    cap, status, sha, blocks = W.capture(db, row['timestamp'], row['original'], row['original'], 'CS')
    receipts.append(dict(**row, capture_url=cap, http_status=status, sha256=sha, blocks=len(blocks)))
    (out / 'capture-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('CAPTURE_RESULT', status, sha, len(blocks), flush=True)
    if status in (401, 403, 429, 999):
        print('STOP_ACCESS_REFUSAL', status, flush=True)
        break
result = dict(school='whu', snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
              manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
              private_database=str(private), captures=receipts,
              checkpoint_source=str(original.resolve()),
              canonical_writes=False, scientific_acceptance=False)
(out / 'receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('PRIVATE_CAPTURE_FINISHED', out, flush=True)
