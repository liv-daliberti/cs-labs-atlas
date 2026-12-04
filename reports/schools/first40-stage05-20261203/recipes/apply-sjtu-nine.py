from pathlib import Path
import hashlib,json,re,sqlite3,zlib
from bs4 import BeautifulSoup
import atlas_paths as P
r=P.SCRATCH/'first40-stage05-20261203';proofs=json.loads((r/'independent-audits/sjtu-reviewer/class-rework/accepted-binding-proposals.json').read_text())
source_db=P.SCRATCH/'sjtu-stage9-1124/identity-owner-rule-discovery.sqlite'
con=sqlite3.connect(source_db.resolve().as_uri()+'?mode=ro',uri=True)
persons={pid:json.loads(body) for pid,body in con.execute('select pid,body_json from persons')}
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
base=lambda s:re.sub(r'\s+\d+$','',s).casefold()
changes={}
for v in proofs:
 raw=Path(v['source']['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==v['source']['sha256']
 text=BeautifulSoup(raw,'html.parser').get_text(' ',strip=True);flat=' '.join(text.split())
 row=con.execute('select xml_sha256,xml_zlib from persons where pid=?',(v['pid'],)).fetchone()
 assert row and hashlib.sha256(zlib.decompress(row[1])).hexdigest()==row[0]==v['person_xml_sha256']
 matched=[];seen=set();names={base(s) for s in v['person']['names']}
 for c in v['citations']:
  title=norm(c['title']);assert title not in seen;seen.add(title)
  assert ' '.join(c['source_quote'].split()) in flat,(v['pi'],c['title'])
  assert title in norm(c['source_quote']),(v['pi'],c['title'])
  row=con.execute('select xml_sha256,xml_zlib,pids_json,body_json_zlib from publications where key=?',(c['key'],)).fetchone()
  assert row and hashlib.sha256(zlib.decompress(row[1])).hexdigest()==row[0]==c['xml_sha256']
  pub=json.loads(zlib.decompress(row[3]));owners=json.loads(row[2]);assert v['pid'] in owners and norm(pub['title'])==title
  competitors=[pid for pid,p in persons.items() if pid!=v['pid'] and names&{base(n) for n in p['names']} and pid in owners]
  assert not competitors,(v['pi'],c['key'],competitors)
  matched.append(dict(url=v['source']['url'],sha256=v['source']['sha256'],quote=c['source_quote'],exact_title=c['title'],dblp_key=c['key'],publication_xml_sha256=c['xml_sha256']))
 assert len(matched)>=10,(v['pi'],len(matched))
 if v['pi']=='钱大宏':assert 'Dahong Qian' in text
 assert set(v['all_exact_title_match_pids'])=={v['pid']},v['pi']
 changes[v['pi']]=dict(dblp=[v['pid']],aliases=v.get('aliases') or v['person']['names'],why_dblp='Independent stage-five review disproved the old source-only hold. The original individual official profile credits at least ten distinct long publication titles that all belong to this compatible DBLP person; same-name competitor records share none of those matched keys. Citation blocks were individually read, and original profile/person/publication XML hashes rechecked. For Dahong Qian the profile also states the full Latin self-name. Identity only: faculty dates, own-school authorship, genre and edition checks remain independent.',dblp_identity_review=dict(route=v['route'],confidence='high',dblp_pid=v['pid'],source_url=v['source']['url'],source_sha256=v['source']['sha256'],person_record_xml_sha256=v['person_xml_sha256'],source_dump_doi='10.4230/dblp.xml.2026-09-01',credited_distinct_titles=len(matched),evidence=matched,independent_counterexample_review_by='codex-sjtu-independent-review-1203'),dblp_orcid_review=dict(allowed=[],why='No independently verified PI-owned literal ORCID source; inherit none.',evidence=[]),reviewer='codex-stage5-20261203',reviewed_on='2026-12-04')
p=P.data('identity-bindings-school.json','sjtu',root=Path.cwd(),layout='split');ids=json.loads(p.read_text())
for name in changes:assert name not in ids,name
ids.update(changes);p.write_text(json.dumps(ids,ensure_ascii=False,indent=1)+'\n')
(r/'sjtu-close/nine-repaired-receipt.json').write_text(json.dumps(dict(school='sjtu',bindings={n:dict(pid=v['dblp'][0],titles=v['dblp_identity_review']['credited_distinct_titles']) for n,v in changes.items()},original_xml_db=str(source_db),source_proof_sha256=hashlib.sha256((r/'independent-audits/sjtu-reviewer/class-rework/accepted-binding-proposals.json').read_bytes()).hexdigest(),old_failed_audit_preserved=True,fresh_audit_required=True),ensure_ascii=False,indent=2)+'\n')
print('SJTU_NINE_PRECHECKED_APPLIED',len(changes),sum(v['dblp_identity_review']['credited_distinct_titles'] for v in changes.values()))
