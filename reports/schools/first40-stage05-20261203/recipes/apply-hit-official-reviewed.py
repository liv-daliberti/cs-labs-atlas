import collections
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from bs4 import BeautifulSoup
import atlas_paths as P
root=P.SCRATCH/'first40-stage05-20261203';base=root/'automatic-identities/hit-official-primary-proof';proof=json.loads((base/'evidence.json').read_text());review=json.loads((base/'manual-review.json').read_text());p=P.data('identity-bindings-school.json','hit',root=Path.cwd(),layout='split');data=json.loads(p.read_text());by_pi=collections.defaultdict(list);cache={}
for decision in review['rows']:
 if decision['decision']!='accepted':continue
 row=proof['candidates_with_two_primary_matches'][decision['index']];assert (row['pi'],row['author_id'])==(decision['pi'],decision['author_id']);by_pi[row['pi']].append(row)
def source_page(source):
 sha=source['sha256']
 if sha not in cache:
  raw=Path(source['artifact']).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha
  try:html=json.loads(raw)
  except (ValueError,UnicodeDecodeError):html=raw.decode('utf-8','replace')
  assert isinstance(html,str);soup=BeautifulSoup(html,'html.parser')
  for tag in soup(['script','style','nav','footer']):tag.decompose()
  text=soup.get_text(' ',strip=True);chars=[];positions=[]
  for i,ch in enumerate(text):
   for c in unicodedata.normalize('NFKD',ch).lower():
    if re.match(r'[a-z0-9\u4e00-\u9fff]',c):chars.append(c);positions.append(i)
  cache[sha]=(soup,text,''.join(chars),positions)
 return cache[sha]
def literal_quote(source,work):
 soup,text,fold,positions=source_page(source);needle=re.sub(r'[^a-z0-9\u4e00-\u9fff]','',unicodedata.normalize('NFKD',work['title']).lower());i=fold.find(needle)
 if i>=0:return text[positions[i]:positions[i+len(needle)-1]+1],'decoded_original_HTML_text'
 doi=(work.get('doi') or '').lower().replace('https://doi.org/','').replace('http://doi.org/','');assert doi
 j=text.lower().find(doi)
 if j>=0:return text[max(0,j-180):j+len(doi)+30],'decoded_original_HTML_text_with_literal_DOI'
 for a in soup.find_all('a',href=True):
  if doi in a['href'].lower():return a['href'],'decoded_original_HTML_href'
 raise AssertionError(('Original literal title or DOI link not found',source['url'],work['title']))
existing_owners={aid:name for name,row in data.items() for aid in row.get('openalex',[])}
for name,rows in by_pi.items():
 existing=data.setdefault(name,{});selected=sorted({row['author_id'] for row in rows})
 assert not set(selected)&set(existing.get('not_openalex',[]));assert not set(selected)&set(existing.get('mixed_openalex',[]))
 for aid in selected:assert aid not in existing_owners or existing_owners[aid]==name,(name,aid,existing_owners.get(aid))
 evidence=[]
 for row in rows:
  assert len({w['title'].lower() for w in row['matches']})>=2
  for work in row['matches']:
   source=work['source'];quote,representation=literal_quote(source,work)
   evidence.append(dict(url=source['url'],sha256=source['sha256'],artifact=source['artifact'],quote=quote,representation=representation,title=work['title'],doi=work.get('doi'),work_id=work['work_id'],retained_work_sha256=work['work_sha256'],selected_author_id=row['author_id'],own_school_author_name=work['own_school_name'],own_school_affiliation=work['own_affiliation'],kind='owned_official_profile_publication_matches_school_authorship'))
 existing['openalex']=list(dict.fromkeys(existing.get('openalex',[])+selected));existing['openalex_evidence']=existing.get('openalex_evidence',[])+evidence
 existing['why_openalex']='Individually reviewed original own institutional faculty profile, named role/unit/research context, and at least two distinct owned publication titles for each selected cluster. Exact retained school authorships match the source name forms. Alternative clusters with incompatible full names or unproven edition independence remain held; no appointment dates or new paper eligibility are inferred by this identity decision.'
 existing['openalex_identity_review']=dict(by='codex-stage5-20261203',reviewed_on='2026-12-03',route='original_official_profile_owned_publications',selected_author_ids=selected,manual_review_artifact=str(base/'manual-review.json'),minimum_distinct_owned_titles_per_cluster=2)
 existing['reviewer']='codex-stage5-20261203';existing['reviewed_on']='2026-12-03'
# Validate complete ownership before making the single reviewed-file replacement.
owners=collections.defaultdict(list)
for name,row in data.items():
 for aid in row.get('openalex',[]):owners[aid].append(name)
assert all(len(names)==1 for names in owners.values())
p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n');print('HIT_OFFICIAL_PRIMARY_REVIEWED',len(by_pi),'people',sum(len(rows) for rows in by_pi.values()),'clusters',len(review['rows'])-review['accepted'],'held')
