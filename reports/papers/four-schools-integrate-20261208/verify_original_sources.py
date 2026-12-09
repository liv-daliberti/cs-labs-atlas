import collections,gzip,hashlib,json,random,sqlite3,unicodedata,zlib
from pathlib import Path
import atlas_paths as P

def read(p):return json.loads(Path(p).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if c.isalnum())
root=P.SCRATCH/'four-schools-integrate-20261208';out={}
for s,camp in [('upenn','penn-uci-papers-20261208'),('uci','penn-uci-papers-20261208'),('ucla','ucla-technion-papers-20261208'),('technion','ucla-technion-papers-20261208')]:
 base=P.SCRATCH/camp;frame=base/'final-frames'/s
 manifest=read(frame/'MANIFEST.json');errors=[]
 for row in manifest['files']:
  p=Path(row['frozen']);actual=sha(p.read_bytes())
  if actual!=row['sha256']:errors.append(['frame_hash',str(p),actual])
 native={p['pi']:p for p in read(frame/'pis.json')}
 integration=read(base/f'{s}-native-identity-integration.json')['applied']
 applied=read(base/f'{s}-auto-application.json')['applied']
 sample=sorted(random.Random(f'{s}:bibliography:20261208').sample(sorted(integration),min(50,len(integration))))
 wanted={e['url'].rsplit('/',1)[-1]:e for v in integration.values() for e in v['evidence']}
 originals={}
 con=sqlite3.connect('file:'+str(P.data('openalex-sweep.sqlite',s))+'?mode=ro',uri=True)
 for (b,) in con.execute('select body from pages'):
  for w in json.loads(zlib.decompress(b)):
   wid=w['id'].rsplit('/',1)[-1]
   if wid in wanted:originals[wid]=w
 con.close()
 persons=json.load(gzip.open(frame/'dblp-dump-persons-school.json.gz','rt'))['persons']
 papers=collections.defaultdict(list)
 for line in gzip.open(frame/'lab_papers.jsonl.gz','rt'):
  x=json.loads(line);papers[x['pi']].append(x)
 checks={};sheets=[]
 for n,v in integration.items():
  p=native[n];evs=[]
  for e in v['evidence']:
   w=originals.get(e['url'].rsplit('/',1)[-1]);aid=e['author_id']
   if not w:errors.append(['missing_source',n,e]);continue
   if sha(json.dumps(w,sort_keys=True,ensure_ascii=False).encode())!=e['sha256']:errors.append(['work_hash',n,e])
   authors=[a for a in w['authorships'] if a['author']['id']==aid]
   matching=[a for a in authors if e['quote']==f"{a.get('raw_author_name') or ''} | {next((r for r in a.get('raw_affiliation_strings') or [] if r),'')}"]
   if not matching:errors.append(['quote',n,e])
   if aid not in p['reviewedOpenAlex']:errors.append(['native_id',n,aid])
   evs.append({'url':e['url'],'sha256':e['sha256'],'quote':e['quote'],'title':w.get('title'),'date':w.get('publication_date'),'byline':[a.get('raw_author_name') or a['author'].get('display_name') for a in w['authorships']],'institutions':[(a.get('institutions') or []) for a in matching]})
  pd=[persons[pid] for pid in p['dblp'] if pid in persons]
  dois={str(d).lower() for a in pd for pub in a['pubs'] for d in pub.get('dois',[])}
  matched=[w for w in papers[n] if str(w.get('doi') or '').lower() in dois]
  checks[n]={'evidence':evs,'selection_reason':applied[n]['why'],'native_names':p['names'],'dblp':p['dblp'],'dblp_orcids':sorted({o for a in pd for o in a.get('orcid',[])}),'dblp_paper_overlap':len(matched),'native_papers':len(papers[n])}
  if n in sample:
   sheets.append({'pi':n,'reason':applied[n]['why'],'evidence':evs,'native_names':p['names'],'dblp_paper_overlap':len(matched),'dblp_sample':[(w['title'],w.get('doi')) for w in matched[:2]],'departments':p['departments']})
 out[s]={'manifest':str(frame/'MANIFEST.json'),'manifest_sha256':sha((frame/'MANIFEST.json').read_bytes()),'frame_files':len(manifest['files']),'errors':errors,'integrated_identities':len(integration),'checks':checks,'sample_seed':f'{s}:bibliography:20261208','sample':sample,'sample_hash':sha(json.dumps(sample).encode()),'review_sheets':sheets,'paper_count':sum(map(len,papers.values())),'nonempty_labs':len(papers),'labs':len(native)}
 (root/f'{s}-source-inspection.json').write_text(json.dumps(out[s],ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'school':s,'identities':len(integration),'frame_errors':errors,'sample':len(sample),'has_dblp_overlap':sum(v['dblp_paper_overlap']>0 for v in checks.values()),'no_dblp_overlap':[n for n,v in checks.items() if not v['dblp_paper_overlap']]}),flush=True)
(root/'source-inspection-summary.json').write_text(json.dumps({s:{k:v for k,v in x.items() if k not in ['checks','review_sheets']} for s,x in out.items()},indent=2)+'\n')
