"""Prepare additive native recoveries; canonical writes require guarded apply."""
import collections,copy,csv,datetime,gzip,hashlib,json
from pathlib import Path
import atlas_paths as P
import overlay_root as O
import lab_paper_copies as C
import schema_check
import census_overrides as CO
B=P.SCRATCH/'sjtu-finish-20261207';NATIVE=B/'overlay-v2';OUT=B/'promotion';OUT.mkdir(exist_ok=True)
REPORT=P.ROOT/'reports/papers/sjtu-finish-20261207';REPORT.mkdir(parents=True,exist_ok=True)
STEMS=['pis','students','lab_papers','student_papers','report','copies']
NAMES=[s+('.jsonl.gz' if s.endswith('papers') else '.json') for s in STEMS]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
 if str(p).endswith('.jsonl.gz'):
  with gzip.open(p,'rt') as h:return [json.loads(s) for s in h if s.strip()]
 return json.loads(Path(p).read_text())
def save(p,v):
 if str(p).endswith('.jsonl.gz'):
  with P.gzip_text(p) as h:
   for row in v:h.write(json.dumps(row,ensure_ascii=False)+'\n')
 else:Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=1)+'\n')
pre=read(B/'canonical-preimages.json')
for name,r in pre.items():assert sha(r['path'])==r['sha256'],('canonical changed',name)
old={n:read(pre[n]['path']) for n in NAMES}
native={n:read(O.out_part(NATIVE,'sjtu','derived',layout='school')/n) for n in NAMES if n!='copies.json'}
oldby={p['pi']:p for p in old['pis.json']};newby={p['pi']:p for p in native['pis.json']}
assert oldby.keys()==newby.keys()
base={p['pi'] for p in read(B/'baseline23.json')}
assert len(base)==23 and base=={p['pi'] for p in old['pis.json'] if not p['counts']['labPapers']}
selected={n for n in base if newby[n]['counts']['labPapers']}
material=read(B/'materialization/applied.json')
expected={r['pi'] for r in material['works']+material['publisher']}
assert len(expected)==17
assert selected==expected,('unexpected native coverage',sorted(expected-selected),sorted(selected-expected))
inputs=read(B/'native-input-receipt-v2.json')
assert not inputs['canonical_writes'] and len(inputs['work_changes'])==23
for name,h in inputs['reviewed_inputs'].items():
 p=P.data(name,'sjtu',root=NATIVE,layout='split');assert sha(p)==h,(name,'frozen input changed')
 p=P.data(name,'sjtu',root=P.ROOT/'worktrees/sjtu-finish-1207',layout='split');assert sha(p)==h,(name,'branch input changed')
source_artifacts={}
def pin(path,digest):
 assert sha(path)==digest,('source changed',path)
 source_artifacts[str(path)]=digest
def pin_sources(value):
 if isinstance(value,dict):
  path=value.get('original_source_file')or value.get('raw_path')
  digest=value.get('sha256')or value.get('source_sha256')
  if path and digest:pin(path,digest)
  for child in value.values():pin_sources(child)
 elif isinstance(value,list):
  for child in value:pin_sources(child)
pin(B/'materialization/applied.json', inputs['materialization_plan_sha256'])
pin(inputs['named_quote_review']['path'],inputs['named_quote_review']['sha256'])
pin(inputs['named_quote_application']['path'],inputs['named_quote_application']['sha256'])
pin(inputs['previous_native_input_receipt']['path'],inputs['previous_native_input_receipt']['sha256'])
pin(B/'sources-b/root-materialization-review.json','a0bdb7e7f7c5b78b9f38b8f77a3d80d5725d6b57a2081400be1145a21b924042')
pin(B/'sources-b/duan-existing-period-review.json','7801055b2c33d59551465c4a7af17cf8f53cf00f6efb64f90bc24bebd5a1085d')
duan_review=read(B/'sources-b/duan-existing-period-review.json')
assert duan_review['decision']=='approve_source_supported_unchanged_existing_interval'
pin(duan_review['source']['path'],duan_review['source']['sha256'])
pin(duan_review['source']['receipt']['path'],duan_review['source']['receipt']['sha256'])
duan_period=duan_review['period_object']
assert hashlib.sha256(json.dumps(duan_period,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()==duan_review['period_object_sha256']
assert duan_period in read(P.data('faculty-periods.json','sjtu',root=NATIVE,layout='split'))
for path,digest in material['source_artifacts'].items():pin(path,digest)
for review in material['review_refs']:
 pin(review['path'],review['sha256']);pin(review['packet'],review['packet_sha256'])
for row in inputs['work_changes']:pin(row['record_file'],row['record_sha256'])
for row in inputs['page_changes']:
 review=row['quote']['independent_source_review'];pin(review['path'],review['sha256'])
added=[r for r in native['lab_papers.jsonl.gz'] if r['pi'] in selected]
assert {r['pi'] for r in added}==selected
assert all(2016<=r['year']<=2026 and r.get('identity') and r.get('appointment') and r.get('authorship') for r in added)
rows=old['lab_papers.jsonl.gz']+added
assert len({(r['pi'],r['oa']) for r in rows})==len(rows)
students=old['students.json'];valid={p:{s['person'] for s in ss} for p,ss in students.items()}
added_links=[r for r in native['student_papers.jsonl.gz'] if r['pi'] in selected and r['student'] in valid.get(r['pi'],set())]
links=old['student_papers.jsonl.gz']+added_links
assert len({(r['pi'],r['student'],r['oa']) for r in links})==len(links)
pc=collections.Counter(r['pi'] for r in rows);lc=collections.Counter(r['pi'] for r in links);pis=[]
reviewed_overrides=CO.section('sjtu',lambda n,school=None:P.data(n,school,root=NATIVE,layout='split'))
listing_additions=[]
for original in old['pis.json']:
 name=original['pi'];pi=copy.deepcopy(newby[name] if name in selected else original)
 if name in selected:
  original_periods={r.get('id'):r for r in original.get('periods',[])}
  approved_periods={r['fact']['id']:r['fact'] for r in material['facts'] if r['kind']=='faculty_period' and r['pi']==name}
  if name=='段苏峰':approved_periods[duan_period['id']]=duan_period
  for period in pi.get('periods',[]):
   pid=period.get('id')
   assert pid in original_periods or pid in approved_periods,(name,'unreviewed new period',pid)
   if pid in original_periods:
    assert period==original_periods[pid],(name,'existing period changed',pid)
   else:
    fact=approved_periods[pid]
    assert period['start']==fact['facultyStart'] and period.get('end')==fact.get('facultyEnd'),(name,'approved period boundary changed')
    assert period.get('asof')==(fact.get('ongoingAsOf') or fact.get('facultyLastConfirmed')),(name,'approved period asof changed')
  for field in ['personIds','departments','piBasis','lab','notOpenAlex','mixedOpenAlex','blockedClusters','notPapers']:
   assert original.get(field)==pi.get(field),(name,field)
  assert all(row in pi['listings'] for row in original['listings']),(name,'original listing lost')
  for listing in pi['listings']:
   if listing in original['listings']:continue
   proofs=reviewed_overrides.get(name,{}).get('year_proofs',[])
   assert any(int(proof.get('calendar_year_supported') or 0)==listing['year'] and all(proof.get(k)==listing.get(k) for k in ['url','sha256','quote']) for proof in proofs),(name,'new listing lacks exact reviewed calendar-year proof')
   listing_additions.append(dict(pi=name,listing=listing))
  pi['names']=list(dict.fromkeys(original['names']+pi['names']))
  for field in ['atlasId','labId','appointments','asStudent']:
   if field in original:pi[field]=original[field]
  pi['counts']=dict(pi['counts'],labPapers=pc[name],students=original['counts']['students'],members=original['counts'].get('members',len(students.get(name,[]))),studentPaperLinks=lc[name])
 pis.append(pi)
report=copy.deepcopy(old['report.json']);counts=report['counts']
counts.update(pis=len(pis),lab_papers=len(rows),student_paper_links=len(links),pis_with_lab_papers=sum(bool(pc[p['pi']]) for p in pis),pis_with_reviewed_identity_hold=sum(bool(p.get('identityHold')) for p in pis),labs_with_student_papers=len({r['pi'] for r in links}),pis_complete_chain=sum(bool(p['counts']['students'] and pc[p['pi']] and lc[p['pi']]) for p in pis))
for prefix,items,field in [('identity:',rows,'identity'),('student_link:',links,'basis')]:
 for k in list(counts):
  if k.startswith(prefix):del counts[k]
 counts.update({prefix+str(k):v for k,v in collections.Counter(r.get(field) for r in items).items()})
report['pisWithoutPapers']=sorted(base-selected);stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();report['builtAt']=stamp
proof=dict(status='prepared_additive_native_recovery',at_utc=stamp,labs_recovered=len(selected),added_paper_links=len(added),added_student_paper_links=len(added_links),before_zero=23,after_zero=len(base-selected),papers_before=len(old['lab_papers.jsonl.gz']),papers_after=len(rows),total_pi_labs=len(pis),native_code_commit=native['report.json']['provenance']['code']['commit'],canonical_preimages=pre,native_source_hashes={n:sha(O.out_part(NATIVE,'sjtu','derived',layout='school')/n) for n in native},native_input_receipt=dict(path=str(B/'native-input-receipt-v2.json'),sha256=sha(B/'native-input-receipt-v2.json')),source_artifacts=source_artifacts,reviewed_listing_additions=listing_additions,original_listing_rows_preserved=True,students_preserved=True,original_paper_rows_preserved=True,original_student_paper_rows_preserved=True,non_target_pi_records_preserved=True,scope='Qualifying native papers for previously empty SJTU labs, using reviewed exact work credits, primary identity and faculty chronology. Existing rows and memberships preserved. No school-wide completeness certification. Legacy diagnostic counters not recounted retain former values.')
save(B/'additive-native-provenance.json',proof)
report['provenance']['inputs'][str(B/'additive-native-provenance.json')]=dict(sha256=sha(B/'additive-native-provenance.json'),bytes=(B/'additive-native-provenance.json').stat().st_size,modified=stamp)
for n,v in [('pis.json',pis),('students.json',students),('lab_papers.jsonl.gz',rows),('student_papers.jsonl.gz',links),('report.json',report)]:save(OUT/n,v)
save(B/'new-paper-links.jsonl.gz',added)
get,put=P.data,P.data_w
P.data=lambda name,school=None,*a,**kw:B/'new-paper-links.jsonl.gz' if name=='lab_papers.jsonl.gz' else B/'absent-ledger.jsonl.gz' if name=='unavailable.jsonl.gz' else get(name,school,*a,**kw)
P.data_w=lambda name,school=None,*a,**kw:B/'new-copies.json' if name=='copies.json' else put(name,school,*a,**kw)
try:C.run('sjtu')
finally:P.data,P.data_w=get,put
new_copies=read(B/'new-copies.json');cp=dict(new_copies['papers']);cp.update(old['copies.json']['papers'])
assert all(cp[k]==v for k,v in old['copies.json']['papers'].items())
assert {r['work'] or r['oa'] for r in added}<=cp.keys()
summary={k:v for k,v in old['copies.json']['summary'].items() if k in ['school','counted_at','ledger_built_at']};cc=collections.Counter()
for r in cp.values():
 status=r['status'];cc['local' if status in C.LOCAL else status]+=1
 if status=='needs_access_review':cc['access_cause:'+str(r.get('access_cause'))]+=1
 if status not in C.LOCAL and r.get('unavailable_reason'):cc['unavailable:'+r['unavailable_reason']]+=1
summary.update(cc,lab_papers=len(cp),local_share=round(cc['local']/max(1,len(cp)),3));save(OUT/'copies.json',dict(summary=summary,papers=cp))
for stem,n in zip(STEMS,NAMES):
 errors=schema_check.validate_file(OUT/n,read(P.CODE/'schemas'/(stem+'.schema.json')));assert not errors,(n,errors[:5])
for pi in pis:
 assert pi['counts']['labPapers']==pc[pi['pi']] and pi['counts']['studentPaperLinks']==lc[pi['pi']]
 if pi['pi']not in selected:assert pi==oldby[pi['pi']]
assert read(OUT/'students.json')==old['students.json']
raw=inputs['canonical_raw_preimage'];assert sha(raw['path'])==raw['sha256'],'raw canonical changed'
rawsource=O.out_part(NATIVE,'sjtu','raw',layout='school')/'pi-works.sqlite'
targets={pre[n]['path']:dict(source=str(OUT/n),preimage_sha256=pre[n]['sha256'],prepared_sha256=sha(OUT/n)) for n in NAMES}
targets[raw['path']]=dict(source=str(rawsource),preimage_sha256=raw['sha256'],prepared_sha256=sha(rawsource))
proof.update(schemas_passed=6,copies_preserved=len(old['copies.json']['papers']),new_copy_records=len(cp)-len(old['copies.json']['papers']))
save(B/'promotion-validation.json',proof);save(REPORT/'promotion-validation.json',proof)
save(B/'prepared-apply.json',dict(targets=targets,source_artifacts=source_artifacts,reviewed_inputs_current={str(P.data(n,'sjtu')):h for n,h in inputs['reviewed_inputs'].items()},native_code_commit=proof['native_code_commit']))
labrows=[dict(school='sjtu',pi=n,before=0,after=pc[n],departments='; '.join(oldby[n]['departments'])) for n in sorted(selected)]
save(REPORT/'final-selection.json',labrows)
for filename,data in [('lab-summary.csv',labrows),('papers-added.csv',[dict(school='sjtu',pi=r['pi'],year=r['year'],title=r['title'],doi=r.get('doi'),oa=r['oa'],identity=r['identity'],appointment_json=json.dumps(r['appointment'],ensure_ascii=False))for r in added])]:
 with (REPORT/filename).open('w',encoding='utf-8-sig',newline='')as h:
  writer=csv.DictWriter(h,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
print(json.dumps({k:proof[k]for k in ['labs_recovered','added_paper_links','added_student_paper_links','before_zero','after_zero','schemas_passed']},indent=2),flush=True)
