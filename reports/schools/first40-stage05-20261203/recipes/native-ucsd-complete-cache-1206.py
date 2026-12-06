"""Verify complete UCSD candidate context with reviewed corrections and holds."""
import datetime as dt
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import atlas_paths as P
import overlay_root as O
import school_closeout as C
root=P.SCRATCH/'first40-stage05-20261203';batch=Path(os.environ['FIRST40_BATCH_DIR']);key='ucsd'
files=['identity-bindings-school.json','group-source-evidence.json','audit-identity.json','pi-publication-lists.json']
bibliography=root/'ucsd-complete-cache-1206'
application_path=bibliography/'bounded-source-application.json'
application=json.loads(application_path.read_text())
out=batch/key;out.mkdir(parents=True,exist_ok=True);assert not (out/'repair-input-seal.json').exists()
source_root=Path(os.environ['CS_ATLAS_TOOLS']).parent
specs=C.input_specs(key)
def state():return {p:C.fingerprint(p,s['content']) for p,s in specs.items()}
before=state()
# Proposed reviewed files may differ from main; bind their exact committed bytes.
proposed=json.loads((batch/'proposed-source-manifest.json').read_text())
for name in files:
 branch=P.data(name,key,root=source_root,layout='split')
 assert branch.exists() and hashlib.sha256(branch.read_bytes()).hexdigest()==proposed[name]['sha256'],('Proposed input mismatch',key,name)
overlay=root/'repair-replays'/(key+'-'+os.environ['SLURM_JOB_ID']);O.build(key,overlay,worktree=source_root,main=P.CODE,private=True,layout='school')
for folder in {O.out_part(overlay,key,'reviewed',layout='school'),P.data('census-overrides.json',root=overlay).parent}:
 frozen=folder.with_name(folder.name+'-frozen');shutil.copytree(folder,frozen,symlinks=False);shutil.rmtree(folder);frozen.rename(folder)
patches={}
for name in files:
 source=P.data(name,key,root=source_root,layout='split');target=O.out_part(overlay,key,'reviewed',layout='school')/name
 assert overlay.resolve() in target.resolve().parents and not target.is_symlink();shutil.copy2(source,target)
 patches[name]=dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest())
bibliography_sources={}
if bibliography:
 for name,candidate in [('dblp-dump-persons-school.json.gz','refreshed-dblp-persons-school.json.gz')]:
  source=bibliography/candidate;target=O.out_part(overlay,key,'raw',layout='school')/P.data(name,key).name
  assert source.exists() and overlay.resolve() in target.resolve().parents
  expected=C.fingerprint(source)
  assert hashlib.sha256(source.read_bytes()).hexdigest()==application['bounded_cache']['sha256']
  shutil.copy2(source,target);assert C.fingerprint(target)==expected
  bibliography_sources[name]=dict(path=str(source),fingerprint=expected)
assert not P.data('dblp-dump-pages-school.json.gz',key).exists(), 'Canonical pagination scope changed'
assert not (O.out_part(overlay,key,'raw',layout='school')/P.data('dblp-dump-pages-school.json.gz',key).name).exists(), 'Unexpected private pagination refresh'
assert state()==before,('Canonical inputs changed during freeze',key)
env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'))
preflight="from pathlib import Path;import atlas_paths as P,sys;root=Path(sys.argv[1]).resolve();key=sys.argv[2];assert all(root in P.data(n,key).resolve().parents for n in ['pis.json','students.json','lab_papers.jsonl.gz','report.json','identity-bindings-school.json']);print('PRIVATE_REPAIR_PATHS_VERIFIED',key,flush=True)"
subprocess.run([sys.executable,'-c',preflight,str(overlay),key],env=env,check=True)
seal=dict(bounded_application=dict(path=str(application_path),sha256=hashlib.sha256(application_path.read_bytes()).hexdigest()),recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],overlay=str(overlay),canonical_inputs=before,reviewed_patches=patches,bibliography_sources=bibliography_sources,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(out/'repair-input-seal.json').write_text(json.dumps(seal,ensure_ascii=False,indent=2)+'\n')
# Bind the existing admitted package for relationship-level preservation.
import gzip
package_files=['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']
package_before={name:C.fingerprint(P.data(name,key)) for name in package_files}
def read_json(path):return json.loads(path.read_text())
def read_rows(path):
 with gzip.open(path,'rt') as handle:return [json.loads(line) for line in handle if line.strip()]
old_pis=read_json(P.data('pis.json',key));old_students=read_json(P.data('students.json',key))
old_papers=read_rows(P.data('lab_papers.jsonl.gz',key));old_links=read_rows(P.data('student_papers.jsonl.gz',key))
subprocess.run([sys.executable,'-u',str(Path(os.environ['CS_ATLAS_TOOLS'])/'pi_hierarchy.py'),key],env=env,check=True)
# All admissions and exact student rows must remain present. Paper identities
# may move to an explicitly retained edition; record the exact matching route.
derived=O.out_part(overlay,key,'derived',layout='school')
new_pis=read_json(derived/'pis.json');new_students=read_json(derived/'students.json')
new_papers=read_rows(derived/'lab_papers.jsonl.gz');new_links=read_rows(derived/'student_papers.jsonl.gz')
def student_rows(value):return {pi:sorted(json.dumps(row,sort_keys=True) for row in rows) for pi,rows in value.items()}
def identifiers(row):
 result=[]
 for kind in ['oa','work','doi']:
  value=row.get(kind)
  if value:
   assert isinstance(value,str),(kind,type(value))
   if kind=='doi':value=value.lower().removeprefix('https://doi.org/').removeprefix('http://doi.org/')
   result.append((kind,value))
 return result
def primary(row):
 values=identifiers(row)
 return values[0] if values else None
aliases={};primaries=set()
for row in new_papers:
 pi=row['pi'];p=primary(row)
 if p:primaries.add((pi,p))
 for item in [row]+(row.get('editions') or []):
  for ident in identifiers(item):aliases[(pi,ident)]=p
missing=[];via_edition=0;via_identifier=0
for row in old_papers:
 pi=row['pi'];ids=identifiers(row);old_primary=primary(row)
 if (pi,old_primary) in primaries:continue
 if (pi,old_primary) in aliases:via_edition+=1;continue
 if any((pi,ident) in aliases for ident in ids):via_identifier+=1;continue
 missing.append({field:row.get(field) for field in ['pi','oa','work','doi','title','year']})
def link_key(row):
 ident=primary(row)
 assert ident is not None,('Student paper has no stable identifier',row)
 return row['pi'],row['student'],aliases.get((row['pi'],ident),ident)
new_link_keys={link_key(row) for row in new_links}
missing_links=[{field:row.get(field) for field in ['pi','student','name','oa','work']} for row in old_links if link_key(row) not in new_link_keys]
preservation=dict(checked_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
 pis_before=len(old_pis),pis_after=len(new_pis),all_existing_pis_preserved={row['pi'] for row in old_pis}=={row['pi'] for row in new_pis},
 student_labs_before=sum(bool(rows) for rows in old_students.values()),student_labs_after=sum(bool(rows) for rows in new_students.values()),
 memberships_before=sum(map(len,old_students.values())),memberships_after=sum(map(len,new_students.values())),all_exact_membership_rows_preserved=student_rows(old_students)==student_rows(new_students),
 lab_paper_rows_before=len(old_papers),lab_paper_rows_after=len(new_papers),retained_via_explicit_edition=via_edition,retained_via_other_exact_identifier=via_identifier,missing_paper_relationships=missing,
 student_paper_rows_before=len(old_links),student_paper_rows_after=len(new_links),missing_student_paper_relationships=missing_links,
 all_existing_paper_relationships_preserved=not missing,all_existing_student_paper_relationships_preserved=not missing_links,
 canonical_package_unchanged=package_before=={name:C.fingerprint(P.data(name,key)) for name in package_files},
 notice='Private candidate only. Any true missing relationship requires individual original-source review before promotion; no automatic genre exception or waiver.')
(out/'preservation.json').write_text(json.dumps(preservation,ensure_ascii=False,indent=2)+'\n')
assert preservation['all_existing_pis_preserved'] and preservation['all_exact_membership_rows_preserved'] and preservation['canonical_package_unchanged'],preservation
allowed_pi={(r['pi'],r['oa']) for r in application['exact_oa_only_exclusions']}
allowed_student={(r['relationship']['pi'],r['relationship']['student'],r['relationship']['oa']) for r in application['allowed_missing_student_links']}
unapproved_pi=[r for r in missing if (r['pi'],r['oa']) not in allowed_pi]
unapproved_student=[r for r in missing_links if (r['pi'],r['student'],r['oa']) not in allowed_student]
held_pi=[r for r in application['preserved_pi_holds'] if (r['pi'],('oa',r['oa'])) not in aliases]
held_student=[r for r in application['preserved_student_holds'] if link_key(r) not in new_link_keys]
old_pi_by_name={r['pi']:r for r in old_pis};new_pi_by_name={r['pi']:r for r in new_pis}
protected_fields=['personIds','rank','title','departments','piBasis','lab','periods','listings','listingsAfterMove','mergedCensusRows']
metadata_changes=[dict(pi=pi,field=field,before=row.get(field),after=new_pi_by_name[pi].get(field)) for pi,row in old_pi_by_name.items() for field in protected_fields if row.get(field)!=new_pi_by_name[pi].get(field)]
old_anchor_losses=[dict(pi=pi,field=field,missing=sorted(set(row.get(field) or [])-set(new_pi_by_name[pi].get(field) or []))) for pi,row in old_pi_by_name.items() for field in ['dblp','orcid','names'] if set(row.get(field) or [])-set(new_pi_by_name[pi].get(field) or [])]
new_orcid_links=[dict(pi=pi,added=sorted(set(row.get('orcid') or [])-set(old_pi_by_name[pi].get('orcid') or []))) for pi,row in new_pi_by_name.items() if set(row.get('orcid') or [])-set(old_pi_by_name[pi].get('orcid') or [])]
preservation.update(old_anchor_losses=old_anchor_losses,unreviewed_new_secondary_orcid_links=new_orcid_links)
assert not(old_anchor_losses or new_orcid_links), preservation
preservation.update(approved_oa_only_pi_correction_count=len(allowed_pi),approved_student_correction_count=len(allowed_student),unapproved_missing_pi_relationships=unapproved_pi,unapproved_missing_student_relationships=unapproved_student,unpreserved_seven_pi_holds=held_pi,unpreserved_two_student_holds=held_student,unapproved_pi_metadata_changes=metadata_changes,all_paper_changes_source_reviewed=not(unapproved_pi or unapproved_student),all_unresolved_relationships_preserved=not(held_pi or held_student))
(out/'preservation.json').write_text(json.dumps(preservation,ensure_ascii=False,indent=2)+'\n')
assert not(unapproved_pi or unapproved_student or held_pi or held_student or metadata_changes), preservation


check="""import json,sys,datetime as dt;from pathlib import Path;import stage_gate as G;import atlas_paths as P;k=sys.argv[1];out=Path(sys.argv[2]);g={str(i):G.evaluate(k,str(i)) for i in range(6)};r=dict(school=k,measured_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),gates=g,all_0_to_5_pass=all(x['gate']=='pass' for x in g.values()),notice='Private verified candidate; canonical promotion remains separate.');(out/'repair-gates.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\\n');print('REPAIR_GATES',k,{s:len(x.get('unwaived_items',x.get('items',[]))) for s,x in g.items() if x['gate']!='pass'},flush=True)"""
subprocess.run([sys.executable,'-c',check,key,str(out)],env=env,check=True)
after=state();changed=[p for p in before if before[p]!=after[p]]
outputs={n:C.fingerprint(O.out_part(overlay,key,'derived',layout='school')/n) for n in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json','home-departments-school.json']}
(out/'repair-output-receipt.json').write_text(json.dumps(dict(school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],canonical_unchanged=not changed,changed_inputs=changed,outputs=outputs,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()),indent=2)+'\n')
assert not changed,('Canonical evidence changed during native validation',changed)
print('NATIVE_VERIFICATION_FINISHED',key,flush=True)
