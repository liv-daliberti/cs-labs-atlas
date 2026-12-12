"""Independent WashU read-only full conservation and exact new-claim replay."""
from pathlib import Path
import os,runpy,json,gzip,hashlib,collections,importlib.util,subprocess,sqlite3,zlib,datetime,argparse
B=Path(os.environ['CS_ATLAS_SCRATCH'])/'og40-gap-source-20261211/washu'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preparation',type=Path,required=True)
parser.add_argument('--native-job',required=True)
parser.add_argument('--equivalence-proposal',type=Path,required=True)
parser.add_argument('--equivalence-review',type=Path,required=True)
parser.add_argument('--equivalence-review-sha256',required=True)
parser.add_argument('--reviewer',required=True)
parser.add_argument('--candidate-root',type=Path,default=B)
parser.add_argument('--out-root',type=Path)
args=parser.parse_args()
assert args.native_job.isdigit() and os.environ.get('SLURM_JOB_ID')
B=args.candidate_root.resolve()
scratch=Path(os.environ['CS_ATLAS_SCRATCH']).resolve()
assert scratch in B.parents,'Candidate root must remain under project scratch'
review_root=(args.out_root or B/'resume-delivery-20261211').resolve()
assert scratch in review_root.parents,'Review output must remain under project scratch'
CAND=args.preparation.resolve().parent; N=CAND/('native-'+args.native_job)
assert B.resolve() in CAND.parents
OUT=review_root/('inspection-'+os.environ['SLURM_JOB_ID'])
OUT.mkdir(parents=True)
parsed_input_sha256={}
def read(p):
 p=Path(p).resolve();raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
 assert parsed_input_sha256.setdefault(str(p),digest)==digest,'JSON input changed during parsing: '+str(p)
 return json.loads(raw)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
enc=lambda v:json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'))
ref=lambda p:dict(path=str(p),sha256=sha(p))
def lines(p):
 with gzip.open(p,'rt') as f:return [json.loads(x) for x in f if x.strip()]
def save(p,d):
 with p.open('x') as f:f.write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def loadmod(p):
 s=importlib.util.spec_from_file_location('independent_helper_'+sha(p)[:12],p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
s=read(N/'input-seal.json');m=read(N/'native-output-manifest.json');prep=read(CAND/'preparation.json');plan=read(prep['plan']['path'])
assert read(N/'output-receipt.json')['code_commit']==s['code_commit']
account=subprocess.check_output(['sacct','-j',args.native_job,'--format=JobIDRaw,State,ExitCode','-n','-P'],text=True)
assert [args.native_job,'COMPLETED','0:0'] in [x.split('|')[:3] for x in account.splitlines()]
view=Path(s['view']);tools=Path(os.environ['CS_ATLAS_TOOLS'])
os.environ.update(CS_ATLAS_CODE=str(view),CS_ATLAS_WORK=str(view),CS_ATLAS_HIERARCHY=str(view/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(view/'school-data'),CS_ATLAS_CENSUS=str(view/'census'),CS_ATLAS_LISTINGS=str(view/'listings'),CS_ATLAS_PERIODS=str(view/'periods'),CS_ATLAS_CAPTURES=str(view/'captures'),CS_ATLAS_EVIDENCE_DIR=prep['evidence_dir'],CS_ATLAS_SCHOOL_CONFIGS=str(tools.parent/'schools'))
runpy.run_path(str(tools/'school_web.py'),run_name='trusted_school_web_bootstrap')
import atlas_paths as P,school_closeout as C,overlay_root as O,stage_audit as SA,stage_gate as G
from pihier import common,papers,periods,publisher_issue_dates,census,students,identity
helper=Path('/n/fs/resemble/homogenizing-science/scratch/michigan-stage5-close-20261209/job-code-32831443/reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py')
assert sha(helper)=='84d33539d61730fbf8b3f2afff59cfc36c63c029c6ab21fa5be3eca40907da2c'
h=loadmod(helper)
finite=loadmod(Path(__file__).with_name('finite_witness.py'))
proposal,finite_review=finite.load_approval(args.equivalence_proposal,args.equivalence_review,args.equivalence_review_sha256)
assert args.reviewer not in {plan['worker'],proposal['worker']}
controls={}
runtime_paths=subprocess.check_output(['git','-C',os.environ['SNAPSHOT_REPO'],'ls-tree','-r','--name-only',s['code_commit'],'--','tools/pihier','tools'],text=True).splitlines()
runtime_paths=[path for path in runtime_paths if path.endswith('.py')]
for path in runtime_paths:
 rel=path.removeprefix('tools/')
 raw=subprocess.check_output(['git','-C',os.environ['SNAPSHOT_REPO'],'show',s['code_commit']+':tools/'+rel]);assert hashlib.sha256(raw).hexdigest()==sha(tools/rel);controls[rel]=sha(tools/rel)
bindings={p.name:ref(p) for p in [N/'input-seal.json',N/'native-output-manifest.json',N/'output-receipt.json',CAND/'preparation.json',Path(prep['plan']['path']),Path(prep['review']['path'])]}
issues=[]
def check(v,msg):
 if not v:issues.append(msg)
def guards():
 check(not C.changed_inputs(s),'sealed native inputs changed')
 check(not O.verify(view,'washu'),'canonical overlay guard changed')
 for name,entry in m.items():check(sha(entry['path'])==entry['sha256'],'native output changed '+name)
 for path,digest in plan['preimages'].items():check(sha(path)==digest,'canonical SCI preimage changed '+path)
 for p in bindings.values():check(sha(p['path'])==p['sha256'],'binding changed '+p['path'])
 for path,digest in parsed_input_sha256.items():check(sha(path)==digest,'parsed JSON changed '+path)
 for path,digest in ((args.equivalence_proposal,finite.PROPOSAL_SHA),(args.equivalence_review,args.equivalence_review_sha256)):
  check(sha(path)==digest,'finite approval changed '+str(path))
guards()
source_refs=[]
for path,digest in prep['verified_source_files'].items():
 check(sha(path)==digest,'declared original changed '+path);source_refs.append(dict(path=path,sha256=digest))
# Reproduce complete private JSON documents from actual canonical preimages and exact four approved operations.
private_replay=[]
for logical in ('census-additions.json','census-overrides-school.json'):
 canonical=next(Path(p) for p in plan['preimages'] if Path(p).name==logical);d=read(canonical)
 for op in plan['operations']:
  if op['logical']!=logical:continue
  row=next(r for r in d if r['name']==op['person']) if isinstance(d,list) else d[op['person']]
  check(row==op['before'],'operative preimage mismatch '+op['person'])
  if isinstance(d,list):d[d.index(row)]=op['after']
  else:d[op['person']]=op['after']
 check(d==read(P.data(logical,'washu')),'private replay differs '+logical)
 private_replay.append(dict(logical=logical,exact_full_document_equal=d==read(P.data(logical,'washu'))))
old=lines(CAND/'admitted/lab_papers.jsonl.gz');new=lines(P.data('lab_papers.jsonl.gz','washu'));atom=h.atom
def stable_lead(row):
 return enc({k:v for k,v in row.items() if k not in ('appointment','editions')})
def edition_subset(before,after):
 available=list(after)
 for edition in before:
  matches=[x for x in available if all(k in x and x[k]==v for k,v in edition.items())]
  if not matches:return False
  available.remove(matches[0])
 return True
new_buckets=collections.defaultdict(list)
for index,row in enumerate(new):new_buckets[stable_lead(row)].append((index,row))
retained_changes=[];missing_leads=[];missing_editions=[];matched=set()
for row in sorted(old,key=lambda r:-len(r.get('editions') or [])):
 bucket=new_buckets[stable_lead(row)]
 matches=[item for item in bucket if edition_subset(row.get('editions') or [],item[1].get('editions') or [])]
 if not matches:
  missing_leads.append(row)
  if bucket:missing_editions.append(dict(pi=row['pi'],oa=row.get('oa'),editions=row.get('editions')))
  continue
 index,nr=matches[0];bucket.remove((index,nr));matched.add(index)
 fields=[k for k in set(row)|set(nr) if (k in row,row.get(k))!=(k in nr,nr.get(k))]
 if fields:retained_changes.append(dict(claim={k:row.get(k) for k in h.ATOM},fields=fields,before=row,after=nr))
add=[row for index,row in enumerate(new) if index not in matched]
check(not missing_leads,'complete prior lead rows lost or stable fields changed: '+str(len(missing_leads)))
check(not missing_editions,'old full edition objects or multiplicity lost')
student_old=read(CAND/'admitted/students.json');student_new=read(P.data('students.json','washu'))
check(student_old==student_new,'complete student JSON changed')
spold=lines(CAND/'admitted/student_papers.jsonl.gz');spnew=lines(P.data('student_papers.jsonl.gz','washu'))
missing_links=list((collections.Counter(map(enc,spold))-collections.Counter(map(enc,spnew))).elements());check(not missing_links,'complete student paper link lost')
pi_rows=read(P.data('pis.json','washu'));old_pi_rows=read(CAND/'admitted/pis.json')
pis={p['pi']:p for p in pi_rows};op={p['pi']:p for p in old_pi_rows}
check(len(pis)==len(pi_rows) and len(op)==len(old_pi_rows),'duplicate PI keys')
# Only exact already-approved source date-label preservation may alter basis/lab metadata.
source_corrections={}
def date_label_sources(value):
 if isinstance(value,dict):
  if all(value.get(k) for k in ('url','sha256','quote','legacy_claimed_observed')):
   key=tuple(value[k] for k in ('url','sha256','quote'));prior=value['legacy_claimed_observed']
   check(key not in source_corrections or source_corrections[key]==prior,'conflicting finite source label correction')
   source_corrections[key]=prior
  for child in value.values():date_label_sources(child)
 elif isinstance(value,list):
  for child in value:date_label_sources(child)
for operation in plan['operations']:date_label_sources(operation['after'])
def replay_source_labels(value):
 if isinstance(value,dict):
  out={k:replay_source_labels(v) for k,v in value.items()}
  key=tuple(out.get(k) for k in ('url','sha256','quote'))
  if key in source_corrections and 'observed' in out:
   assert out['observed']==source_corrections[key]
   out['legacy_claimed_observed']=out.pop('observed')
  return out
 if isinstance(value,list):return [replay_source_labels(v) for v in value]
 return value
check(set(pis)==set(op),'PI population changed')
pi_changes=[]
for n,p in pis.items():
 fields=[k for k in set(p)|set(op[n]) if p.get(k)!=op[n].get(k)]
 if fields:pi_changes.append(dict(person=n,fields=fields))
 if n not in ('Philip R. O. Payne','Hua Li'):check(not fields,'unrelated PI changed '+n)
 else:
  for field in set(p)|set(op[n]):
   if field in ('listings','periods','counts','funnel'):continue
   check((field in p,p.get(field))==(field in op[n],replay_source_labels(op[n].get(field))),'unapproved PI field changed '+n+' '+field)
# Calendar, explicit gap and qualified current-role invariants.
hua=pis['Hua Li'];payne=pis['Philip R. O. Payne'];window=[]
for n,p in [('Hua Li',hua),('Philip R. O. Payne',payne)]:
 years={x['year'] for x in p['listings']};ps=p.get('periods') or []
 override=read(P.data('census-overrides-school.json','washu')).get(n) or {}
 proven=G.proven_years('washu',n,override)
 if n=='Hua Li':
  expected_listings=set(range(2016,2020))|set(range(2022,2027))
  check(years==expected_listings,'Hua actual ranked listing observation years differ')
  check(proven=={2021},'Hua finite retrospective proof years differ')
  check(years|proven==expected_listings|{2021},'Hua complete finite ranked calendar differs')
  check([(x.get('start'),x.get('end'),x.get('asof')) for x in ps]==[('2016','2019',None),('2021','2026',None)],'Hua bounded fully witnessed runs differ')
  check(2020 not in years,'Hua2020 listing granted');check(not any(periods.contains(x.get('start'),x.get('end'),'2020-06-01',x.get('asof') or periods.TODAY)=='supported' for x in ps),'Hua2020 period granted')
  check(not any(r['pi']==n and r['year']==2020 for r in new),'Hua2020 paper credited')
 else:check(set(range(2016,2025))<=years,'Payne finite positive year missing')
 window.append(dict(person=n,listings=p['listings'],periods=ps,finite_retrospective_proven_years=sorted(proven),complete_rank_calendar=sorted(years|proven),remaining_unproven=override.get('unproven_years')))
# Read-only exact source-original proofs for changed appointment evidence.
declared=collections.defaultdict(set);h.original_paths(plan,declared);h.original_paths(read(plan['source_packet']['path']),declared)
proofs={k:[dict(path=p,sha256=k,kind='declared_original_file') for p in v if Path(p).is_file() and sha(p)==k] for k,v in declared.items()}
ctx=common.Ctx('washu',here=view);census.load(ctx);census.reviewed_inputs(ctx);census.pi_records(ctx);census.index_pis(ctx);students.gather(ctx);identity.anchors(ctx);identity.id_sets(ctx);papers.venue_tables(ctx)
# Preserve every new source version from the sealed sweep and pi-works; evaluate complete witnesses.
edition_tasks=[]
old_parent_buckets=collections.defaultdict(list)
for row in old:old_parent_buckets[stable_lead(row)].append(row)
for row in new:
 prior=old_parent_buckets[stable_lead(row)]
 previous=prior.pop(0).get('editions') or [] if prior else []
 remaining=list(previous)
 for edition in row.get('editions') or []:
  if edition in remaining:remaining.remove(edition);continue
  edition_tasks.append(dict(pi=row['pi'],parent_claim={k:row.get(k) for k in h.ATOM},edition=edition))
wanted={r.get('oa') for r in add}|{task['edition'].get('oa') for task in edition_tasks};originals=collections.defaultdict(list);rawrefs=[]
for logical,table,col in [('openalex-sweep.sqlite','pages','body'),('pi-works.sqlite','works','body')]:
 path=P.data(logical,'washu');con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
 try:
  cols=[r[1] for r in con.execute('pragma table_info('+table+')')]
  if not cols:continue
  for idx,row in enumerate(con.execute('select * from '+table)):
   rr=dict(zip(cols,row));raw=rr[col];body=zlib.decompress(raw) if isinstance(raw,bytes) else raw;d=json.loads(body)
   works=d.get('results',[d]) if isinstance(d,dict) else d
   source=dict(kind='pi_works' if table=='works' else 'sweep',path=str(path.resolve()),record=idx,compressed_sha256=hashlib.sha256(raw if isinstance(raw,bytes) else raw.encode()).hexdigest())
   for w in works:
    if w.get('id') in wanted:originals[w['id']].append((source,w))
   rawrefs.append(source)
 finally:con.close()
edition_schema_path=tools.parent/'schemas/lab_papers.schema.json'
edition_schema=read(edition_schema_path)['properties']['editions']['items']
assert edition_schema['additionalProperties'] is False
serialized_edition_fields=sorted(edition_schema['properties'])
assert serialized_edition_fields==['date','doi','oa','venue','work','year']
serialized_schema_bytes=subprocess.check_output(['git','-C',os.environ['SNAPSHOT_REPO'],'show',s['code_commit']+':schemas/lab_papers.schema.json'])
assert hashlib.sha256(serialized_schema_bytes).hexdigest()==sha(edition_schema_path)
edition_serialization_contract=dict(native_producer_commit=s['code_commit'],schema_sha256=sha(edition_schema_path),
                                   fields=serialized_edition_fields,additionalProperties=False,
                                   papers_sha256=controls['pihier/papers.py'],reviewed_claims_sha256=controls['pihier/reviewed_claims.py'],
                                   proof_policy='The native folded-edition schema does not serialize dated_by. Omission is not a claim that the replayed proof is None; every full proof remains in this certificate. A present value must agree and all serialized fields must satisfy the native schema.')
edition_checks=[]
for task in edition_tasks:
 edition=task['edition'];sources=[]
 serialized_fields_valid=set(edition)<=set(serialized_edition_fields)
 for source,w in originals.get(edition.get('oa'),[]):
  reasons=[]
  if common.ndoi(w.get('doi'))!=common.ndoi(edition.get('doi')):reasons.append('edition DOI differs')
  if ((w.get('primary_location') or {}).get('source') or {}).get('display_name')!=edition.get('venue'):reasons.append('edition source venue differs')
  try:
   date,proof=papers.venue_version_date(w,ctx.dblp_venue[task['pi']],ctx)
   date,proof=publisher_issue_dates.resolve(ctx,task['pi'],w,date,proof)
   year=int(date[:4]) if proof else w.get('publication_year')
   if date!=edition.get('date') or year!=edition.get('year'):reasons.append('edition own-source date/year replay differs')
   if 'dated_by' in edition and edition['dated_by']!=proof:reasons.append('edition explicit dated_by differs')
   if not serialized_fields_valid:reasons.append('edition fields differ from pinned native fold schema')
   replay=dict(date=date,year=year,dated_by=proof)
  except (ValueError,KeyError,TypeError) as error:
   reasons.append('edition date parser failed: '+str(error));replay=None
  sources.append(dict(source=source,original_work_sha256=hashlib.sha256(enc(w).encode()).hexdigest(),
                      raw_work_id=w.get('id'),raw_doi=w.get('doi'),raw_date=w.get('publication_date'),
                      raw_year=w.get('publication_year'),replay=replay,
                      proof_serialization=('explicit_proof_compared' if 'dated_by' in edition else 'proof_not_serialized_by_native_fold_schema'),
                      failures=reasons,exact_fact_supported=not reasons))
 passed=bool(sources) and any(source['exact_fact_supported'] for source in sources)
 edition_checks.append(dict(**task,own_raw_source_records=sources,passed=passed,
                            limits='Exact edition metadata/date replay only; no parent date inheritance or additional appointment assertion.'))
 if not passed:issues.append('new edition fact failed '+task['pi']+' '+str(edition.get('oa')))
checks=[]
for r in add:
 n=r['pi'];au=r.get('authorship') or {}
 def evaluate(w,pos,a):
  scoped=common.school_scope_work(w,'washu');own=papers._authorship_school_via(scoped,scoped['authorships'][pos],ctx.inst,ctx.aff,school='washu')
  date,proof=papers.venue_version_date(w,ctx.dblp_venue[n],ctx);date,proof=publisher_issue_dates.resolve(ctx,n,w,date,proof);year=int(date[:4]) if proof else w.get('publication_year')
  dc=dict(checked=True,claim_date=r.get('date'),dated_by=r.get('dated_by'),replayed_date=date,replayed_dated_by=proof,replayed_year=year,**{'pass':(date,proof,year)==(r.get('date'),r.get('dated_by'),r.get('year'))})
  app=h.appointment(dict(r,date=date,year=year),pis[n],bool(own),proofs,periods,{})
  via=au.get('school_via') or [];mf=[]
  if common.ndoi(w.get('doi'))!=common.ndoi(r.get('doi')):mf.append('DOI differs')
  if w.get('type')!=r.get('type'):mf.append('publication type differs')
  ident=identity.authorship_identity(ctx,n,w,a,ctx.cwork(w) or None)
  if ident!=r.get('identity'):mf.append('stock identity route differs: '+str(ident))
  return dict(school_via=own,date_check=dc,appointment_check=app,school_route_failure='direct affiliation differs' if papers.direct_via(via) and via!=own[:3] else None,metadata_failures=mf)
 result=finite.reconcile(r,originals.get(r.get('oa'),[]),evaluate,h.reconcile_source_witnesses,proposal,finite_review)
 # Identity route may not gain identifiers through this appointment-only repair.
 aid=(au.get('author_id') or '').split('/')[-1];allowed={str(x).split('/')[-1] for x in pis[n].get('reviewedOpenAlex',[])}
 if r.get('identity')=='reviewed_openalex_author_id' and aid not in allowed:result['failures'].append('reviewed OA route is not among unchanged approved identifiers')
 checks.append(dict(claim={k:r.get(k) for k in h.ATOM},identity=r.get('identity'),**result))
 if result['failures']:issues.append('new claim failed '+n+' '+str(r.get('oa'))+': '+repr(result['failures']))
retained_checks=[]
for change in retained_changes:
 if 'appointment' not in change['fields']:continue
 r=change['after'];app=h.appointment(r,pis[r['pi']],bool((r.get('authorship') or {}).get('school_via')),proofs,periods,{})
 retained_checks.append(dict(claim=change['claim'],before=change['before'].get('appointment'),after=r.get('appointment'),replay=app))
 if app['failures']:issues.append('retained appointment failed '+r['pi']+' '+str(r.get('oa'))+': '+repr(app['failures']))
# Released-school auditing is measured explicitly, even though gates skip it.
audits={}
for cls in ('excluded','homes','websites','identity'):
 pop=SA.population('washu',cls);findings,counts=SA.findings('washu',cls);doc=SA.load('washu',cls)
 audits[cls]=dict(population=pop,population_sha256=hashlib.sha256(json.dumps(pop,sort_keys=True).encode()).hexdigest(),population_count=len(pop),findings=findings,counts=counts,existing_document=doc)
# Do not fail source readiness merely because audits need work; no draws occur here.
gates={str(i):G.evaluate('washu',str(i)) for i in range(6)}
check(all(g['gate']=='pass' and g['open']==0 and g.get('waiver') is None and all(g.get(field)==[] for field in ('items','unwaived_items','waived_items')) for g in gates.values()),'strict native gate or finding/waiver contract failed')
guards()
save(OUT/'EDITION-FACTS.json',edition_checks);save(OUT/'NEW-CLAIMS.json',checks);save(OUT/'RETAINED-APPOINTMENTS.json',retained_checks);save(OUT/'RETAINED-CHANGES.json',retained_changes);save(OUT/'AUDIT-READINESS.json',audits)
result=dict(schema_version=1,school='washu',reviewer=args.reviewer,source_author=plan['worker'],scientific_plan=prep['plan'],scientific_review=prep['review'],code_commit=s['code_commit'],inspection_job=os.environ['SLURM_JOB_ID'],inspection_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],native_terminal_accounting=account,bindings=bindings,stock_helper_sha256=controls,reused_reconciliation_helper=ref(helper),checker=ref(Path(__file__)),finite_equivalence_module=ref(Path(__file__).with_name('finite_witness.py')),finite_equivalence_proposal=ref(args.equivalence_proposal),finite_equivalence_review=finite_review,private_replay=private_replay,source_files_rehashed=source_refs,counts=dict(pis=len(pis),old_leads=len(old),new_leads=len(new),new_claims=len(add),new_claims_by_person=dict(collections.Counter(r['pi'] for r in add)),old_full_editions=sum(len(r.get('editions') or []) for r in old),retained_changed=len(retained_changes),retained_appointments=len(retained_checks),student_memberships=sum(map(len,student_old.values())),student_paper_links_before=len(spold),student_paper_links_after=len(spnew)),pi_changes=pi_changes,calendar_checks=window,complete_student_json_unchanged=student_old==student_new,missing_complete_lead_rows=missing_leads,missing_complete_editions=missing_editions,parsed_input_sha256=parsed_input_sha256,missing_complete_student_links=missing_links,edition_serialization_contract=edition_serialization_contract,edition_fact_receipt=ref(OUT/'EDITION-FACTS.json'),new_edition_facts_checked=len(edition_checks),new_claim_receipt=ref(OUT/'NEW-CLAIMS.json'),retained_appointment_receipt=ref(OUT/'RETAINED-APPOINTMENTS.json'),retained_change_receipt=ref(OUT/'RETAINED-CHANGES.json'),audit_readiness=ref(OUT/'AUDIT-READINESS.json'),raw_source_record_receipts=rawrefs,gates=gates,issues=issues,verdict='fail' if issues else 'pass',canonical_promotion_approved=False,stock_audit_drawn=False,limits='Independent conservation and mechanical original source/date/appointment replay; final source/SCI independence rests on the exact WashU source plan and its separately signed independent scientific-operation review. No canonical writes or school acceptance.',completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
save(OUT/'REVIEW.json',result);print(json.dumps(dict(receipt=ref(OUT/'REVIEW.json'),verdict=result['verdict'],counts=result['counts'],issues=issues[:25]),ensure_ascii=False),flush=True)
if issues:raise SystemExit(2)
