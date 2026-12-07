"""Finite read-only Chen/Chi research; private captures and original dump XML only."""
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
import zlib
from urllib.parse import urljoin
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
P=web.P
import dblp_dump_persons as D
r=P.SCRATCH/'stage5-pku-chenchi-nextbatch-20261207';r.mkdir(exist_ok=True)
raw=r/'originals';raw.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
 (r/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
sources={}
def load(path):
 sources[str(path)]=sha(path)
 return json.load(gzip.open(path,'rt') if str(path).endswith('.gz') else open(path))
authority=load(P.data('dblp-dump-persons-school.json.gz','pku'))
chi=load(P.SCRATCH/'stage5-pku-20261206/chi-zhouhuang-complete-candidate-dblp-persons.json.gz')
persons={pid:p for pid,p in authority['persons'].items() if any(D.base(n)=='lijun chen' for n in p['names'])}
persons.update({pid:p for pid,p in chi['persons'].items() if any(D.base(n) in ('huisheng chi','hui sheng chi') for n in p['names'])})
nameowners=collections.defaultdict(set)
for pid,p in persons.items():
 for n in p['names']:nameowners[n].add(pid)
sys.argv=['dblp_dump_persons.py']
xml={};works={};new_people={};count=0;start=time.time()
for typ,key,body in D.records():
 count+=1
 names=[D.text(v) for _,v in D.AUTH.findall(body)]
 if typ=='www' and key.startswith('homepages/') and any(D.base(n) in ('lijun chen','huisheng chi','hui sheng chi') for n in names):
  pid='https://dblp.org/pid/'+key.split('/',1)[1]
  h=hashlib.sha256(body.encode()).hexdigest();p=raw/(h+'.xml');p.write_text(body)
  new_people[pid]=dict(key=key,names=names,body_sha256=h,artifact=str(p),urls=[D.text(v) for v in D.URL.findall(body)],affiliations=[D.text(v) for t,v in D.NOTE.findall(body) if t=='affiliation'])
 elif typ not in ('www','data'):
  hits={pid for n in names for pid in nameowners.get(n,())}
  if not hits:continue
  h=hashlib.sha256(body.encode()).hexdigest();p=raw/(h+'.xml');p.write_text(body)
  y=D.YEAR.search(body);t=D.TITLE.search(body)
  works[key]=dict(type=typ,key=key,title=D.text(t.group(1)) if t else '',year=int(y.group(1)) if y else None,authors=[D.text(v) for v in re.findall(r'<author\b[^>]*>(.*?)</author>',body,re.S)],editors=[D.text(v) for v in re.findall(r'<editor\b[^>]*>(.*?)</editor>',body,re.S)],ees=[D.text(v) for v in re.findall(r'<ee\b[^>]*>(.*?)</ee>',body,re.S)],body_sha256=h,artifact=str(p),candidate_pids=sorted(hits))
assert set(persons)==set(new_people),(set(persons)-set(new_people),set(new_people)-set(persons))
for pid,p in persons.items():
 assert set(new_people[pid]['names'])==set(p['names'])
 assert {w['key'] for w in p['pubs']}=={k for k,w in works.items() if pid in w['candidate_pids']},pid
save('complete-candidate-originals.json',dict(code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),source_hashes=sources,dump=str(P.DBLP_DUMP_XML),record_count=count,persons=new_people,works=works,elapsed_seconds=time.time()-start,scope='Complete exact spelled-out retained candidate scopes and original authored record XML. No identity decision.'))
print('DUMP_COMPLETE',len(persons),len(works),round(time.time()-start),flush=True)
# Private database: do not change canonical school captures.
web.db_path=lambda key:r/'captures.sqlite'
c=web.con('pku')
urls=[
 'https://cs.pku.edu.cn/info/1238/2152.htm',
 'https://dse.pku.edu.cn/people/jyxl/e4dceb21dc754338a590508bfa857eb9.htm',
 'https://cs.pku.edu.cn/sse/qtcy1/jxkyry1.htm',
 'https://sai.pku.edu.cn/znxyenglish/info/1362/2634.htm',
 'https://sai.pku.edu.cn/info/1362/2260.htm',
 'https://www.isca-archive.org/iscslp_2000/liu00b_iscslp.pdf',
 'https://aclanthology.org/D09-1135.pdf',
 'https://www.jcomputers.us/index.php?a=show&c=index&catid=143&id=2568&m=content',
]
requests=[]
for url in urls:
 result=web.live(c,url);row=c.execute('select fetched_at,status,sha256,raw_zlib,content_type from live where url=?',(url,)).fetchone()
 e=dict(url=url,result_status=result[0] if result else None)
 if row:
  at,st,h,b,ct=row;body=zlib.decompress(b);assert hashlib.sha256(body).hexdigest()==h
  p=raw/(h+'.raw');p.write_bytes(body);e.update(fetched_at=at,status=st,sha256=h,artifact=str(p),content_type=ct)
  if st==200 and 'jcomputers.us/' in url:
   soup=BeautifulSoup(body,'html.parser');links=[urljoin(url,a['href']) for a in soup.find_all('a',href=True) if '.pdf' in a['href'].lower()];e['actual_pdf_outlinks']=links
   urls.extend(u for u in links if u not in urls)
 requests.append(e);save('primary-capture-receipt.json',dict(requests=requests,private_db=str(r/'captures.sqlite')));print('CAPTURE',url,e.get('status'),e.get('sha256'),flush=True)
