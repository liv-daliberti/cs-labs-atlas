import datetime as dt,hashlib,importlib.util,json,os,sqlite3,subprocess,urllib.parse,zlib
from pathlib import Path
from bs4 import BeautifulSoup
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py');W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
import school_config as S
P=W.P;r=P.SCRATCH/'stage5-ntu-dec4-coauthor25-independent-20261206';(r/'source-bytes').mkdir(exist_ok=True);(r/'source-views').mkdir(exist_ok=True);W.db_path=lambda _:r/'primary-captures.sqlite';c=W.con('ntu');urls=json.loads((r/'contrary-edition-source-urls.json').read_text())
for f in ['school-captures.sqlite','labpage-audit-captures.sqlite']:
 old=P.data(f,'ntu')
 if not old.exists():continue
 with sqlite3.connect(old.resolve().as_uri()+'?mode=ro',uri=True,timeout=0) as a:
  for table in ['blocked','robots']:
   if a.execute("select 1 from sqlite_master where name=?",(table,)).fetchone():
    for row in a.execute('select * from '+table):c.execute('insert or ignore into '+table+' values ('+','.join('?' for _ in row)+')',row)
  if a.execute("select 1 from sqlite_master where name='live'").fetchone():
   for _,url in urls:
    row=a.execute('select * from live where url=?',(url,)).fetchone()
    if row:c.execute('insert or ignore into live values (?,?,?,?,?,?,?)',row)
c.commit();c.close();c=W.con('ntu');receipts=[]
for label,url in urls:
 use=S.host_use('ntu',urllib.parse.urlsplit(url).netloc);row={'label':label,'url':url,'host_policy':use}
 try:
  result=W.live(c,url,same_origin=True) if use=='live' else None;stored=c.execute('select fetched_at,status,sha256,content_type,raw_zlib from live where url=?',(url,)).fetchone()
  if stored:
   at,status,sha,ct,raw=stored;body=zlib.decompress(raw) if raw else b'';assert not body or hashlib.sha256(body).hexdigest()==sha;p=r/'source-bytes'/sha;p.write_bytes(body);view=r/'source-views'/(sha+'.txt')
   if body.startswith(b'%PDF'):subprocess.run(['pdftotext','-layout',str(p),str(view)],check=True,timeout=60)
   else:view.write_text(BeautifulSoup(body,'html.parser').get_text(' ',strip=True) if not ('json' in (ct or '')) else body.decode('utf-8','replace'))
   row.update(fetched_at=at,status=status,sha256=sha,content_type=ct,original=str(p),view=str(view))
  else:row['status']='policy_or_host_blocked'
 except Exception as e:row['error']=repr(e)
 receipts.append(row);(r/'contrary-edition-fetch-receipts.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+'\n');print('FETCH',label,row.get('status'),row.get('error',''),flush=True)
