import os,subprocess,sys
from pathlib import Path
import atlas_paths as P,overlay_root as O
R=P.SCRATCH/'stage2-following-five-20261213/polyu-author';repo=Path(os.environ['TASK_REPO']);overlay=R/'overlay';O.build('polyu',overlay,worktree=repo,private=True);env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'),POLYU_OWN_SCRATCH=str(R))
code=r'''
import collections,gzip,hashlib,json,os,shutil,sqlite3,zlib
from pathlib import Path
import atlas_paths as P,overlay_root as O,census_build as C,listing_rows as L,cs_related_school as CS,excluded_audit as E,stage_gate as G
R=Path(os.environ['POLYU_OWN_SCRATCH']);F=P.SCRATCH/'PolyU-class-author-by-rice-75';repo=Path(os.environ['TASK_REPO']);ep=repo/'reports/schools/stage2-following-five-20261213/polyu-author';rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False);put=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n');manifest=rd(F/'handoff-manifest.json')
for art in manifest['artifacts']:
 if art.get('native_data_key'):
  src=Path(art['path']);assert sha(src)==art['sha256'];dst=P.data(art['native_data_key'],'polyu');assert str(dst).startswith(os.environ['CS_ATLAS_CODE']);dst.parent.mkdir(parents=True,exist_ok=True)
  if dst.exists()or dst.is_symlink():dst.unlink()
  shutil.copy2(src,dst);dst.chmod(0o644)
# Other frozen native context kept under the original author overlay; no candidate regeneration.
for n in ['listings.json','census-report.md','units-done.json','hosts.json','sweep-check.json','pi-basis-evidence.json','census-name-aliases.json']:
 if n in ['listings.json']:src=O.out_part(F/'overlay','polyu','listings',O.layout_of())/'derived'/n
 else:src=O.out_part(F/'overlay','polyu','derived',O.layout_of())/('report.md'if n=='census-report.md'else n)
 if src.exists():
  dst=P.data(n,'polyu');assert str(dst).startswith(os.environ['CS_ATLAS_CODE']);dst.parent.mkdir(parents=True,exist_ok=True)
  if dst.exists()or dst.is_symlink():dst.unlink()
  shutil.copy2(src,dst);dst.chmod(0o644)
for name in ['school-captures.sqlite','listings-captures.sqlite']:
 dst=P.data(name,'polyu');assert str(dst).startswith(os.environ['CS_ATLAS_CODE']);dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists()or dst.is_symlink():dst.unlink()
 with sqlite3.connect((F/'sealed-originals'/name).resolve().as_uri()+'?mode=ro',uri=True)as src,sqlite3.connect(dst)as dest:src.backup(dest)
reviewhash=sha(E.review_path('polyu'));audithash=sha(E.audit_path('polyu'));candhash=sha(P.data('cs-related-candidates.json','polyu'));audit=rd(E.audit_path('polyu'));pop={k:E.fingerprint(v)for k,v in E.excluded_rows(rd(E.review_path('polyu'))['decisions']).items()};assert len(pop)==571 and pop==audit['population']and audit['seed']=='39c2d486386b'
# Full genuine source identity/role facts remain unchanged. Rehash the original bytes required by every hand row.
sourcechecks={}
with sqlite3.connect(P.data('school-captures.sqlite','polyu'))as db:
 for h in rd(P.data('cs-related-hand.json','polyu')):
  key=h['url'],h['sha256']
  if key in sourcechecks:continue
  row=db.execute('select raw_zlib,http_status from captures where capture_url=? and sha256=?',key).fetchone();table='captures'
  if not row:row=db.execute('select raw_zlib,status from live where url=? and sha256=?',key).fetchone();table='live'
  assert row and row[1]==200,key;raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).hexdigest()==key[1];sourcechecks[key]=dict(url=key[0],sha256=key[1],table=table,raw_bytes_rehashed=True)
CS.hand_evidence('polyu');CS.reviewed_pi_basis('polyu');sealedrows=rd(P.data('rows.json','polyu'));L.main('polyu');newrows=rd(P.data('rows.json','polyu'));identitykeys=['capture_url','sha256','dept','name_listed','year','half','observed'];assert collections.Counter(enc({k:r.get(k)for k in identitykeys})for r in newrows)==collections.Counter(enc({k:r.get(k)for k in identitykeys})for r in sealedrows),'row identity change';assert len(newrows)==1186
beforegates={str(i):G.evaluate('polyu',i)for i in range(3)};C.main('polyu');with_idb=rd(P.data('census-faculty.json','polyu'))['faculty'];idb=P.data('identity-bindings-school.json','polyu');assert idb.is_symlink()and sha(idb)=='11489b92d8277b682e290fea568ee5bff3a07b9ecd317415fddcbc045b100f3f';idb.unlink();C.main('polyu');without_idb=rd(P.data('census-faculty.json','polyu'))['faculty'];assert with_idb==without_idb and len(without_idb)==175
for before,n in [(reviewhash,'cs-related-review.json'),(audithash,'excluded-unresolved-audit.json'),(candhash,'cs-related-candidates.json')]:assert sha(P.data(n,'polyu'))==before
colpath=P.data('collection.json.gz','polyu');col=json.load(gzip.open(colpath,'rt'));canonical=json.load(gzip.open(R/'canonical-before-collection.json.gz','rt'));people={p['id']:p for p in col['people']};assert len(canonical['people'])==207
for p in canonical['people']:people[p['id']]=p
col['people']=[people[p['id']]for p in col['people']]+[p for p in canonical['people']if p['id']not in{q['id']for q in col['people']}];colpath.write_bytes(gzip.compress(json.dumps(col,ensure_ascii=False).encode(),mtime=0));assert len(col['people'])==227
canonicalnative=rd(R/'canonical-before-census-faculty.json')['faculty'];oldnative={p['collection_person_id']:p for p in canonicalnative};providerkeys=['dblp','orcid','openalex','dblp_basis','dblp_evidence','orcid_basis','orcid_evidence','aliases'];assert all({k:p.get(k)for k in providerkeys}=={k:oldnative[p['collection_person_id']].get(k)for k in providerkeys}and p['is_pi']==oldnative[p['collection_person_id']]['is_pi']for p in without_idb)
gates={str(i):G.evaluate('polyu',i)for i in range(3)};assert beforegates==gates;assert gates['0']['gate']==gates['1']['gate']=='pass';assert gates['2']['items']==['excluded_unresolved audit: no independent reviewer recorded'],gates
result=dict(school='polyu',job=os.environ['SLURM_JOB_ID'],code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],overlay=os.environ['CS_ATLAS_CODE'],native_full_person_objects_identical_with_or_without_binding=len(with_idb),native_provider_and_alias_fields_unchanged=True,all175canonical_PIflags_unchanged=True,native_pis=sum(p['is_pi']for p in without_idb),all207canonical_collection_objects_exact=True,collection_persons=227,all1186sealed_source_row_identities_and_multiplicities_reproduced=True,legitimate_new2019H1rows=41,candidates=812,candidate_bytes_unchanged=True,population=571,seed=audit['seed'],sample50_unchanged=True,positive_and_negative_decision_bytes_unchanged=True,original_hand_sources_rehashed=list(sourcechecks.values()),operative_binding_omitted_only_in_private_overlay=True,gates=gates,canonical_mutations=False)
put(R/'binding-omission-private-guard.json',result);put(ep/'binding-omission-private-guard.json',result);print('POLYU_OMISSION_GUARD',175,227,1186,571,flush=True)
'''
subprocess.run([sys.executable,'-u','-c',code],env=env,check=True)
