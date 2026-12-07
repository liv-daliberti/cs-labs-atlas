"""Collect finite declared primary sources without changing frozen NTU scientific inputs."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import sys
import zlib
from urllib.parse import urlsplit

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
from school_hosts import NEVER_CONTACT
option = sys.argv[1:]
assert option in ([], ['--podno'], ['--wei-cheng'], ['--cheng'], ['--bridges'], ['--cheng-deposits'])
podno = option == ['--podno']
wei_cheng = option == ['--wei-cheng']
cheng = option == ['--cheng']
case = ('ntu-cheng-primary-1207' if cheng else 'ntu-wei-cheng-1207') if (cheng or wei_cheng) else ('ntu-wang-podno-1207' if podno else 'ntu-wang-currentwork-1207')
bridges = option == ['--bridges']
if bridges:
    case = 'ntu-wei-cheng-bridges-1207'
deposits = option == ['--cheng-deposits']
if deposits:
    case = 'ntu-cheng-publisher-deposits-1207'
out = W.P.SCRATCH / 'first40-stage05-20261203' / case
out.mkdir(exist_ok=True)
target = out / 'captures.sqlite'
assert not target.exists()
seed = W.P.SCRATCH / 'stage5-ntu-20261206/two-name-alias-independent-primary-captures.sqlite'
with sqlite3.connect(seed.as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(target) as dest:
    source.backup(dest)
W.db_path = lambda key: target
con = W.con('ntu')
canonical = W.P.data('school-captures.sqlite', 'ntu')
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
paper = '2504.18513' if podno else '2603.14798'
urls = ([
    'https://arxiv.org/abs/2602.20102',
    'https://arxiv.org/pdf/2602.20102',
    'https://arxiv.org/pdf/2512.11999',
    'https://dr.ntu.edu.sg/entities/person/Yanyan-Cheng',
] if wei_cheng else [f'https://arxiv.org/abs/{paper}', f'https://arxiv.org/pdf/{paper}'])
if cheng:
    urls = [
        'https://www.dess.tsinghua.edu.cn/__local/6/30/0D/066073D2A860D3F2B1B7A9E2640_4B104D42_AFEA7B.pdf',
        'https://data.pnnl.gov/group/nodes/person/13290',
        'https://www.asiaoceania.org/aogs2025/public.asp?page=key_lectures-CHENG.asp',
    ]
if bridges:
    urls = [
        'https://www.bu.edu/codes/people/',
        'https://repository.library.noaa.gov/view/noaa/52828/noaa_52828_DS1.pdf',
        'https://orcid.org/0000-0002-2065-6512',
        'https://agupubs.onlinelibrary.wiley.com/doi/abs/10.1029/2021MS002603',
    ]
if deposits:
    urls = [
        'https://api.crossref.org/works/10.1029/2021MS002603',
        'https://api.crossref.org/works/10.1029/2017WR021875',
    ]
rows = []
for url in urls:
    host = (urlsplit(url).hostname or '').lower()
    if any(host == blocked or host.endswith('.' + blocked) for blocked in NEVER_CONTACT):
        receipt = {'url': url, 'normal_client_returned': False, 'withheld': 'R-HOST-01 school_hosts.NEVER_CONTACT: no request'}
        rows.append(receipt)
        print(json.dumps(receipt), flush=True)
        continue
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
    'scope': 'Finite declared primary sources (actual source version/year remains literal), normal robots/refusal/redirect policy only. No proxy, alternate-host retry, whole-person ID, identity/date/period approval, or frozen candidate change.',
    'scientific_and_canonical_writes': []}, ensure_ascii=False, indent=2) + '\n')
