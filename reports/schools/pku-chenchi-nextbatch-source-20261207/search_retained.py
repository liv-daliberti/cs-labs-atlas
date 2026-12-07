"""Finite current-window author/share inventory, read-only and no decisions."""
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
P=web.P
from cs_related_candidates import works,school_test
from pi_hierarchy import NOT_PAPERS
r=P.SCRATCH/'stage5-pku-chenchi-nextbatch-20261207'
sources={}
def load(name,gz=False):
 p=P.data(name,'pku');sources[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
 return json.load(gzip.open(p,'rt') if gz else open(p))
people=load('dblp-dump-persons-school.json.gz',True)['persons'];native=load('pis.json');native=native.get('pis',[]) if isinstance(native,dict) else native
known={p['pi']:p['dblp'] for p in native if p.get('dblp') and not p.get('identityHold') and p['pi'] not in ('陈立军','迟惠生')}
owners=collections.defaultdict(set)
for n,pids in known.items():
 for pid in pids:
  if pid in people:
   for a in people[pid]['names']:owners[a].add(n)
scores={}
for pid,p in people.items():
 if not any(re.sub(r'\s+\d{4}$','',n).lower()=='lijun chen' for n in p['names']):continue
 hit=[]
 for w in p['pubs']:
  if not (2016<=w.get('year',0)<=2026):continue
  peers=sorted({n for a,_ in w['authors'] for n in owners.get(a,())})
  if peers:hit.append(dict(record=w,decided_PI_names=peers))
 scores[pid]=dict(window_records=sum(2016<=w.get('year',0)<=2026 for w in p['pubs']),distinct_shared_records=len(hit),matching_records=hit)
at_school=school_test('pku');matches=[];count=0
def form(n):return re.sub('[^a-z]','',n.lower())
forms={'lijunchen':'陈立军','chenlijun':'陈立军','huishengchi':'迟惠生','chihuisheng':'迟惠生'}
for w in works('pku'):
 count+=1
 if w.get('type') in NOT_PAPERS:continue
 hits=[]
 for a in w.get('authorships') or []:
  author=a.get('author') or {};raw=a.get('raw_author_name') or author.get('display_name') or ''
  if form(raw) not in forms:continue
  hits.append(dict(person_query=forms[form(raw)],raw_author_name=raw,author=author,raw_affiliation_strings=a.get('raw_affiliation_strings'),institutions=a.get('institutions'),school_test=at_school(a)))
 if hits:
  h=hashlib.sha256(json.dumps(w,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
  matches.append(dict(work=w,hits=hits,work_record_sha256=h))
with gzip.open(r/'all-retained-exact-name-oa-work-contexts.json.gz','wt') as f:json.dump(matches,f,ensure_ascii=False)
summary={n:dict(all_matching_works=sum(any(h['person_query']==n for h in e['hits']) for e in matches),school_matching_works=sum(any(h['person_query']==n and h['school_test'] for h in e['hits']) for e in matches),author_ids=sorted({h['author'].get('id') for e in matches for h in e['hits'] if h['person_query']==n and h['author'].get('id')})) for n in forms.values()}
out=dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],source_hashes=sources,sweep_path=str(P.data('openalex-sweep.sqlite','pku')),sweep_records_inspected=count,exact_full_name_forms=forms,OA_summary=summary,baseline_decided_native_PIs=known,coauthor_scores=scores,rule_result='Selected Chen and Chi have zero 2016-2026 records; neither can meet the >=5 school-coauthor rule, irrespective of baseline. Scores do not approve any PID.',scope='Search inventory only. Snapshot and exact-name limits explicit; no absence, namesake or identity decision.')
(r/'retained-search-summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(sweep_records=count,OA=summary,Chen_candidate_shared={k:v['distinct_shared_records'] for k,v in scores.items()}),ensure_ascii=False),flush=True)
