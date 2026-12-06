"""Collect narrowly owned PKU originals and complete research DBLP candidates."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import zlib
import os

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'original-sources'
OUT.mkdir(exist_ok=True)
db = ROOT / 'research-captures.sqlite'
if not db.exists():
    source = sqlite3.connect(P.data('school-captures.sqlite', 'pku').resolve().as_uri() + '?mode=ro', uri=True)
    target = sqlite3.connect(db)
    source.backup(target)
    target.close()
    source.close()
W.db_path = lambda key: db
c = W.con('pku')
receipts = []
for url in ['http://yuchaolab.cn/paper.html', 'https://cs.pku.edu.cn/info/1083/1708.htm', 'https://www.ai.pku.edu.cn/info/1139/1252.htm']:
    result = W.live(c, url, refresh=True)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(url=url, result=result, original_db=str(db))
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = OUT / (sha + '.raw')
        path.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(item)
    print('PRIMARY_FETCH', url, result[:2] if result else None, flush=True)
(OUT / 'new-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
c.close()
# Use the stock parser and its full two streamed passes with explicit RESEARCH
# targets. These names/PIDs are queries only and do not bind a source person.
overlay = ROOT / 'protocol-refresh' / 'overlay'
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'))
code = """import sys;from pathlib import Path
sys.argv=['dblp_dump_persons.py','pku']
import dblp_dump_persons as D
names={'Shenda Hong','Leye Wang','Zhaofei Yu','Jiahuan Zhou','Qingchao Chen','Yuchao Yang'}
D.OUT=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__import__('os').environ['PKU_RESEARCH_DBLP_OUT'])
D.source_targets=lambda school:({'https://dblp.org/pid/146/8262','https://dblp.org/pid/07/8764'},{D.base(n) for n in names})
D.main()
"""
env['PKU_RESEARCH_DBLP_OUT'] = str(ROOT / 'owned-candidate-dblp-persons.json.gz')
subprocess.run([sys.executable, '-u', '-c', code], env=env, check=True)
print('PKU_PRIMARY_RESEARCH_FINISHED', flush=True)
