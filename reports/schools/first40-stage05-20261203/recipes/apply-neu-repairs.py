from pathlib import Path
import hashlib,json,sqlite3,zlib,shutil
from bs4 import BeautifulSoup
import atlas_paths as P
import stage_audit as S
root=Path.cwd();r=P.SCRATCH/'first40-stage05-20261203/independent-audits';folder=r/'neu-reviewer'
old_data=P.data
S.json_path=lambda key,cls:old_data(f'audit-{cls}.json',key,root=root,layout='split')
S.record('northeastern','identity','codex-neu-identity-review-20261203',json.loads((folder/'verdicts.json').read_text()))
shutil.copy2(S.json_path('northeastern','identity'),r/'northeastern-failed-before-repair.json')
proposals=json.loads((folder/'repair-proposals.json').read_text());receipts=json.loads((folder/'hold-source-receipts.json').read_text())
for name,works in proposals.items():
 e=receipts[name]
 with sqlite3.connect(Path(e['db']).resolve().as_uri()+'?mode=ro',uri=True) as c:
  cols={v[1] for v in c.execute('pragma table_info(captures)')};compressed='raw_zlib' in cols
  col='raw_zlib' if compressed else 'content'
  row=c.execute('select '+col+' from captures where sha256=?',(e['sha256'],)).fetchone()
 assert row and row[0]
 raw=bytes(row[0])
 if hashlib.sha256(raw).hexdigest()!=e['sha256']:raw=zlib.decompress(raw)
 assert hashlib.sha256(raw).hexdigest()==e['sha256']
 text=' '.join(BeautifulSoup(raw,'html.parser').get_text(' ',strip=True).split())
 for w in works:
  assert ' '.join(w['quote'].split()) in text,(name,w['title'])
  assert ' '.join(w['title'].split()).casefold() in ' '.join(w['quote'].split()).casefold()
ids_path=old_data('identity-bindings-school.json','northeastern',root=root,layout='split');ids=json.loads(ids_path.read_text())
pubs_path=old_data('pi-publication-lists.json','northeastern',root=root,layout='split');pubs=json.loads(pubs_path.read_text())
for name,works in proposals.items():
 assert name not in ids and name not in pubs
 evidence=[{k:w[k] for k in ['url','sha256','quote']} for w in works]
 ids[name]=dict(source_owned_publication_review=dict(decision='owned_per_work_only',reviewed_by='codex-stage5-20261203',reviewed_on='2026-12-04',why='Independent source audit disproved the previous source-only identity hold: this individual official faculty page explicitly lists the credited publications. Identity remains limited to individually sourced works; no global provider identifier assigned.',evidence=evidence),reviewer='codex-stage5-20261203',reviewed_on='2026-12-04')
 pubs[name]=[{**w,'reviewed_by':'codex-stage5-20261203','reviewed_on':'2026-12-04','proposal_reviewer':w['reviewer']} for w in works]
ids_path.write_text(json.dumps(ids,ensure_ascii=False,indent=2)+'\n');pubs_path.write_text(json.dumps(pubs,ensure_ascii=False,indent=1)+'\n')
def data(name,school=None,**kw):
 if school=='northeastern' and name in ['identity-bindings-school.json','pi-publication-lists.json'] and 'root' not in kw:return old_data(name,school,root=root,layout='split')
 return old_data(name,school,**kw)
P.data=data
d=S.draw('northeastern','identity','codex-stage5-20261203',n=50,redraw=True)
(r/'northeastern-repaired-review.md').write_text(S.review_page('northeastern','identity'))
(r/'northeastern-repaired-facts.json').write_text(json.dumps({k:dict(fingerprint=v[0],facts=v[1]) for k,v in S.population('northeastern','identity').items()},ensure_ascii=False,indent=2)+'\n')
print('NEU_REPAIRED_NEW_DRAW',len(d['population']),len(d['sample']),d['sample_hash'])
