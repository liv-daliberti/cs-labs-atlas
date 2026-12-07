"""Verify exact captured owned biography bytes without changing its source or decisions."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import zlib
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
p=web.P.SCRATCH/'first40-stage05-20261203/pku-yufei-nextbatch-1207/yufei-separate-faculty-start-proposal.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(p)=='6847da20cf8323052ac038d463ae1c2129cd2703b1fe61c1cfcd5f7a243a9c04'
d=json.loads(p.read_text());s=d['source'];body=Path(s['artifact']).read_bytes();assert hashlib.sha256(body).hexdigest()==s['sha256']
with sqlite3.connect(Path(s['capture_provenance']['database']).resolve().as_uri()+'?mode=ro',uri=True) as con:
 row=con.execute('select fetched_at,status,sha256,content_type,raw_zlib from live where url=?',(s['url'],)).fetchone()
 assert row and row[1]==200 and row[2]==s['sha256'] and zlib.decompress(row[4])==body
text=BeautifulSoup(body,'html.parser').get_text(' ',strip=True)
for key in ['literal_start_quote','literal_current_role_context','preceding_chronology']:assert d[key] in text
assert 'Yufei Ma / 马宇飞' in text and 'yufei.ma@pku.edu.cn' in text
print(json.dumps(dict(url=s['url'],sha256=s['sha256'],fetched_at=row[0],status=row[1],byte_equal=True,all_three_actual_career_contexts_exact=True)))
