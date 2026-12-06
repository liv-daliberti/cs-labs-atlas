import pathlib,sys,json,gzip,hashlib,collections,unicodedata,re,time
sys.argv=['dblp_dump_persons.py'];import atlas_paths as P,dblp_dump_persons as D
from pi_hierarchy import norm_title,not_a_paper
r=P.SCRATCH/'stage5-ntu-dec4-coauthor25-independent-20261206';packet=json.loads((r/'frozen-worker-packet.json').read_text());cases={c['name']:c for c in packet['cases']};excluded_names=set(cases);excluded_pids={pid for c in cases.values() for pid in c['original_binding']['dblp']};source_hashes={}
def load(p,gz=False):
 source_hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();return json.load(gzip.open(p,'rt') if gz else open(p))
A=P.SCRATCH/'papers25-all-20261204';B=P.SCRATCH/'papers25-next-20261204';C=P.SCRATCH/'papers25-third-20261204/ntu';base=load(A/'baseline-pis.json');people=load(P.SCRATCH/'stage5-ntu-20261206/preserved-dblp-persons.json.gz',True)['persons'];known={p['pi']:p['dblp'] for p in base if p['counts']['labPapers'] and not p.get('identityHold') and p.get('dblp')}
for directory,fn in [(A,'selected.json'),(B,'selected.json'),(C,'reviewed-candidates.json')]:
 people.update(load(directory/'selected-dblp-persons.json.gz',True)['persons'])
 for row in load(directory/fn):known[row['pi']]=[row['decision']['pid']]
known={n:[pid for pid in pids if pid not in excluded_pids] for n,pids in known.items() if n not in excluded_names};known={n:pids for n,pids in known.items() if pids};owners=collections.defaultdict(set)
for n,pids in known.items():
 for pid in pids:
  assert pid in people,(n,pid)
  for alias in people[pid]['names']:owners[alias].add(n)
assert not (excluded_names&set(known)) and not (excluded_pids&{pid for pids in known.values() for pid in pids})
def forms(s):
 ts=re.findall('[a-z]+',unicodedata.normalize('NFKD',re.sub(r'\s+\d{4}$','',s)).encode('ascii','ignore').decode().lower());return {''.join(ts),''.join(ts[1:]+ts[:1]),''.join(ts[-1:]+ts[:-1])} if len(ts)>=2 else set()
index=collections.defaultdict(set)
for n,c in cases.items():
 names=set(v for p in c['admitted_pi_contexts'] for v in p['names'])
 for nm in names:
  for f in forms(nm):index[f].add(n)
peopleout={};bycase=collections.defaultdict(set);nameowners=collections.defaultdict(set);xml=r/'candidate-xml';xml.mkdir(exist_ok=True);t0=time.time();scanned=0
for typ,key,body in D.records():
 scanned+=1
 if typ!='www' or not key.startswith('homepages/'):continue
 names=[D.text(a) for _,a in D.AUTH.findall(body)];hits={n for nm in names for f in forms(nm) for n in index.get(f,())}
 if not hits:continue
 pid='https://dblp.org/pid/'+key.split('/',1)[1];h=hashlib.sha256(body.encode()).hexdigest();path=xml/(h+'.xml');path.write_text(body)
 peopleout[pid]={'names':names,'urls':[D.text(u) for u in D.URL.findall(body)],'affiliations':[D.text(v) for k,v in D.NOTE.findall(body) if k=='affiliation'],'disambiguation':any(k=='disambiguation' for k,_ in D.NOTE.findall(body)),'original_xml_sha256':h,'original_xml_path':str(path),'pubs':{},'qualifying_coauthor_keys':{},'distinct_qualifying_titles':{}}
 for n in hits:bycase[n].add(pid)
 for nm in names:nameowners[nm].add(pid)
print('PERSON_PASS',scanned,len(peopleout),round(time.time()-t0),flush=True)
scanned2=0
for typ,key,body in D.records():
 scanned2+=1
 if typ in ('www','data'):continue
 names=[D.text(a) for _,a in D.AUTH.findall(body)];author_names=[D.text(a) for a in re.findall(r'<author\b[^>]*>(.*?)</author>',body,re.S)];author_hits={pid for nm in author_names for pid in nameowners.get(nm,())};hits={pid for nm in names for pid in nameowners.get(nm,())}
 if not hits:continue
 ym=D.YEAR.search(body);year=int(ym.group(1)) if ym else None;tm=D.TITLE.search(body);title=D.text(tm.group(1)) if tm else '';peers=sorted({n for nm in author_names for n in owners.get(nm,())});h=hashlib.sha256(body.encode()).hexdigest();dois=[D.text(e) for e in D.EE.findall(body)] if hasattr(D,'EE') else re.findall(r'<ee[^>]*>(.*?)</ee>',body,re.S);pm=re.search(r'<pages>(.*?)</pages>',body,re.S);row={'key':key,'type':typ,'title':title,'year':year,'authors':author_names,'editors':[D.text(a) for a in re.findall(r'<editor\b[^>]*>(.*?)</editor>',body,re.S)],'ee':dois,'pages':D.text(pm.group(1)) if pm else None,'xml_sha256':h}
 eligible=typ in ('article','inproceedings','incollection') and year is not None and 2016<=year<=2026 and title and not not_a_paper({'title':title,'type':'conference-paper' if typ=='inproceedings' else 'article','byline':names,'venue':''})
 for pid in hits:
  p=peopleout[pid];p['pubs'][key]=row
  if eligible and peers and pid in author_hits:
   p['qualifying_coauthor_keys'][key]={**row,'decided_peer_PIs':peers};nt=norm_title(title);old=p['distinct_qualifying_titles'].get(nt)
   if not old or old['key'].startswith('journals/corr/') and not key.startswith('journals/corr/'):p['distinct_qualifying_titles'][nt]={**row,'decided_peer_PIs':peers}
 for pid in hits:
  if eligible and peers and pid in author_hits:(xml/(h+'.xml')).write_text(body)
for p in peopleout.values():p['pubs']=list(p['pubs'].values());p['distinct_key_count']=len(p['qualifying_coauthor_keys']);p['distinct_title_count']=len(p['distinct_qualifying_titles'])
rows=[]
for n,c in cases.items():
 selected=c['original_binding']['dblp'][0];assert selected in peopleout,(n,selected);candidates=sorted(bycase[n]);comp={pid:{'names':peopleout[pid]['names'],'keys':peopleout[pid]['distinct_key_count'],'titles':peopleout[pid]['distinct_title_count']} for pid in candidates if pid!=selected and peopleout[pid]['distinct_title_count']};print('CASE',n,'candidates',len(candidates),'keys',peopleout[selected]['distinct_key_count'],'titles',peopleout[selected]['distinct_title_count'],'competitors',comp,flush=True);rows.append({'name':n,'selected':selected,'all_compatible_candidates':candidates,'original_claimed_candidates':len(c['original_binding']['dblp_identity_review']['compatible_candidate_scores']),'selected_distinct_keys':peopleout[selected]['distinct_key_count'],'selected_distinct_titles':peopleout[selected]['distinct_title_count'],'nonzero_competitors':comp})
out={'reviewer':'codex-ucsd-review-20261206','dump':str(P.DBLP_DUMP_XML),'release':P.DBLP_DUMP_FILE,'first_pass_records':scanned,'second_pass_records':scanned2,'query_rule':'Complete spelled-out normalized full name; punctuation/case/accents and first/last family rotations plus joined given tokens only. No initials/nickname/prefix candidate expansion. Disambiguation pages retained explicitly, not silently discarded.','baseline_source_hashes':source_hashes,'baseline_PIs':known,'baseline_peer_names':{nm:sorted(ns) for nm,ns in owners.items()},'all25_names_and_selected_PIDs_excluded_from_baseline':True,'cases':rows,'by_case':{n:sorted(v) for n,v in bycase.items()},'persons':peopleout,'elapsed_seconds':round(time.time()-t0)}
with gzip.open(r/'complete-original-candidate-universe.json.gz','wt') as f:json.dump(out,f,ensure_ascii=False)
(r/'independent-guard-summary.json').write_text(json.dumps({k:v for k,v in out.items() if k not in ('persons','baseline_peer_names')},ensure_ascii=False,indent=2)+'\n');print('COMPLETE',len(peopleout),round(time.time()-t0),flush=True)
