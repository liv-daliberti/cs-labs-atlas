"""Print original identity-review evidence without accepting candidate identities."""
import collections,gzip,json,re,sys
from pathlib import Path
from cs_related_candidates import school_test
from oa_identity_candidates import name_match
from pihier.common import ndoi
OUT=Path(__file__).resolve().parent
props=json.loads((OUT/'identity-proposals.json').read_text())
wanted={a for v in props['auto'].values() for a in v['openalex']}|{(r.get('author_id') or r['id']) for v in props['ambiguous'].values() for r in v}
aidrows=collections.defaultdict(list);at=school_test('stonybrook')
for w in map(json.loads,gzip.open(OUT/'openalex-source-works.jsonl.gz','rt')):
 for a in w.get('authorships',[]):
  if (a.get('author') or {}).get('id') in wanted and at(a):aidrows[a['author']['id']].append((w,a))
people=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons'];dd={pid:{ndoi(d) for pub in p['pubs'] for d in pub.get('dois',[])} for pid,p in people.items()}
mode=sys.argv[1];start=int(sys.argv[2]);end=int(sys.argv[3]);names=list(props[mode])
for i,n in enumerate(names[start:end],start):
 ids=props[mode][n]['openalex'] if mode=='auto' else [(r.get('author_id') or r['id']) for r in props[mode][n]]
 for aid in ids:
  rows=aidrows[aid];dois={ndoi(w.get('doi')) for w,a in rows if w.get('doi')};matches=[]
  for pid,p in people.items():
   if not p.get('disambiguation') and any(name_match(n,re.sub(r'\s+\d{4}$','',m),strict=True) for m in p['names']):
    hit=dois&dd[pid]
    if hit:matches.append((pid.rsplit('/pid/',1)[-1],len(hit),p.get('orcid',[])))
  sample=sorted(rows,key=lambda x:str(x[0].get('publication_date') or ''));ix=sorted(set([0,len(sample)//2,len(sample)-1])) if sample else []
  print(i,n,aid.rsplit('/',1)[-1],len(rows),list(dict.fromkeys(a.get('raw_author_name') for w,a in rows))[:3],sorted({a['author']['orcid'] for w,a in rows if a['author'].get('orcid')}),'DP',matches,'titles',[sample[j][0].get('title','')[:100] for j in ix])
