"""Capture one explicitly hashed immutable research URL list through stock access."""
import hashlib
import json
import os
from pathlib import Path
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
targets_path = Path(os.environ['ATLAS_PKU_SOURCE_TARGETS'])
raw_targets = targets_path.read_bytes()
assert hashlib.sha256(raw_targets).hexdigest() == os.environ['ATLAS_PKU_SOURCE_TARGETS_SHA256']
targets = json.loads(raw_targets)
out = ROOT / os.environ['ATLAS_PKU_SOURCE_RECEIPT']
assert out.resolve().is_relative_to(ROOT.resolve()) and not out.exists()
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []
print('FROZEN_TARGETS', str(targets_path), hashlib.sha256(raw_targets).hexdigest(), flush=True)
for target in targets:
    url = target['url']
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(target, stock_result=result)
    if row:
        status, sha, compressed, content_type = row
        body = zlib.decompress(compressed)
        assert hashlib.sha256(body).hexdigest() == sha
        dest = ROOT / 'original-sources' / (sha + ('.pdf' if body.startswith(b'%PDF') else '.raw'))
        if dest.exists():
            assert dest.read_bytes() == body
        else:
            dest.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(dest), content_type=content_type)
    receipts.append(item)
    out.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('SOURCE_BATCH', target['person'], url, result[:2] if result else None, flush=True)
c.close()
