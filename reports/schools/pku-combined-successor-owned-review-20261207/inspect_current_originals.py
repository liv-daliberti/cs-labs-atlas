"""Fresh primary-source extraction for the actual frozen19 frame; no prior judgments loaded."""
import hashlib
import gzip
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
q=web.P.SCRATCH/'stage5-pku-20261206/final-bounded-owned-audit-nextbatch'
r=web.P.SCRATCH/'stage5-pku-combined-successor-independent-20261207'
r.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'frozen-draw.json':'5a30122f85c42bd8dc05487e79e451437f65cd538c58908d76416c99f58b1efb','frozen-cases.json':'3a886795116fbaf83c57a7e608cd6617a9f0d81ec688632f4e2ecc01ed970954','draw-receipt.json':'84b826dab6c206d8e1e0b7fefbbe861d556da04e1d08ab00db95e95d4facdcda'}
for n,h in expected.items():assert sha(q/n)==h;shutil.copy2(q/n,r/n)
cases=json.loads((r/'frozen-cases.json').read_text());draw=json.loads((r/'frozen-draw.json').read_text());assert len(cases)==19 and {c['person']:c['fingerprint'] for c in cases}==draw['population']
assert not {'陈立军','迟惠生'}&set(draw['population']), 'Reviewer prepared global Chen/Chi proposal; scientific independence would require separate handling.'
locations={}
# These files supply artifact locations only. No prior judgments are read/reused.
for p in [Path('reports/schools/pku-actual13-review-20261206/fresh-original-rehash.json'),Path('reports/schools/pku-stage5-review-20261206/decoded-source-inventory.json'),Path('reports/schools/pku-stage5-review-20261206/identity-source-inventory.json')]:
 d=json.loads(p.read_text());items=d if isinstance(d,list) else list(d.values())
 for e in items:
  if e.get('sha256') and (e.get('artifact') or e.get('path')):locations[e['sha256']]=e.get('artifact') or e.get('path')
def visit(a):
 if isinstance(a,dict):
  h=a.get('sha256');p=a.get('source_file') or a.get('path') or a.get('artifact')
  if h and p:locations[h]=p
  for v in a.values():
   if isinstance(v,(dict,list)):visit(v)
 elif isinstance(a,list):
  for v in a:visit(v)
visit(cases)
for p in (web.P.SCRATCH/'stage5-pku-20261206/original-sources').iterdir():
 h=p.name.split('.')[0]
 if len(h)==64 and p.suffix not in ('.txt','.json','.png') and sha(p)==h:locations[h]=str(p)
for p in (r/'source-bytes').glob('*'):locations[p.name]=str(p)
for p in (web.P.SCRATCH/'first40-stage05-20261203/pku-fuqing-source-1207').glob('primary-*'):
 h=p.name.removeprefix('primary-').split('.')[0]
 if len(h)==64 and p.suffix not in ('.txt','.json','.png') and sha(p)==h:locations[h]=str(p)
needed={}
def require(a):
 if isinstance(a,dict):
  h=a.get('sha256')
  if h and len(h)==64 and a.get('url'):needed.setdefault(h,set()).add(a['url'])
  for k,v in a.items():
   if k in ['metadata_source','source_corpora','entry_added_by'] :continue
   if isinstance(v,(dict,list)):require(v)
 elif isinstance(a,list):
  for v in a:require(v)
for c in cases:
 require(c['stock_facts']['source_items']);require(c['source_override'].get('alias_evidence',[]));require(c['credited_works'])
for folder in ['pku-long-nextbatch-1207','pku-yufei-nextbatch-1207']:
 for p in (web.P.SCRATCH/'first40-stage05-20261203'/folder).glob('*'):
  if p.is_file():
   h=sha(p)
   if h in needed:locations[h]=str(p)
for h in needed:
 p=web.P.SCRATCH/'pku70-ustc5-1119/source-bytes'/h
 if p.is_file():locations[h]=str(p)
rows={};missing=[]
for h,urls in needed.items():
 p=Path(locations.get(h,'/absent'))
 if not p.is_file():missing.append(dict(sha256=h,urls=sorted(urls),attempted=str(p)));continue
 assert sha(p)==h,(p,h)
 b=p.read_bytes();encoding='gzip' if b.startswith(b'\x1f\x8b') else None
 if encoding:b=gzip.decompress(b)
 v=r/(h+'.txt');layout=r/(h+'.layout.txt')
 if b.startswith(b'%PDF'):
  subprocess.run(['pdftotext',str(p),str(v)],check=True);subprocess.run(['pdftotext','-layout',str(p),str(layout)],check=True)
 else:v.write_text(BeautifulSoup(b,'html.parser').get_text(' ',strip=True))
 rows[h]=dict(artifact=str(p),sha256=h,urls=sorted(urls),view=str(v),view_sha256=sha(v),layout=str(layout) if layout.exists() else None,pdf=b.startswith(b'%PDF'),content_encoding=encoding)
(r/'fresh-original-rehash.json').write_text(json.dumps(dict(originals=rows,missing=missing),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(cases=len(cases),full_entries=sum(len(c['credited_works']) for c in cases),originals=len(rows),missing=missing),ensure_ascii=False))
