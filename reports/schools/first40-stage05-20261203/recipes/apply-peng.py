import gzip,hashlib,json,re
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
r=P.SCRATCH/'first40-stage05-20261203/sjtu-close';pid='https://dblp.org/pid/03/5954-43';name='彭 博'
source=next(x for x in json.loads((r/'fetch-receipts.json').read_text()) if x['name']=='peng-owned-bibliography')
raw=Path(source['raw_path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==source['sha256']
text=BeautifulSoup(raw,'html.parser').get_text(' ',strip=True)
assert '彭博 Bo Peng' in ' '.join(text.split()) and 'Dr. Bo Peng is an assitant professor in SJTU' in text
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
path=P.SCRATCH/'first40-stage05-20261203/sjtu/refreshed-dblp-persons-school.json.gz'
d=json.loads(gzip.open(path,'rt').read());person=d['persons'][pid]
assert person['names']==['Bo Peng 0043'] and any('Shanghai Jiao Tong University' in s for s in person['affiliations'])
blocks=re.split(r'\[(?:MSST|USENIX|TACO|TC|JSA|IPDPS)',text)
ev=[]
for pub in person['pubs']:
 if norm(pub['title']) not in norm(text):continue
 hits=[b for b in blocks if norm(pub['title']) in norm(b)]
 assert len(hits)==1 and 'Bo Peng' in hits[0],pub['title']
 competitors=[q for q,v in d['persons'].items() if q!=pid and any(re.fullmatch(r'Bo Peng(?: \d+)?',n) for n in v['names']) and any(p['key']==pub['key'] for p in v['pubs'])]
 assert not competitors,(pub['key'],competitors)
 ev.append(dict(url=source['url'],sha256=source['sha256'],quote=hits[0][:1100],credited_name='Bo Peng',exact_title=pub['title'],dblp_key=pub['key']))
assert len(ev)>=7,len(ev)
proof=dict(pi=name,pid=pid,reviewer='codex-stage5-20261203',reviewed_on='2026-12-04',source=source,bibliography_artifact=dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()),names=person['names'],affiliations=person['affiliations'],evidence=ev,decision='accept_source_stated_full_name_and_seven_owned_citations',orcid_inheritance=False)
(r/'peng-binding-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
p=P.data('identity-bindings-school.json','sjtu',root=Path.cwd(),layout='split');ids=json.loads(p.read_text());o=ids[name];assert not o.get('dblp')
o['dblp']=[pid]
o['why_dblp']='Source-stated full English self-name Bo Peng on his bilingual official SJTU laboratory page; seven distinct exact owned publication titles explicitly credit Bo Peng and select DBLP Bo Peng 0043, whose affiliation names SJTU. No other Bo Peng DBLP person owns any matched key. Primary citations share the named systems coauthors Jianguo Yao, Haibing Guan, Yaozu Dong, Haozhong Zhang, Yu Xu, Ming Yang, Zhengwei Qi and Xin Xu. This uses the explicit Latin identity plus owned citations, rather than the ten-title route for a person without a source-stated Latin name. Identity only; appointment, affiliation and work-type checks still apply.'
o['dblp_identity_review']=dict(route='source_stated_full_name_owned_citations',confidence='high',dblp_pid=pid,source_stated_latin_name='Bo Peng',credited_distinct_titles=len(ev),source_url=source['url'],source_sha256=source['sha256'],evidence=ev,bibliography_artifact=proof['bibliography_artifact'],dblp_affiliation_quote='Shanghai Jiao Tong University, Shanghai, China')
o['reviewer']='codex-stage5-20261203';o['reviewed_on']='2026-12-04';o['dblp_orcid_review']=dict(allowed=[],why='No PI-owned literal ORCID source reviewed; inherit none.',evidence=[])
p.write_text(json.dumps(ids,ensure_ascii=False,indent=1)+'\n')
print('PENG_ACCEPTED',len(ev),pid)
