"""Record full-query namesake findings and independently owned work-level restrictions."""
import gzip
import hashlib
import json
import os
from pathlib import Path
from pihier.common import ndoi,norm_title
OUT=Path(os.environ['USC_REPORT'])
def main():
 p=OUT;q=json.loads((p/'query-targets.json').read_text());by={x['pi']:x for x in q};d=json.loads((p/'review-decisions.json').read_text());people=json.load(gzip.open(p/'dblp-persons.json.gz','rt'))['persons'];history=[]
 for line in (p/'history-results.jsonl').read_text().splitlines():
  try:history.append(json.loads(line))
  except json.JSONDecodeError:continue
 proofs=[]
 speech=d['Shrikanth Narayanan'];d['Shri Narayanan'].update(accepted_openalex=speech['accepted_openalex'],scoped_openalex=speech['scoped_openalex'],held_source_clusters=sorted(set(d['Shri Narayanan']['held_source_clusters']+['https://openalex.org/A5084974236'])),status='reviewed_primary_speech_identity_reject_electrochemistry_namesake',why='The primary CS profile explicitly expands Shrikanth (Shri) Narayanan, whose independently corroborated proper speech bibliography is19/3899. A5084974236 contains electrochemistry works by a different USC researcher and has zero proper speech bibliography matches; reject it as a whole identity anchor. Original source labels and wrong-cluster query receipts retained.')
 for n in ['Joon-Ho Choi','Angela Zhou','Neil Siegel','Lan Luo']:
  x=by[n];rows=[]
  for r in history:
   if r['pi']!=n:continue
   for s in r['pages']:
    u=s['url'];wanted=(n=='Joon-Ho Choi'and '/uschbilab'in u)or(n=='Angela Zhou'and 'angelamzhou.github.io'in u)or(n=='Neil Siegel'and '/contributions-to-the-literature/'in u)or(n=='Lan Luo'and 'lan_luo.cv_'in u)
    if wanted and s.get('status')==200 and s.get('sha256')and not any(z['sha256']==s['sha256']for z in rows):rows.append(s)
  assert rows,('Owned source missing',n)
  a=json.load(gzip.open(p/'takeover-author-responses'/(hashlib.sha256(n.encode()).hexdigest()[:20]+'.json.gz'),'rt'));pubs=[pub for pid in x['dblp']for pub in people[pid]['pubs']]+x.get('supplemental_owned_publications',[]);candidates=[dict(title=w['title'],year=w['publication_year'],dois=[ndoi(w['doi'])]if w.get('doi')else[],key='',type='article',authors=[])for w in a['records'].values()]+pubs;owned_titles=set();owned_dois=set();extras=[]
  for s in rows:
   txt=norm_title(s.get('text',''));hits=[v for v in candidates if norm_title(v['title'])in txt and norm_title(v['title'])]
   for v in hits:
    owned_titles.add(norm_title(v['title']));owned_dois.update(ndoi(z)for z in v['dois'])
    if n=='Lan Luo'and v.get('key')and v['year']>=2016:extras.append(v)
   proofs.append(dict(pi=n,url=s['url'],sha256=s['sha256'],exact_owned_titles=sorted({v['title']for v in hits}),source_status='Exact complete title in the independently owned publication/CV text; original bytes retained in history-captures and primary-originals.'))
  if n!='Lan Luo':owned_titles.update(x['owned_titles']);owned_dois.update(x['owned_dois'])
  else:
   d[n]['dblp']=[];d[n]['held_dblp_profiles']=['https://dblp.org/pid/18/5122'];d[n]['accepted_openalex']=sorted(set(d[n]['accepted_openalex']+['https://openalex.org/A5100779200']))
   owned_dois.add('10.1016/j.ijresmar.2022.07.004');owned_titles.add(norm_title('Blockchain technology for creative industries: Current state and research opportunities'));extras={v['key']:v for v in extras};x['supplemental_owned_publications']=list(extras.values())
   proofs.append(dict(pi=n,url=rows[0]['url'],sha256=rows[0]['sha256'],quote='Nikhil Malik, Max Wei, Gil Appel, and Lan Luo (2023), “Blockchain Technology in Creative Industries: Current State and Research Opportunities,” International Journal of Research in Marketing',why='Individually read four-author matching citation; DOI title uses for rather than in and online date2022 rather than issue2023. Same uniquely specified paper; source metadata retained.'))
  d[n]['scoped_openalex']=list(d[n]['accepted_openalex']);d[n]['status']='reviewed_full_query_mixed_cluster_owned_work_only';d[n]['why']='Full-query review found namesake contamination. Every author ID is restricted to exact independently owned publication support. The mixed Lan Luo DBLP18/5122 pool is entirely unbound; only individually title-verified publications may be retained as source records.';x['owned_titles']=sorted(owned_titles);x['owned_dois']=sorted(owned_dois)
 for x in q:
  row=d[x['pi']];x.update(dblp=row['dblp'],reviewedOpenAlex=row['accepted_openalex'],scope_to_owned_bibliography=row['scoped_openalex'],identity_review_status=row['status'])
  if x['pi']=='Shri Narayanan':
   s=by['Shrikanth Narayanan'];x.update(names=list(dict.fromkeys(x['names']+s['names'])),owned_dois=s['owned_dois'],owned_titles=s['owned_titles'])
 (p/'review-decisions.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n');(p/'query-targets.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n');(p/'owned-publication-review.json').write_text(json.dumps(proofs,indent=2,ensure_ascii=False)+'\n');print('Tightened4mixed clusters and rejected electrochemist identity; owned title counts',[(n,len(by[n]['owned_titles']))for n in ['Joon-Ho Choi','Angela Zhou','Neil Siegel','Lan Luo']],flush=True)
if __name__=='__main__':main()
