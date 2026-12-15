"""Seal the complete source collection without replacing retained originals."""
import collections
import hashlib
import json
import os
from pathlib import Path

out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
raw = (out / 'publisher-receipts.json').read_bytes()
receipts = json.loads(raw)
targets = json.loads((out / 'targets.json').read_text())
assert len(receipts) == len(targets) == 2541
assert {r['url'] for r in receipts} == {t['url'] for t in targets}
for row in receipts:
    assert hashlib.sha256((out / 'originals' / row['source_file']).read_bytes()).hexdigest() == row['sha256']
target = out / 'publisher-receipts-final.json'
if target.exists():
    assert target.read_bytes() == raw, 'Never replace a sealed collection.'
else:
    with target.open('xb') as stream:
        stream.write(raw)
summary = dict(complete=True, responses=len(receipts), statuses=dict(collections.Counter(str(r['status']) for r in receipts)),
               receipts_sha256=hashlib.sha256(raw).hexdigest(), all_original_hashes_replayed=True)
(out / 'publisher-source-seal.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary), flush=True)
