from pathlib import Path
import hashlib,json
from bs4 import BeautifulSoup
import atlas_paths as P
r=P.SCRATCH/'first40-stage05-20261203';f=r/'independent-audits/nus-reviewer/poo-rosters/verified-observations.json';review=json.loads(f.read_text());sources=[]
for row in review['observations']:
 raw=Path(row['raw_copy']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
 text=' '.join(BeautifulSoup(raw,'html.parser').get_text(' ',strip=True).split());assert row['quote'] in text
 stamp=row['actual_capture_timestamp'];assert '/web/'+stamp in row['final_url'] and int(stamp[:4])==row['actual_calendar_year']
 sources.append(dict(url=row['final_url'],sha256=row['sha256'],quote=row['quote'],observed=stamp[:4]+'-'+stamp[4:6]+'-'+stamp[6:8],kind='dept_listing:Information Systems and Analytics',rank='Associate Professor',emeritus=False,visiting=False,source_artifact=row['original_artifact'],qualification='Original captured faculty roster proves only its actual calendar year under R-PAP-01. Requested redirect date is not used; no hire date or continuous appointment interval inferred.'))
p=P.data('identity-bindings-school.json','nus',root=Path.cwd(),layout='split');old=p.read_text();ids=json.loads(old);v=ids['Danny Chiang Choon Poo'];assert not v.get('year_proofs');v['year_proofs']=sources
v['faculty_listing_alias_review'].update(reviewed_by='codex-stage5-20261203',reviewed_on='2026-12-04',independent_source_review_by=review['reviewer'],why='Retained original 2016 and 2017 faculty rosters explicitly name Danny POO as Associate Professor at professional account dpoo and office COM2-04-36, matching his full-name NUS profile. The actual redirected capture timestamps control. The same-calendar-year proofs are now wired into the native source list; no dates between observations are filled in.')
p.write_text(json.dumps(ids,ensure_ascii=False,indent=2 if old.startswith('{\n  "') else 1)+'\n');print('POO_ACTUAL_ROSTER_YEARS',[x['observed'] for x in sources])
