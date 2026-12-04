from pathlib import Path
import gzip,hashlib,json,re,sqlite3,zlib
from bs4 import BeautifulSoup
import atlas_paths as P
r=P.SCRATCH/'first40-stage05-20261203';folder=r/'independent-audits/neu-reviewer/remaining';props=json.loads((folder/'positive-identity-proposals.json').read_text());roles=json.loads((folder/'faculty-alias-proposals.json').read_text());gupta=json.loads((folder/'gupta-2019-owned-publication-proposals.json').read_text())
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
def verify(e):
 with sqlite3.connect(Path(e['original_source_db']).resolve().as_uri()+'?mode=ro',uri=True) as c:
  table=e['original_source_table'];assert table in ['live','captures'];cols={v[1] for v in c.execute('pragma table_info('+table+')')};col='raw_zlib' if 'raw_zlib' in cols else 'content'
  row=c.execute('select '+col+',fetched_at from '+table+' where sha256=?',(e['sha256'],)).fetchone();assert row
 raw=bytes(row[0]);raw=raw if hashlib.sha256(raw).hexdigest()==e['sha256'] else zlib.decompress(raw);assert hashlib.sha256(raw).hexdigest()==e['sha256']
 text=' '.join(BeautifulSoup(raw,'html.parser').get_text(' ',strip=True).split());assert ' '.join(e['quote'].split()) in text,(e['url'],e['quote'])
 return row[1]
full=json.loads(gzip.open(r/'northeastern/refreshed-dblp-persons-school.json.gz','rt').read())['persons']
for name,v in props.items():
 pid='https://dblp.org/pid/'+v['pid'];assert pid in full
 for ev in v['evidence']:verify(ev.get('evidence',ev))
 for record in v['matching_dblp_records']:
  assert any(p['key']==record['key'] and norm(p['title'])==norm(record['title']) for p in full[pid]['pubs'])
asof=verify(roles['faculty_period']['evidence'])[:10];assert asof.startswith('2026'),asof
verify(roles['alias']['evidence'])
for w in gupta:
 e=dict(w,original_source_db=str(P.data('school-captures.sqlite','northeastern')),original_source_table='captures');verify(e)
paths={n:P.data(n,'northeastern',root=Path.cwd(),layout='split') for n in ['identity-bindings-school.json','pi-publication-lists.json','faculty-periods.json']};old={n:p.read_text() if p.exists() else '[]' for n,p in paths.items()};data={n:json.loads(s) for n,s in old.items()}
ids=data['identity-bindings-school.json'];pubs=data['pi-publication-lists.json'];periods=data['faculty-periods.json'];assert isinstance(periods,list)
for name,v in props.items():
 assert name not in ids
 evidence=[ev.get('evidence',ev) for ev in v['evidence']]
 ids[name]=dict(dblp=['https://dblp.org/pid/'+v['pid']],why_dblp=v['why'],dblp_identity_review=dict(route='source_stated_name_and_owned_exact_publications',confidence='high',evidence=evidence,matching_dblp_records=v['matching_dblp_records'],source_artifact_sha256_is_processed_bibliography=True),dblp_orcid_review=dict(allowed=[],why='No PI-owned literal ORCID link independently verified in this review; inherit none.',evidence=[]),reviewer='codex-stage5-20261203',reviewed_on='2026-12-04')
ids['Susan Wang']=dict(aliases=[roles['alias']['proposed_alias']],alias_evidence=[roles['alias']['evidence']],why_alias=roles['alias']['why'],reviewer='codex-stage5-20261203',reviewed_on='2026-12-04')
for w in gupta:
 assert not any(norm(x['title'])==norm(w['title']) for x in pubs['Surendra M. Gupta'])
 pubs['Surendra M. Gupta'].append(dict(w,reviewed_by='codex-stage5-20261203',reviewed_on='2026-12-04'))
e=roles['faculty_period']['evidence'];assert not any(v.get('id')=='neu_dima_explicit_professor_history_1203' for v in periods)
periods.append(dict(id='neu_dima_explicit_professor_history_1203',name='Dima Krioukov',personId=None,school='northeastern',unitIds=[],facultyStart='2014',facultyEnd=None,facultyLastConfirmed=asof,ongoingAsOf=asof,datePrecision='year',facultyPeriodStatus='supported_start',role='Associate Professor; Professor since 2024',labStart=None,labEnd=None,labPeriodStatus='unresolved',evidence=[dict(e,kind='explicit_professor_role_chronology',observedAt=asof)],qualification='The own biography explicitly states Northeastern Associate Professor from 2014 and Professor since 2024. Both ranks qualify; one continuous faculty interval retains the source year precision without inventing a promotion month/day.',addedBy='codex-stage5-20261203'))
for n,p in paths.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data[n],ensure_ascii=False,indent=2 if old[n].startswith('{\n  "') else 1)+'\n')
print('NEU_FOLLOWUP',len(props),'DBLP bindings',len(gupta),'2019 Gupta citations','Dima from2014 asof',asof)
