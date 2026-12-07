"""Capture five finite primary-source leads using the normal school client."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
out = W.P.SCRATCH / 'first40-stage05-20261203/pku-fuqing-source-1207'
db = out / 'primary-captures.sqlite'
assert not db.exists()
source = W.db_path('pku')
if source.exists():
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as before, sqlite3.connect(db) as after:
        before.backup(after)
W.db_path = lambda key: db
con = W.con('pku')
urls = ['https://www.sei.pku.edu.cn/People/Faculty.htm',
        'https://www.sei.pku.edu.cn/About.htm',
        'https://cs.pku.edu.cn/English/Research/Research_Areas/Software_Engineering.htm',
        'https://cs.pku.edu.cn/info/1234/2157.htm',
        'https://yaoguopku.github.io/papers/Zhao-JCRD-08.pdf']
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
            target = out / ('primary-' + sha + '.raw')
            target.write_bytes(raw)
            receipt['original'] = str(target)
        receipt.update(status=status, sha256=sha, content_type=kind, captured_at=captured)
    rows.append(receipt)
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
(out / 'primary-capture-receipt.json').write_text(json.dumps({'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
    'seeded_capture_database': str(source), 'private_database': str(db), 'requests': rows,
    'scope': 'Finite first-party institutional profiles and one coauthor-owned primary paper. Normal robots, persistent host refusals and exact-target redirect policy retained. Discovery only; no identity, chronology, paper or absence decision.',
    'canonical_writes': []}, ensure_ascii=False, indent=2) + '\n')
