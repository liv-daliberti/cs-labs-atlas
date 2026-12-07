"""Collect four finite next-batch leads without touching the frozen candidate."""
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
out = W.P.SCRATCH / 'first40-stage05-20261203/pku-long-nextbatch-1207'
out.mkdir(exist_ok=True)
target = out / 'captures.sqlite'
assert not target.exists()
seed = W.P.SCRATCH / 'stage5-pku-20261206/research-captures.sqlite'
with sqlite3.connect(seed.as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(target) as dest:
    source.backup(dest)
W.db_path = lambda key: target
con = W.con('pku')
canonical = W.P.data('school-captures.sqlite', 'pku')
with sqlite3.connect(canonical.as_uri() + '?mode=ro', uri=True) as source:
    tables = {r[0] for r in source.execute("select name from sqlite_master where type='table'")}
    for name in ['blocked', 'robots']:
        if name in tables:
            for row in source.execute('select * from ' + name):
                con.execute('insert or ignore into ' + name + ' values (' + ','.join('?' for _ in row) + ')', row)
    if 'live' in tables:
        for row in source.execute('select * from live where status in (401,403,429,999)'):
            con.execute('insert or ignore into live values (' + ','.join('?' for _ in row) + ')', row)
con.commit()
urls = ['https://www.coe.pku.edu.cn/graduate/zsds01/13194.html',
        'https://journals.aps.org/prl/abstract/10.1103/3yby-qq2n',
        'https://www.nature.com/articles/s41586-026-10550-3',
        'https://arxiv.org/pdf/2605.00758']
rows = []
for url in urls:
    result = W.live(con, url)
    row = con.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
    receipt = {'url': url, 'normal_client_returned': result is not None}
    if row:
        status, sha, body, mime, at = row
        raw = zlib.decompress(body) if body else b''
        if raw:
            assert hashlib.sha256(raw).hexdigest() == sha
            artifact = out / (sha + '.raw')
            artifact.write_bytes(raw)
            receipt['original'] = str(artifact)
        receipt.update(status=status, sha256=sha, content_type=mime, captured_at=at)
    rows.append(receipt)
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
(out / 'capture-receipt.json').write_text(json.dumps({'source_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
    'private_seed': str(seed), 'canonical_refusal_seed': str(canonical), 'requests': rows,
    'scope': 'Four finite public primary sources, normal robots/refusal/redirect policy only. No alternate arXiv host, proxy, correction-as-paper, identity/date/period approval, or frozen candidate change.',
    'scientific_and_canonical_writes': []}, ensure_ascii=False, indent=2) + '\n')
