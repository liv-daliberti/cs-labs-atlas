"""Read-only conservation check of the final CMU native outputs against approved preimages."""
import collections,copy,gzip,hashlib,json,sys
from pathlib import Path
from pihier import students as S,links as L
B=Path('/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220');D=Path('/n/fs/resemble/homogenizing-science/worktrees/cmu-stage06-1220/reports/schools/cmu-stage06-20261220')
def load(p):return json.loads(Path(p).read_text())
def fh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def rows(p):
 with gzip.open(p,'rt') as f:return [json.loads(line) for line in f]
def keyed(x):return {(pi,z['person']):z for pi,ms in x.items() for z in ms}
def differences(a,b):return [k for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
state=load(B/'final-native-run2/state.json');inputs=load(B/'final-native-run2/inputs.json');manifest=load(B/'native-build1-before-final2/manifest.json');v=load(B/'degree-episode-replay.combined.v6.json');p=load(B/'proposed-degree-episode-repairs.combined.v6.json')
assert state.get('ready_for_reviews') or ('--completed-build-only' in sys.argv and 'build' in state.get('phases',[])), 'Final native build not complete; do not judge partial output'
for product in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json']:
 artifact=state['artifacts'][product]
 assert fh(artifact['path'])==artifact['sha256'], 'Completed build product changed: '+product
issues=[]
def check(value,why,details=None):
 if not value:issues.append(dict(issue=why,details=details))
for name,receipt in manifest.items():check(fh(B/'native-build1-before-final2'/name)==receipt['sha256'],'Native1 backup changed',name)
before=keyed(load(B/'native-build1-before-final2/students.json'));after=keyed(load(manifest['students.json']['source']));checks={(z['pi'],z['person']):z for z in v['correction_checks']};target=set(checks);drops={k for k,z in checks.items() if z['action']=='drop'};retained=target-drops
expected={(k):z['after'] for k,z in checks.items() if z['action']!='drop'}
weak_keys={(z['pi'],z['person']) for z in v['derived_programme_annotations']};programme8={k for k in weak_keys if checks[k]['after_student_eligible']}
check(len(before)==5194 and len(target)==2901 and len(drops)==14,'Approved population counts')
missing=(set(before)-set(after))-drops;extra=set(after)-set(before);unrelated=[dict(pi=k[0],person=k[1],before_sha256=digest(before[k]),after_sha256=digest(after[k])) for k in (set(before)-target)&set(after) if before[k]!=after[k]]
check(not extra,'Unapproved new native pair',[list(k) for k in sorted(extra)])
check(not unrelated,'Unapproved non-target native changes',unrelated)
check(not (drops&set(after)),'Explicit approved drop survives',[list(k) for k in drops&set(after)])
check(missing<=programme8,'Unexpected native cleanup removals',[list(k) for k in sorted(missing-programme8)])
postimage_errors=[dict(pi=k[0],person=k[1],name=after[k]['name'],different_fields=differences(expected[k],after[k]),expected_sha256=digest(expected[k]),actual_sha256=digest(after[k])) for k in retained&set(after) if expected[k]!=after[k]]
check(not postimage_errors,'Target differs from approved real gather postimage',postimage_errors)
finalsp=rows(manifest['student_papers.jsonl.gz']['source']);spcount=collections.Counter((z['pi'],z['student']) for z in finalsp)
report=load(manifest['report.json']['source']);weakdrops={(z['pi'],z['student']):z for z in report.get('droppedProgramOrReaderOnly',[])}
programme_outcomes=[]
for k in sorted(programme8):
 outcome=dict(pi=k[0],person=k[1],name=checks[k]['after']['name'],retained=k in after,student_paper_links=spcount[k],weak_drop=weakdrops.get(k))
 if k in missing:
  check(k in weakdrops and spcount[k]==0,'Missing affirmative programme pair lacks actual weak-drop/no-SP proof',outcome)
  if k in weakdrops:check('program_adviser' in weakdrops[k]['why'],'Affirmative programme cleanup wrong reason',outcome)
 elif k in after:check(spcount[k]>0,'Retained affirmative programme pair lacks required coauthor link',outcome)
 programme_outcomes.append(outcome)
contexts={k for k,z in expected.items() if z['relations'] and all(S.unverified_legacy_context(rel) for rel in z['relations'])};context_errors=[]
for k in contexts:
 if k not in after or after[k]!=expected[k] or spcount[k] or L.student_role_ok(after[k]) or L.student_link_role_eligible(after[k]) or L.student_relation_years(after[k]):context_errors.append(list(k))
check(len(contexts)==537 and not context_errors,'Unverified context lost/changed/linked/eligible',context_errors)
raw391={(z['pi'],z['person']) for z in v['preexisting_gather_only_pairs']};check(not (raw391&set(after)),'Preexisting raw-only weak candidate introduced',[list(k) for k in sorted(raw391&set(after))])
pi_before={z['pi']:z for z in load(B/'native-build1-before-final2/pis.json')};pi_after={z['pi']:z for z in load(manifest['pis.json']['source'])};check(set(pi_before)==set(pi_after) and len(pi_after)==470,'PI inventory changed')
pi_core_errors=[];pi_other_deltas=[];g5=load(D/'proposed-two-identity-repairs.v1.json');g5_by_pi={z['pi']:z for z in g5['cases']}
core_fields=['pi','personIds','names','rank','title','departments','periods','mergedCensusRows']
for pi in sorted(set(pi_before)&set(pi_after)):
 a,b=pi_before[pi],pi_after[pi]
 core=[name for name in core_fields if a.get(name)!=b.get(name)]
 if core:pi_core_errors.append(dict(pi=pi,fields=core))
 delta=differences(a,b);other=[z for z in delta if z not in ['counts','funnel','oaAuthorIds']]
 if other:pi_other_deltas.append(dict(pi=pi,fields=other,before_hash=digest({k:a.get(k) for k in other}),after_hash=digest({k:b.get(k) for k in other})))
 for field in ['reviewedOpenAlex','openalexIds']:
  if a.get(field)!=b.get(field):
   check(pi in g5_by_pi,'Unapproved PI author identity change',dict(pi=pi,field=field))
   if pi in g5_by_pi:
    approved_ids=g5_by_pi[pi]['after_binding']['openalex']
    if field=='openalexIds':approved_ids=sorted(v.rstrip('/').split('/')[-1] for v in approved_ids)
    check(b.get(field)==approved_ids,'Exact work-scoped PI author ID mismatch',dict(pi=pi,field=field))
check(not pi_core_errors,'PI identities/ranks/periods changed',pi_core_errors)
# Do not silently bless other non-derived PI changes: record them for independent inspection.
non_g5_other=[z for z in pi_other_deltas if z['pi'] not in g5_by_pi]
check(not non_g5_other,'Other non-derived PI fields changed',non_g5_other)
oldpaper=rows(B/'native-build1-before-final2/lab_papers.jsonl.gz');newpaper=rows(manifest['lab_papers.jsonl.gz']['source'])
def paperkey(z):return z['pi'],z['work'],z.get('oa')
oldpaper_map={paperkey(z):z for z in oldpaper};newpaper_map={paperkey(z):z for z in newpaper};check(len(oldpaper_map)==len(oldpaper) and len(newpaper_map)==len(newpaper),'Duplicate lab paper keys')
g5_scope={(z['pi'],oa) for z in g5['cases'] for scopes in z['after_binding']['openalex_work_scope'].values() for oa in scopes}
addedpapers=set(newpaper_map)-set(oldpaper_map);removedpapers=set(oldpaper_map)-set(newpaper_map);changedpapers=[dict(pi=k[0],work=k[1],oa=k[2],fields=differences(oldpaper_map[k],newpaper_map[k])) for k in set(oldpaper_map)&set(newpaper_map) if oldpaper_map[k]!=newpaper_map[k]]
check(all((k[0],k[2]) in g5_scope for k in addedpapers),'New lab paper outside exact6G5 work scopes',[list(k) for k in sorted(addedpapers,key=repr) if (k[0],k[2]) not in g5_scope])
check(not removedpapers,'Existing lab paper removed',[list(k) for k in sorted(removedpapers,key=repr)])
check(not changedpapers,'Existing lab paper changed',changedpapers)
check(fh(manifest['home-departments-school.json']['source'])==manifest['home-departments-school.json']['sha256'],'Approved487 home artifact changed')
result=dict(school='cmu',reviewer='codex-cmu-homes-review-20261220',producer_commit=inputs['code_commit'],job=state.get('job'),run_status=state['status'],producer_certified=state.get('ready_for_reviews',False),completed_build_artifact_bindings={k:state['artifacts'][k] for k in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json']},proposal_sha256=fh(B/'proposed-degree-episode-repairs.combined.v6.json'),preview_sha256=fh(B/'degree-episode-replay.combined.v6.json'),baseline_members=len(before),actual_members=len(after),baseline_pis=len(pi_before),actual_pis=len(pi_after),targeted_cases=len(target),explicit_drops=len(drops),actual_policy_cleanup_removals=[list(k) for k in sorted(missing)],unchanged_non_targets=len(set(before)-target)-len(unrelated),targeted_postimage_errors=postimage_errors,unrelated_changes=unrelated,new_members=[list(k) for k in sorted(extra)],programme_adviser_outcomes=programme_outcomes,nonaffirmative_context_records=len(contexts),nonaffirmative_context_errors=context_errors,preexisting_raw_weak_candidates=len(raw391),raw_weak_candidates_introduced=len(raw391&set(after)),pi_core_errors=pi_core_errors,pi_other_deltas=pi_other_deltas,old_lab_papers=len(oldpaper),new_lab_papers=len(newpaper),added_lab_papers=[list(k) for k in sorted(addedpapers,key=repr)],removed_lab_papers=[list(k) for k in sorted(removedpapers,key=repr)],changed_lab_papers=changedpapers,home_output_unchanged=fh(manifest['home-departments-school.json']['source'])==manifest['home-departments-school.json']['sha256'],issues=issues,accepted=not issues,scientific_native_or_store_writes=False,qualification='Actual native conservation only; final source precision/recall audits, canonical gates and integration are separate requirements.')
Path('/tmp/cmu-native2-independent-diagnosis.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['programme_adviser_outcomes','issues','targeted_postimage_errors','pi_other_deltas','changed_lab_papers']},ensure_ascii=False));print('ISSUES',json.dumps(issues,ensure_ascii=False)[:14000])
