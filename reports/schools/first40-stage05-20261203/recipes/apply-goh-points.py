import hashlib,json
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
r=P.SCRATCH/'first40-stage05-20261203';proposals=json.loads((r/'independent-audits/nus-reviewer/proposals.json').read_text())
p=P.data('faculty-periods.json','nus',root=Path.cwd(),layout='split');periods=json.loads(p.read_text())
new=[]
for v in proposals['proposals']:
 for e in [v['role_evidence']]+v['school_evidence']:
  raw=Path(e['raw_path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==e['sha256']
  text=' '.join(BeautifulSoup(raw,'html.parser').get_text(' ',strip=True).split());assert ' '.join(e['quote'].split()) in text,(e['url'],e['quote'])
 date=v['date'];id='nus_goh_source_faculty_point_'+date
 assert not any(x.get('id')==id for x in periods)
 evidence=[dict(url=e['url'],sha256=e['sha256'],quote=e['quote'],raw_path=e['raw_path'],kind='dated_authored_event_body_faculty_role' if e is v['role_evidence'] else 'NUS_membership_corroboration_only') for e in [v['role_evidence']]+v['school_evidence']]
 new.append(dict(id=id,personId=None,name=v['name'],school='nus',unitIds=[],facultyStart=date,facultyEnd=None,facultyLastConfirmed=date,ongoingAsOf=date,datePrecision='day',facultyPeriodStatus='point_observation',labStart=None,labEnd=None,labPeriodStatus='unresolved',evidence=evidence,qualification='Dated associate-professor observation from authored event body. NUS membership corroborated by dated school directory and own biography administrative history; administrative service is not a professor interval. Current dynamic contact cards are not backdated. Native continuity requires R-PAP-28 identified own-school papers in every full intervening year and no departure.',addedBy='codex-stage5-20261203',source_review_by=proposals['reviewer']))
periods.extend(new);p.write_text(json.dumps(periods,ensure_ascii=False,indent=1)+'\n');print('GOH_POINTS',len(new))
