"""Capture three literal primary publication leads through the normal client."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
out = W.P.SCRATCH / 'first40-stage05-20261203/pku-fuqing-source-1207'
db = out / 'primary-captures.sqlite'
assert db.exists()
W.db_path = lambda key: db
con = W.con('pku')
batch = os.environ.get('ATLAS_SOURCE_BATCH', 'initial')
assert batch in ('initial', 'jcst')
urls = ['https://www.sei.pku.edu.cn/Research/Recent_Publication.htm',
        'https://www.sciengine.com/doi/pdfView/8166a7be836c4616a58ba718726ab6db',
        'https://isr.uci.edu/icse-06/publicity/ICSE-2006-AP.pdf']
if batch == 'jcst':
    urls = ['https://jcst.ict.ac.cn/en/article/id/1285',
            'https://pubs.acs.org/doi/10.1021/jacs.5c04884']
rows = []
for url in urls:
    result = W.live(con, url)
    row = con.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
    receipt = {'requested_url': url, 'normal_client_result': result is not None}
    if row:
        status, sha, body, kind, captured = row
        raw = zlib.decompress(body) if body else b''
        if raw:
            assert hashlib.sha256(raw).hexdigest() == sha
            target = out / ('publication-lead-' + sha + '.raw')
            target.write_bytes(raw)
            receipt['original'] = str(target)
        receipt.update(status=status, sha256=sha, content_type=kind, captured_at=captured)
    rows.append(receipt)
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
receipt_name = 'publication-lead-capture-receipt.json' if batch == 'initial' else 'jcst-acs-capture-receipt.json'
assert not (out / receipt_name).exists()
(out / receipt_name).write_text(json.dumps({'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
    'requests': rows, 'scope': 'Finite literal first-party/publisher/conference sources only. Normal robots, existing refusals, exact-target redirect policy retained. No proxy or blocked-host retry; no attribution or absence decision.',
    'canonical_writes': []}, ensure_ascii=False, indent=2) + '\n')
