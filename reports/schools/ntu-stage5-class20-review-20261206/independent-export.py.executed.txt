from pathlib import Path
import sys,json,re,collections,hashlib,time
sys.argv=['dblp_dump_persons.py']
import atlas_paths as P
import dblp_dump_persons as D
from pi_hierarchy import Name,toks
r=P.SCRATCH/'stage5-ntu-class20-independent-20261206';packet=json.loads((r/'frozen-proposals.json').read_text());targets={x['name']:x for x in packet['cases'] if x['stock'].get('pid')};byfam=collections.defaultdict(list)
for n,c in targets.items():
 N=Name(c['admitted_pi_context']['names'])
 for f,l in N.forms:byfam[l].append((n,N))
bycase=collections.defaultdict(list);persons={};ownermap=collections.defaultdict(set);xml=r/'candidate-xml';xml.mkdir(exist_ok=True);t=time.time()
for typ,key,body in D.records():
 if typ!='www' or not key.startswith('homepages/'):continue
 ns=[D.text(a) for _,a in D.AUTH.findall(body)];hit=set()
 for nm in ns:
  b=re.sub(r'\s+\d{4}$','',nm);ts=toks(b)
  if len(ts)<2:continue
  for fam in {ts[0],ts[-1]}:
   for n,N in byfam.get(fam,()):
    if N.match(b):hit.add(n)
 if not hit:continue
 pid='https://dblp.org/pid/'+key.split('/',1)[1];sha=hashlib.sha256(body.encode()).hexdigest();p=xml/(sha+'.xml');p.write_text(body);aff=[D.text(v) for kind,v in D.NOTE.findall(body) if kind=='affiliation'];urls=[D.text(u) for u in D.URL.findall(body)]
 persons[pid]={'names':ns,'affiliations':aff,'urls':urls,'disambiguation':any(kind=='disambiguation' for kind,_ in D.NOTE.findall(body)),'xml_sha256':sha,'original':str(p),'record_key':key,'window_records':{},'coauthor_records':{}}
 for n in hit:bycase[n].append(pid)
 for nm in ns:ownermap[nm].add(pid)
print('PERSONS',len(persons),'seconds',round(time.time()-t),flush=True)
base=json.loads((r/'independent-distinct-record-guards.json').read_text());colleagues=set(base['colleague_names'])
for typ,key,body in D.records():
 if typ in ('www','data'):continue
 y=D.YEAR.search(body)
 if not y or not 2016<=int(y.group(1))<=2026:continue
 names=[D.text(a) for _,a in D.AUTH.findall(body)];hit={p for a in names for p in ownermap.get(a,())}
 if not hit:continue
 title=D.TITLE.search(body);title=D.text(title.group(1)) if title else ''
 for pid in hit:
  p=persons[pid];p['window_records'][key]={'key':key,'year':int(y.group(1)),'title':title};mates=sorted((set(names)&colleagues)-set(p['names']))
  if mates:p['coauthor_records'][key]={'key':key,'year':int(y.group(1)),'title':title,'colleagues':mates}
for p in persons.values():p['n_window']=len(p['window_records']);p['distinct_school_coauthor_keys']=len(p['coauthor_records'])
out={'dump':str(P.DBLP_DUMP_XML),'dump_release':P.DBLP_DUMP_FILE,'proposal_sha256':hashlib.sha256((r/'frozen-proposals.json').read_bytes()).hexdigest(),'baseline_sha256':base['baseline_sha256'],'baseline_colleague_names':sorted(colleagues),'by_case':dict(bycase),'persons':persons,'elapsed_seconds':round(time.time()-t)}
(r/'original-complete-candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for n,c in targets.items():
 cs=bycase[n];pid=c['stock']['pid'];p=persons[pid];print('CASE',n,'CANDIDATES',len(cs),'EXPECTED',c['stock']['candidates'],'WINDOW',p['n_window'],'KEYS',p['distinct_school_coauthor_keys'],'NONZERO_COMPETITORS',[(x,persons[x]['distinct_school_coauthor_keys']) for x in cs if x!=pid and persons[x]['distinct_school_coauthor_keys']],flush=True)
print('DONE',round(time.time()-t),flush=True)
