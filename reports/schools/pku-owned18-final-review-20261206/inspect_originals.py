"""Fresh source extraction for the actual frozen18 frame; no prior judgments loaded."""
import hashlib
import gzip
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
q=web.P.SCRATCH/'stage5-pku-20261206/final-bounded-owned-audit'
r=web.P.SCRATCH/'stage5-pku-owned18-independent-20261206'
successor='--successor' in sys.argv
if successor:
 q=web.P.SCRATCH/'stage5-pku-20261206/final-bounded-owned-audit-successor'
 r=r/'successor'
r.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'frozen-draw.json':'fa8e0fbf1d840989e7851b3158ffbe27f869dc90d1fd7c52751737e540d5b783','frozen-cases.json':'72b99393b22acb621ba0bb9afcf1cd0ec3b523c437b5a89bb24f0cdbaf838d19','draw-receipt.json':'d0a471bd0c4119a8745da131df3add177dc9d20e11d158f9be245cace51ab802'}
if successor:expected={'frozen-draw.json':'d969185d67642599c23cd0ca82c804e815a73ebe1eafbfe4516468e0bbe5dfd3','frozen-cases.json':'1255f9e4d162788fdd1a4a7b2bd2c98799f6e085c92c374d3e6b63030bbf16bc','draw-receipt.json':'976ee4c34306e569690c68c62d6261a2d744f63610164fa10c2ae0d2169708f2'}
for n,h in expected.items():assert sha(q/n)==h;shutil.copy2(q/n,r/n)
cases=json.loads((r/'frozen-cases.json').read_text());draw=json.loads((r/'frozen-draw.json').read_text());assert len(cases)==18 and {c['person']:c['fingerprint'] for c in cases}==draw['population']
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
 if len(h)==64:locations[h]=str(p)
for p in (r/'source-bytes').glob('*'):locations[p.name]=str(p)
for p in (web.P.SCRATCH/'first40-stage05-20261203/pku-fuqing-source-1207').glob('primary-*'):
 h=p.name.removeprefix('primary-').split('.')[0]
 if len(h)==64:locations[h]=str(p)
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
