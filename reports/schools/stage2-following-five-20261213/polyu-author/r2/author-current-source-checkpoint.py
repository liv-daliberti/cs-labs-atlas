"""School-only author checkpoint from manually assessed exact original sources.
No network, native writes, candidate regeneration, sampling, or global provider bindings.
"""
import copy,gzip,hashlib,json,os,re,sqlite3,urllib.parse,zlib
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P,school_web as W,excluded_audit as E
R=P.SCRATCH/'stage2-following-five-20261213/polyu-author/r2';repo=Path(os.environ['TASK_REPO']);reviewed=repo/'hierarchy/polyu/reviewed';report=repo/'reports/schools/stage2-following-five-20261213/polyu-author/r2';report.mkdir(exist_ok=True,parents=True);baseline=R/'author-input-preimages';baseline.mkdir(exist_ok=True)
read=lambda p:json.loads(Path(p).read_text());put=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2 if Path(p).name in['cs-related-review.json','cs-related-hand.json']else 1)+'\n');enc=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False)
for name in ['cs-related-hand.json','census-additions.json','cs-related-review.json','excluded-unresolved-audit.json']:
 dst=baseline/name
 if not dst.exists():dst.write_bytes((reviewed/name).read_bytes())
candfile=baseline/'cs-related-candidates.json'
if not candfile.exists():candfile.write_bytes(P.data('cs-related-candidates.json','polyu').read_bytes())
# P.data comes from this explicitly private overlay in the runner.
cands=read(candfile);doc=read(baseline/'cs-related-review.json');old_dec=copy.deepcopy(doc['decisions']);adds=read(baseline/'census-additions.json');hand=read(baseline/'cs-related-hand.json');native=read(R.parent/'canonical-before-census-faculty.json')['faculty'];assert len(cands)==len(old_dec)==812 and len(adds)==71 and len(native)==175
prov=json.load(gzip.open(R/'originals/full-provider-originals-v2.json.gz','rt'));counts=read(R/'whole-source-original-bibliography-counts.json');proposals=read(R/'current-profile-identity-proposals.json');db=P.data('school-captures.sqlite','polyu');con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);cache={};rawcache={}
def source(u):
 if u in cache:return cache[u]
 row=con.execute('select raw_zlib,sha256,fetched_at,content_type,status from live where url=?',(u,)).fetchone();assert row and row[4]==200,u
 raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).hexdigest()==row[1];assert not raw.startswith(b'%PDF'),u
 soup=BeautifulSoup(raw,'html.parser');text=W.flat(W.extract.blocks(raw,row[3]or'text/html',u));main=text[text.find('Start main content'):]if'Start main content'in text else text;name=next((h.get_text(' ',strip=True)for h in soup.select('h2,h1')if re.match(r'(?:Ir\s+)?(?:Prof(?:essor)?\.?|Dr\.?)\s+',h.get_text(' ',strip=True))),None)
 if not name:name=next((h.get_text(' ',strip=True)for h in soup.select('h2,h1')if h.get_text(' ',strip=True)not in['Academic Staff','Academic and Teaching Staff','RISA People']),None)
 p=dict(url=u,sha256=row[1],observed=row[2],text=text,main=main,literal_source_name=name,links=[dict(text=a.get_text(' ',strip=True),href=a['href'])for a in soup.select('a[href]')]);cache[u]=p;rawcache[u]=raw;return p
def evidence(s,quote):
 assert quote and quote in s['text'],(s['url'],quote)
 return dict(url=s['url'],sha256=s['sha256'],observed=s['observed'],quote=quote)
def role(s):
 t=s['main'];prefix=t.split(' Location ')[0]
 if len(prefix)>850:prefix=t[:700].rsplit(' ',1)[0]
 assert re.search(r'\bProfessor\b',prefix),s['url']
 return prefix
# Manually assessed ordinary faculty cases. All original source-specific bibliography bridges must still be exact.
ordinary=[
('Bo Wu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-bo-wu/'),
('Harry Qin','SN','https://www.polyu.edu.hk/risa/people/risa-people/prof-harry-qin/'),
('Jing Cai','HTI','https://www.polyu.edu.hk/risa/people/risa-people/prof-jing-cai/'),
('Ming Zhang','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-zhang-ming/'),
('Wei Ma','CEE','https://www.polyu.edu.hk/cee/people/academic-staff/dr-wei-ma/'),
('Wenzhong Shi','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-john-wenzhong-shi/'),
('Wu Chen','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-wu-chen/'),
('Xiaoli Ding','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-xiaoli-ding/'),
('Xiaolin Zhu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-xiaolin-zhu/'),
('Xiaoling Hu','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-xiaoling-hu/'),
('Yang Xu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-yang-xu/'),
('Yong Xia','CEE','https://www.polyu.edu.hk/cee/people/academic-staff/ir-prof-yong-xia/'),
('Yuhong Wang','CEE','https://www.polyu.edu.hk/cee/people/academic-staff/prof-yuhong-wang/'),
('Zhenyu Yin','CEE','https://www.polyu.edu.hk/cee/people/academic-staff/prof-zhen-yu-yin/'),
('Yan Luximon','SD','https://www.polyu.edu.hk/risa/people/risa-people/prof-luximon-yan/'),
('Xintao Liu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-xintao-liu/'),
('Yong-Ping Zheng','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-zheng-yong-ping/'),
('Tiangang Yin','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-tiangang-yin/'),
('James Chung-Wai Cheung','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-james-chung-wai-cheung/'),
('Qihao Weng','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-qihao-weng/'),
('Xiaolong Mi','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-xiaolong-mi/'),
('Guofeng Zhang','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-zhang-guofeng/'),
('Ka Fai Cedric Yiu','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-cedric-yiu-ka-fai/'),
('Wen Chen','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/prof-chen-wen/'),
('Xun Li','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-li-xun/'),
('Zhi Zhou','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-zhou-zhi/'),
('Jianhui Huang','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-james-huang/'),
('Heung Wing Joseph Lee','AMA','https://www.polyu.edu.hk/ama/people/academic-staff/prof-joseph-lee-heung-wing/'),
('Heng Li','CMI','https://www.polyu.edu.hk/cmi/people/academic-staff/prof-heng-li/'),
('Yaping Du','BEEE','https://www.polyu.edu.hk/beee/people/academic-staff/professor-du-yaping/'),
('Jacqueline T.Y. Lo','CEE','https://www.polyu.edu.hk/cee/people/academic-staff/dr-jacqueline-lo/?sc_lang=en'),
('Wen Yi','CMI','https://www.polyu.edu.hk/cmi/people/academic-staff/dr-yi-wen/'),
('Mingli Chen','BEEE','https://www.polyu.edu.hk/beee/people/academic-staff/professor-chen-mingli/'),
('Edward Chung','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/prof-chung-chin-shin-edward/'),
('Francis C. M. Lau','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/prof-lau-cm-francis/'),
('Man Lung Yiu','COMP','https://www.polyu.edu.hk/comp/people/academic-staff/prof-yiu-man-lung-ken/'),
('Yan Wang','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-annie-yan-wang/'),
('Alan Pak Tao Lau','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/prof-lau-pak-tao-alan/'),
('Shujun Wang','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-emma-wang/'),
('Zhizhao Liu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-george-zhizhao-liu/'),
]
# No provider is inferred for these literal source-positive faculty.
source_only=[
('Gloria Hoi Yee Li','HTI','https://www.polyu.edu.hk/risa/people/risa-people/prof-gloria-li/','development and validation of disease prediction models'),
('Sarah Si Chen','LST','https://www.polyu.edu.hk/risa/people/risa-people/prof-sarah-chen/','statistical modeling of speech production'),
('Shaonan Wang','LST','https://www.polyu.edu.hk/risa/people/risa-people/prof-wang-shaonan/','natural language processing models'),
('Randolph Chi Kin Leung','ME','https://www.polyu.edu.hk/risa/people/risa-people/prof-randolph-leung/','computational aeroacoustics'),
('Elmer Dai Fei Ker','BEST','https://www.polyu.edu.hk/best/people/academic-and-teaching-staff/prof-elmer-ker/','computer vision-based cell tracking'),
('Pablo Cruz Gonzalez','RS','https://www.polyu.edu.hk/risa/people/risa-people/prof-pablo-cruz-gonzalez/','brain–computer interface (BCI) systems'),
('Michael Tin Cheung Ying','HTI','https://www.polyu.edu.hk/risa/people/risa-people/prof-ying-tin-cheung-michael/','Artificial intelligence in ultrasound and medical imaging'),
('Tony Chengxiang Zhuge','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/prof-tony-chengxiang-zhuge/','Agent-based Modelling'),
('Wei Liu [EEE]','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/prof-liu-wei/','sensor array signal processing'),
]
# Named research-faculty responsibility was independently read, not inferred from the rank.
research=[
('Yaxi Yan','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/dr-yan-yaxi/','own_group','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/dr-yan-yaxi/','Dr. YAN is looking for PhD students, Research Assistants and Postdoctoral Fellows.'),
('Songbo Wu','LSGS','https://www.polyu.edu.hk/lsgs/people/academic-staff/dr-songbo-wu/','advises_phd','https://songbogithub.github.io/SongboWU/supervision.html','Current students Yi Xu PhD · Co-supervision, 2025 · Ongoing'),
('Mingyuan Jiang','EEE','https://www.polyu.edu.hk/eee/people/academic-staff-and-teaching-staff/dr-jiang-mingyuan/','own_group','https://jiangmy97.github.io/team.html','M.Y. Jiang’s Group Group photo in Sep 2026 (History) PI Dr Mingyuan JIANG Current Members Zixu DONG (PhD Candidate, 2025 - Pre) Zhang ZHANG (PhD Student, 2025 - Pre, Personal Page) Zhouyang ZHANG (MPhil Candidate, 2025 - Pre)'),
]
# Explicit current source identity reuse, each with actual owned-URI/card evidence in the report.
existing={'Man Lung Yiu':('polyu_fac_yiu-man-lung-ken','YIU Man Lung Ken'),'Jianhui Huang':('polyu_fac_james-huang','James Huang')}
cases=[]
for name,unit,u in ordinary:
 s=source(u);rq=role(s);assert not re.search(r'Research Assistant Professor|Emeritus|Honorary|Adjunct|Visiting',rq),rq
 ps=[p for p in proposals if p['name']==name and p['url']==u and p['decision']=='excluded_unresolved'];assert len(ps)==1,(name,u,ps)
 cases.append(dict(name=name,unit=unit,profile=u,rank='ladder',role=evidence(s,rq),provider_proposals=ps,source_only=False))
for name,unit,u,needle in source_only:
 s=source(u);rq=role(s);assert needle.casefold()in s['text'].casefold(),(name,needle)
 start=s['text'].casefold().index(needle.casefold());sq=s['text'][max(0,start-130):min(len(s['text']),start+600)].rsplit(' ',1)[0]
 cases.append(dict(name=name,unit=unit,profile=u,rank='ladder',role=evidence(s,rq),scope=evidence(s,sq),provider_proposals=[],source_only=True))
for name,unit,u,kind,pu,pq in research:
 s=source(u);rq=role(s);assert'Research Assistant Professor'in rq;pi=source(pu);ps=[p for p in proposals if p['name']==name and p['url']==u and p['decision']=='excluded_unresolved'];assert len(ps)==1,(name,ps)
 cases.append(dict(name=name,unit=unit,profile=u,rank='research',role=evidence(s,rq),pi_basis=dict(pi=name,kind=kind,stage2_review=True,unit=unit,role='Research Assistant Professor',appointment_rank='research',**evidence(pi,pq),scope='Current personally owned research/recruitment or named PhD supervision responsibility; no ordinary rank, unobserved student or appointment-span inference.'),provider_proposals=ps,source_only=False))
# Literal manually assessed computing-method passages for the OA and non-ladder cases.
scopes={
'Yan Luximon':('https://www.polyu.edu.hk/risa/people/risa-people/prof-luximon-yan/','3D human modeling'),
'Xintao Liu':(None,'Urban Computing'),
'Yong-Ping Zheng':('https://www.polyu.edu.hk/risa/people/risa-people/ir-prof-yongping-zheng/','ultrasound image and signal processing'),
'Tiangang Yin':(None,'physics-guided AI'),
'James Chung-Wai Cheung':(None,'new computing strategies'),
'Qihao Weng':(None,'geospatial artificial intelligence'),
'Xiaolong Mi':(None,'intelligent computational geodesy'),
'Jianhui Huang':(None,'Statistical estimation and filtering theory'),
'Heung Wing Joseph Lee':(None,'Computational Optimal Controls'),
'Jacqueline T.Y. Lo':(None,'Data-driven Multi-criterion Decision-making'),
'Wen Yi':(None,'optimization'),
'Alan Pak Tao Lau':(None,'signal processing techniques'),
'Shujun Wang':(None,'Medical AI'),
'Zhizhao Liu':(None,'satellite data assimilation into AI and NWP'),
'Yaxi Yan':(None,'compressed sensing and image denoising'),
'Songbo Wu':(None,'Advanced algorithms for InSAR technology'),
'Mingyuan Jiang':('https://jiangmy97.github.io/opening.html','AI in machine design'),
}
for case in cases:
 if case['name']not in scopes:continue
 u,term=scopes[case['name']];ss=source(u or case['profile']);at=ss['text'].casefold().find(term.casefold());assert at>=0,(case['name'],term)
 sq=ss['text'][max(0,at-150):min(len(ss['text']),at+750)].rsplit(' ',1)[0];case['scope']=evidence(ss,sq)

# Build transparent proposals first. --write is explicit and source-specific; native outputs are untouched.
for case in cases:
 s=source(case['profile']);case['literal_source_name']=s['literal_source_name'];case['role']['unit']=case['unit'];case['role']['ladder']=case['rank']=='ladder';case['role']['appointment_rank']=case['rank'];case['role']['hand']=True
 if case['name']in existing:case['collection_person_id'],case['physical_name']=existing[case['name']];case['existing_physical']=True
 else:case['physical_name']=case['name'];case['collection_person_id']='polyu_fac_'+re.sub('[^a-z0-9]+','-',case['name'].casefold()).strip('-');case['existing_physical']=False
 proofs=[]
 for p in case['provider_proposals']:
  sid=p['source_id'];header=prov['original_www_records'].get(sid);orcs=p['shared_exact_ORCID_value'];assert len(orcs)==1 and any(orcs[0]in a['href']for a in s['links']if a['text']=='ORCID ID'),case['name'];pc=dict(route='Exact original provider identifier and named institutional profile own the identical literal ORCID value.',ORCID_value=orcs[0],literal_source_metadata_links=p['literal_own_metadata_links'],source_URL=s['url'],source_SHA256=s['sha256'],source_id=sid,no_global_identifier_adoption=True)
  if header:
   assert hashlib.sha256(header['original_xml'].encode()).hexdigest()==header['sha256'];n=counts[sid]['in_window_original_records'];assert n>=5,(sid,n);pc.update(original_WWW_sha256=header['sha256'],original_WWW_XML=header['original_xml'],computing_rule='Existing >=5 original DBLP records in2016–2026 of this exact identified person; source-owned computing methods additionally retained where stated.',original_in_window_DBLP_records=n,original_record_keys=counts[sid]['in_window_record_keys'])
  else:
   credits=prov['selected_oa_authorships'][sid];observed={(a['original_authorship']['author'].get('orcid')or'').rsplit('/',1)[-1]for a in credits}-{''};assert observed==set(orcs),(sid,observed,orcs);pc.update(original_authorships=len(credits),raw_authorship_ORCID_values=sorted(observed),all_original_authorships_previously_rehashed=True,original_raw_authorship_replay_job='32865011',scope='Original OA author-ID observation is kept source-specific; no global anchor adopted.')
  proofs.append(pc)
 case['exact_selector_proofs']=proofs
 if case['name']=='Man Lung Yiu':
  n=next(n for n in native if n['collection_person_id']==case['collection_person_id']);uris={a['href']for a in source(case['profile'])['links']};assert n['profile_url']in uris
  case['existing_physical_source_bridge']=dict(route='Literal same personally owned URI in the original native object and the independently captured current named faculty profile.',owned_personal_URI=n['profile_url'],existing_native_CID=n['collection_person_id'])
 if case['name']=='Jianhui Huang':
  n=next(n for n in adds if n['collection_person_id']==case['collection_person_id']);oldcards=read(P.SCRATCH/'PolyU-class-author-by-rice-75/own-reparsed-full-role-inventory.json')['observations'];cards=[c for c in oldcards if c['name_as_printed']=='Prof. James Huang'and case['profile']in{urllib.parse.urljoin(c['source_url'],a)for a in c['source_person_links']}and any(e['url']==c['source_url']and e['sha256']==c['sha256']for e in n['sources'])];assert cards
  case['existing_physical_source_bridge']=dict(route='Exact current institutional profile URI literally owned by the original named James Huang admission card; both originals checked. Provider link is the separate explicit owned ORCID.',existing_CID=n['collection_person_id'],card=cards[0])
 if case['name']=='Wen Yi':
  ss=source('https://www.polyu.edu.hk/fce/eBulletin/public/issue144/');term='Dr Wen YI Assistant Professor Dept of Building and Real Estate Intelligent Unmanned Autonomous Systems (IUAS)-based Construction Progress Management';assert term in ss['text'];case['extra_computing_scope_evidence']=evidence(ss,term)

put(R/'verified-current-case-plans.json',dict(school='polyu',author='codex-following5-polyu-author-1213',cases=cases,scope='Manually adjudicated positive source cases; no new negative audit or canonical changes.',scientific_inputs_written='--write'in __import__('sys').argv));put(report/'verified-current-case-plans.json',read(R/'verified-current-case-plans.json'))
print('POLYU_VERIFIED_CURRENT_CASES',len(cases),'exact_provider_rows',sum(len(c['exact_selector_proofs'])for c in cases),'new_physical_cards',sum(not c['existing_physical']for c in cases),'qualified_research',len(research),flush=True)
if '--write'not in __import__('sys').argv:raise SystemExit
# Exact old input preimages remain immutable above; this author checkpoint is not yet a frozen draw.
newpi=[];newcands=[];changes=[]
for case in cases:
 name=case['physical_name'];cid=case['collection_person_id'];f=copy.deepcopy(case['role']);scope=copy.deepcopy(case.get('scope'))or dict(rule='source-verified computing methods / exact original DBLP minimum',case_report='verified-current-case-plans.json',provider_proofs=case['exact_selector_proofs']);scope.update({'corroborating_evidence':case['extra_computing_scope_evidence']}if case.get('extra_computing_scope_evidence')else{});h=dict(name=name,unit=case['unit'],**{k:v for k,v in f.items()if k not in['unit','hand']},reviewed_by='codex-following5-polyu-author-1213',reviewed_on='2026-12-13',scope='Literal role point only. Primary retrieval date is not a faculty appointment interval. Bibliography source association is scoped separately in exact-selector proof.',literal_source_name=case['literal_source_name']);hand.append(h)
 if case.get('pi_basis'):newpi.append(case['pi_basis'])
 if not case['existing_physical']:
  candidate=dict(name=re.sub(r'^(?:(?:Ir\s+)?(?:Prof(?:essor)?\.?|Dr\.?)\s+)+','',case['literal_source_name']or name),aliases=[],source='official_profile_ladder',unit=case['unit'],source_url=f['url'],source_sha256=f['sha256']);candidate['name']=re.split(r'[\u3400-\u9fff]',candidate['name'])[0].strip();assert candidate['name'];sid=E.source_selector(candidate);assert sid not in{E.source_selector(c)for c in cands+newcands};newcands.append(candidate)
  cb=dict(source_record_ids=[sid],stage2_computing_scope=scope,exact_selector_admission_evidence=case['exact_selector_proofs'],global_bibliographic_anchor_adoption=False)
  doc['decisions'].append(dict(name=candidate['name'],aliases=[],source=candidate['source'],source_id=sid,source_record=candidate,decision='accepted',reason='Source-proven faculty computing-method admission; original appointment rank retained. Bibliography identity is separate and no new global provider anchor is adopted.',faculty_evidence=[f],cs_basis=cb,collection_person_id=cid,census_name=name,years_listed=[2026],units_searched=[case['unit']],reviewed_by='codex-following5-polyu-author-1213',reviewed_on='2026-12-13'))
  basis=copy.deepcopy(case.get('pi_basis')or dict(kind='ladder_faculty',**{k:f[k]for k in['url','sha256','quote','observed']},role='Source-verified ordinary professor appointment'));basis['cs_related']=cb
  a=dict(name=name,aliases=[],collection_person_id=cid,dblp=[],orcid=[],openalex=[],profile_url=case['profile'],rank=case['rank'],title_as_listed=f['quote'],departments=[case['unit']],years_listed=[2026],sources=[dict(**{k:f[k]for k in['url','sha256','quote','observed']},kind='unit_listing:'+case['unit'],appointment_rank=case['rank'])],is_pi=True,pi_basis=basis,lab_units=[],added='cs_related_review_20261213',reviewed_by='codex-following5-polyu-author-1213')
  if '[EEE]'in name:a.update(actual_name='LIU Wei',reviewed_profile_name=case['profile'],source_qualified_display_note='Physical EEE faculty identity proved by this exact owned institutional profile; distinguished from established AAE LIU Wei and AMA research-role Liu Wei. Qualification is a display label, not part of the literal name, a new provider ID or a merge.')
  adds.append(a)
 for proof in case['exact_selector_proofs']:
  q=next(q for q in doc['decisions']if q.get('source_id')==proof['source_id']);before=copy.deepcopy(q);q.update(decision='census_alias',census_name=name,collection_person_id=cid,reason='Exact source-owned identifier co-identifies this original provider selector with the separately admitted physical computing faculty card; original role/date qualifiers retained, no global bibliography anchor adopted.',faculty_evidence=[f],years_listed=[2026],cs_basis=dict(**({'dblp':[proof['source_id']],'dblp_window':proof['original_in_window_DBLP_records']}if proof['source_id'].startswith('https://dblp.org/')else{'openalex':[proof['source_id']]}),exact_selector_admission_evidence=proof,stage2_computing_scope=scope),reviewed_by='codex-following5-polyu-author-1213',reviewed_on='2026-12-13');q.pop('excluded',None);q.pop('reason_code',None);q.pop('converted_from',None);changes.append(dict(source_id=proof['source_id'],before=before,after=q))
# Existing addition/native objects and every original selector are conserved, including all canonical anchors.
assert adds[:71]==read(baseline/'census-additions.json');assert all(not a[k]for a in adds[71:]for k in['dblp','orcid','openalex']);assert len({E.source_selector(c)for c in cands+newcands})==len(cands+newcands)
put(reviewed/'cs-related-hand.json',hand);put(reviewed/'census-additions.json',adds);put(reviewed/'cs-related-review.json',doc);put(P.data('cs-related-candidates.json','polyu'),cands+newcands)
oldpi=read(baseline/'pi-basis-evidence.json')if(baseline/'pi-basis-evidence.json').exists()else[];put(reviewed/'pi-basis-evidence.json',oldpi+newpi);put(report/'current-case-source-specific-decision-diff.json',changes);put(report/'current-case-authored-candidates.json',newcands)
print('POLYU_CURRENT_CHECKPOINT_WRITTEN',len(cands+newcands),len(doc['decisions']),len(adds),'residual',sum(q['decision']=='excluded_unresolved'for q in doc['decisions']),flush=True)
