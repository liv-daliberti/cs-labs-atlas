"""One literal official URL, private normal-policy cache; no source application or host retries."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
from school_hosts import NEVER_CONTACT

q = W.P.SCRATCH / 'stage5-whu-source-20261207'
q.mkdir(exist_ok=True)
(q / 'source-bytes').mkdir(exist_ok=True)
target = q / 'tian-primary-captures.sqlite'
url = 'https://jszy.whu.edu.cn/tiantian123/en/index.htm'
host = urlsplit(url).hostname.lower()
assert not any(host == x or host.endswith('.' + x) for x in NEVER_CONTACT)
W.db_path = lambda key: target
c = W.con('whu')
seeds = [W.P.data('school-captures.sqlite', 'whu')]
for name in ['whu50-1121', 'pku5-ts75-whu140-1120', 'pku25-ts100-whu160-1120']:
    p = W.P.SCRATCH / name / 'captures.sqlite'
    if p.exists():
        seeds.append(p)
seed_receipts = []
for path in seeds:
    s = sqlite3.connect('file:' + str(path) + '?mode=ro', uri=True)
    tables = {x[0] for x in s.execute('select name from sqlite_master where type="table"')}
    counts = {}
    for table in ['robots', 'blocked']:
        count = 0
        if table in tables:
            for row in s.execute('select * from ' + table + ' where host=?', (host,)):
                c.execute('insert or ignore into ' + table + ' values (' + ','.join('?' for _ in row) + ')', row)
                count += 1
        counts[table] = count
    if 'live' in tables:
        for row in s.execute('select * from live where url=? or (status in(401,403,429,999) and (url like ? or url like ?))',
                             (url, 'https://' + host + '/%', 'http://' + host + '/%')):
            c.execute('insert or ignore into live values (' + ','.join('?' for _ in row) + ')', row)
    seed_receipts.append(dict(path=str(path), source_readonly=True, policy_rows=counts))
    s.close()
c.commit()
c.close()
c = W.con('whu')
before = c.execute('select status,sha256 from live where url=?', (url,)).fetchone()
result = W.live(c, url)
row = c.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
receipt = dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], literal_requested_url=url,
               seed_receipts=seed_receipts, cached_exact_preimage=before, normal_client_returned=result is not None,
               followed_redirect=False, endpoint_retries=False, canonical_writes=[], scientific_source_writes=[])
if row:
    body = zlib.decompress(row[2]) if row[2] else b''
    assert hashlib.sha256(body).hexdigest() == row[1]
    artifact = q / 'source-bytes' / row[1]
    artifact.write_bytes(body)
    receipt.update(status=row[0], sha256=row[1], content_type=row[3], fetched_at=row[4], artifact=str(artifact))
else:
    receipt['withheld'] = 'Robots or inherited host policy; no alternate URL or retry attempted.'
c.close()
(q / 'tian-primary-recovery-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(receipt, ensure_ascii=False))
