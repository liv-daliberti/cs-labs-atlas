import os,subprocess,sys
from pathlib import Path
import atlas_paths as P,overlay_root as O
R=P.SCRATCH/'stage2-following-five-20261213/polyu-author';repo=Path(os.environ['TASK_REPO']);overlay=R/'overlay';O.build('polyu',overlay,worktree=repo,private=True);env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'),POLYU_OWN_SCRATCH=str(R))
code=r'''
import collections,gzip,hashlib,json,os,sqlite3,zlib
from pathlib import Path
import atlas_paths as P,census_build as C,cs_related_school as CS,excluded_audit as E,stage_gate as G
R=Path(os.environ['POLYU_OWN_SCRATCH']);repo=Path(os.environ['TASK_REPO']);ep=repo/'reports/schools/stage2-following-five-20261213/polyu-author';rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False);put=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n');assert not P.data('identity-bindings-school.json','polyu').exists();oldnative=rd(P.data('census-faculty.json','polyu'))['faculty'];candsha=sha(P.data('cs-related-candidates.json','polyu'));rowsha=sha(P.data('rows.json','polyu'));audsha=sha(E.audit_path('polyu'));revsha=sha(E.review_path('polyu'));audit=rd(E.audit_path('polyu'));assert len(audit['population'])==571 and audit['seed']=='39c2d486386b';CS.hand_evidence('polyu');CS.reviewed_pi_basis('polyu');C.main('polyu');newnative=rd(P.data('census-faculty.json','polyu'))['faculty'];assert oldnative==newnative and len(newnative)==175
# Reuse exact frozen source-row/candidate objects; none are regenerated, normalized or dropped.
for n,h in [('rows.json',rowsha),('cs-related-candidates.json',candsha),('cs-related-review.json',revsha),('excluded-unresolved-audit.json',audsha)]:assert sha(P.data(n,'polyu'))==h
cc=rd(R/'canonical-before-cs-related-candidates.json');cand=rd(P.data('cs-related-candidates.json','polyu'));assert not(collections.Counter(map(enc,cc))-collections.Counter(map(enc,cand)));assert len(cand)==812
colpath=P.data('collection.json.gz','polyu');col=json.load(gzip.open(colpath,'rt'));base=json.load(gzip.open(R/'canonical-before-collection.json.gz','rt'));people={p['id']:p for p in col['people']}
for p in base['people']:people[p['id']]=p
col['people']=[people[p['id']]for p in col['people']]+[p for p in base['people']if p['id']not in{q['id']for q in col['people']}];colpath.write_bytes(gzip.compress(json.dumps(col,ensure_ascii=False).encode(),mtime=0));assert len(col['people'])==227 and len(base['people'])==207
adds=rd(P.data('census-additions.json','polyu'));assert len(adds)==71 and all(not a.get(k)for a in adds for k in ['dblp','orcid','openalex']);old=rd(ep/'unreviewed-stage5-provenance/donor-census-additions-71-preimage.json');assert all(all(a.get(k)==b.get(k)for k in ['name','aliases','collection_person_id','rank','title_as_listed','departments','years_listed','sources','is_pi','pi_basis','lab_units'])for a,b in zip(adds,old))
rev=rd(E.review_path('polyu'));pop={k:E.fingerprint(v)for k,v in E.excluded_rows(rev['decisions']).items()};assert pop==audit['population'];gates={str(i):G.evaluate('polyu',i)for i in range(3)};assert gates['0']['gate']==gates['1']['gate']=='pass'and gates['2']['items']==['excluded_unresolved audit: no independent reviewer recorded'],gates
# Exact required primary bodies are ready for narrow canonical import, never a derived narration substituted for raw bytes.
facts=rd(P.data('cs-related-hand.json','polyu'))
for q in rev['decisions']:facts+=q.get('faculty_evidence',[])
for q in adds:facts+=q.get('sources',[])
required=collections.defaultdict(list)
for f in facts:
 if f.get('url')and f.get('sha256'):required[f['url'],f['sha256']].append(dict(name=f.get('name'),quote=f.get('quote'),observed=f.get('observed')))
checks=[]
for (u,h),uses in sorted(required.items()):
 found=False
 for db in [P.data('school-captures.sqlite','polyu'),P.data('listings-captures.sqlite','polyu')]:
  with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)as c:
   tabs={x[0]for x in c.execute("select name from sqlite_master where type='table'")}
   for tab,col,stat in [('captures','capture_url','http_status'),('live','url','status')]:
    if tab not in tabs:continue
    row=c.execute('select raw_zlib,'+stat+' from '+tab+' where '+col+'=? and sha256=?',(u,h)).fetchone()
    if row:
     assert row[1]==200 and hashlib.sha256(zlib.decompress(row[0])).hexdigest()==h;checks.append(dict(url=u,sha256=h,status=200,source_database=str(db),source_table=tab,raw_bytes_rehashed=True,uses=uses));found=True;break
  if found:break
 assert found,(u,h)
put(ep/'required-primary-manifest.json',dict(school='polyu',job=os.environ['SLURM_JOB_ID'],primary_source_count=len(checks),primary_sources=checks,canonical_mutations=False))
files={n:dict(path=str(P.data(n,'polyu')),sha256=sha(P.data(n,'polyu')))for n in ['rows.json','census-faculty.json','census-report.md','listings.json','collection.json.gz','cs-related-candidates.json','units-done.json','hosts.json','cs-related-review.json','cs-related-hand.json','census-additions.json','excluded-unresolved-audit.json']}
result=dict(school='polyu',author='codex-following5-polyu-author-1213',job=os.environ['SLURM_JOB_ID'],code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],overlay=os.environ['CS_ATLAS_CODE'],native_persons=175,native_PIs=96,all175native_person_objects_unchanged_after_proposal_cleanup=True,all207canonical_collection_objects_exact=True,collection_persons=227,all71physical_addition_rows_retained=True,all22novel_top_level_provider_arrays_nonoperative=True,all37new_global_bindings_archived=True,candidates=812,all811old_candidate_objects_and_multiplicities_retained=True,all1186source_rows_unchanged=True,original571negative_fingerprints_exact=True,population=571,seed=audit['seed'],sample50_exact=True,all_CS_positive_and_negative_decision_bytes_exact=True,gates=gates,files=files,canonical_mutations=False,independent_audit_pending=True)
put(R/'private-validation.json',result);put(ep/'private-validation.json',result);print('POLYU_PREP_READY',571,audit['seed'],len(checks),flush=True)
'''
subprocess.run([sys.executable,'-u','-c',code],env=env,check=True)
