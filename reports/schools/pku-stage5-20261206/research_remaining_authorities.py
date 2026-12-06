"""Collect original authority candidates, without making identity decisions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
# Exact homepage printed on Qining's named official profile, not a guessed URL.
url = 'http://www2.coe.pku.edu.cn/subpaget.asp?id=232'
result = W.live(c, url, same_origin=True, min_delay=2)
row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
receipt = dict(person='王启宁', url=url, stock_result=result, basis='Literal homepage on named official AI profile 58e8c6b9a7be4b5db806e7219f1dbf959b6862ad5350267e98759a369dc0fd42')
if row:
    status, sha, raw, content_type = row
    body = zlib.decompress(raw)
    assert hashlib.sha256(body).hexdigest() == sha
    path = ROOT / 'original-sources' / (sha + '.raw')
    path.write_bytes(body)
    receipt.update(status=status, sha256=sha, path=str(path), content_type=content_type)
(ROOT / 'original-sources' / 'qining-primary-fetch-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
c.close()
overlay = ROOT / 'protocol-refresh' / 'overlay'
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'))
env['PKU_REMAINING_BIBLIOGRAPHY'] = str(ROOT / 'remaining-research-candidate-dblp-persons.json.gz')
# These are discovery queries only. Some are literal reviewed/owned forms and
# others are unverified romanization leads. None is admitted by this collection.
code = """import sys,os;from pathlib import Path
sys.argv=['dblp_dump_persons.py','pku']
import dblp_dump_persons as D
names={'Fuqing Yang','Guangming Xie','Long Wang','Qining Wang','Xiyuan Tang','Runsheng Wang','Yu Liu','Yun Ma','Qi Su','Aming Li','Yao Sui','Huang Zhou'}
D.OUT=Path(os.environ['PKU_REMAINING_BIBLIOGRAPHY'])
D.source_targets=lambda school:(set(),{D.base(n) for n in names})
D.main()
"""
subprocess.run([sys.executable, '-u', '-c', code], env=env, check=True)
print('REMAINING_AUTHORITY_RESEARCH_FINISHED', flush=True)
