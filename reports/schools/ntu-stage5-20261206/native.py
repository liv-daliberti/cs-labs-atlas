"""Verify a private native NTU rebuild and preserve exact admitted relationships."""
import datetime as dt
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import atlas_paths as P
import overlay_root as O
import school_closeout as C

key='ntu'
out=P.SCRATCH/'stage5-ntu-20261206'/os.environ.get('NTU_RUN','baseline-native')
out.mkdir(parents=True,exist_ok=True)
source_root=Path(os.environ['CS_ATLAS_TOOLS']).parent
specs=C.input_specs(key)
def state():return {str(p):C.fingerprint(p,s['content']) for p,s in specs.items()}
before=state()
overlay=out/'overlay'
O.build(key,overlay,worktree=source_root,private=True)
for folder in {O.out_part(overlay,key,'reviewed',layout=O.layout_of()),P.data('census-overrides.json',root=overlay).parent}:
 frozen=folder.with_name(folder.name+'-frozen')
 shutil.copytree(folder,frozen,symlinks=False)
 shutil.rmtree(folder)
 frozen.rename(folder)
patches={}
for name in ['identity-bindings-school.json','census-overrides-school.json','pi-publication-lists.json','audit-identity.json','paper-claim-review.json','lab-coverage-reasons.json','census-additions.json']:
 src=P.data(name,key,root=source_root,layout='split');dst=O.out_part(overlay,key,'reviewed',layout=O.layout_of())/name
 assert overlay.resolve() in dst.resolve().parents
 if src.exists():
  shutil.copy2(src,dst);patches[name]=dict(source=str(src),fingerprint=C.fingerprint(src))
# Preserve every admitted canonical snapshot record and every expanded query
# record; all intersecting person records and page values were verified equal.
bibliography_sources={}
bibliography_tag=os.environ.get('NTU_BIBLIOGRAPHY_TAG','')
assert bibliography_tag in ('','class20-','owned2-'),bibliography_tag
bibliography_union={}
if bibliography_tag=='owned2-':
 assert os.environ.get('NTU_EXPANDED'), 'owned2 source union requires the expanded private corpus'
 union_path=P.SCRATCH/'stage5-ntu-20261206'/'owned2-bibliography-preservation-union.json'
 assert C.fingerprint(union_path)['sha256']=='650500b9074858b96a0aca1b8461a8a410ec86a8e55484c3c43808e3f7bc659e'
 union=json.loads(union_path.read_text())
 assert union['all_prior_person_objects_exact'] and union['all_prior_by_name_edges_retained'] and union['all_prior_page_values_exact']
 assert set(union['added_persons'])=={'https://dblp.org/pid/120/6835','https://dblp.org/pid/91/5936-1'}
 for label in ('persons','pages'):
  old_path=P.SCRATCH/'stage5-ntu-20261206'/('class20-preserved-dblp-'+label+'.json.gz')
  new_path=Path(union['outputs'][label]['path'])
  assert C.fingerprint(old_path)['sha256']==union['sources'][str(old_path)]
  assert C.fingerprint(new_path)['sha256']==union['outputs'][label]['sha256']
  old=json.loads(gzip.decompress(old_path.read_bytes()))
  new=json.loads(gzip.decompress(new_path.read_bytes()))
  assert all(new[label][key]==value for key,value in old[label].items())
  if label=='persons':
   assert len(old[label])==1930 and len(new[label])==1932
   assert all(set(value)<=set(new['by_name'][key]) for key,value in old['by_name'].items())
 bibliography_union=dict(receipt=str(union_path),fingerprint=C.fingerprint(union_path),
  scope='Private complete two-person source expansion only; every prior1930 object, name edge and page value retained. No paper admission waiver.')
for name,candidate in [('dblp-dump-persons-school.json.gz','refreshed-dblp-persons-school.json.gz'),('dblp-dump-pages-school.json.gz','refreshed-dblp-pages-school.json.gz')]:
 src=(P.SCRATCH/'stage5-ntu-20261206'/(bibliography_tag+('preserved-dblp-persons.json.gz' if 'persons' in name else 'preserved-dblp-pages.json.gz'))) if os.environ.get('NTU_EXPANDED') else P.SCRATCH/'first40-stage05-20261203/ntu'/candidate
 dst=O.out_part(overlay,key,'raw',layout=O.layout_of())/P.data(name,key).name
 assert overlay.resolve() in dst.resolve().parents
 expected=C.fingerprint(src);shutil.copy2(src,dst);assert C.fingerprint(dst)==expected
 bibliography_sources[name]=dict(source=str(src),fingerprint=expected,
  **({'union_preservation':bibliography_union} if bibliography_union else {}))
primary_page_sources={}
primary_page_tag=os.environ.get('NTU_PRIMARY_PAGES','')
assert primary_page_tag in ('','lu-v2'),primary_page_tag
if primary_page_tag:
 proposal_receipt=P.SCRATCH/'stage5-ntu-20261206'/'lu-primary-pages-private-proposal-v2.json'
 proposal=json.loads(proposal_receipt.read_text())
 src=Path(proposal['proposal'])
 assert C.fingerprint(P.data('pi-works.sqlite',key))['sha256']==proposal['source_sha256']
 expected=C.fingerprint(src)
 assert expected['sha256']==proposal['proposal_sha256']
 assert all(v['all_prior_rows_identical'] for v in proposal['tables'].values())
 dst=O.out_part(overlay,key,'raw',layout=O.layout_of())/P.data('pi-works.sqlite',key).name
 assert overlay.resolve() in dst.resolve().parents
 shutil.copy2(src,dst)
 assert C.fingerprint(dst)==expected
 primary_page_sources['pi-works.sqlite']=dict(source=str(src),fingerprint=expected,
  preservation_receipt=str(proposal_receipt),receipt_fingerprint=C.fingerprint(proposal_receipt),
  scope='Private primary-page proposal only; native rules determine all admissions.')
recovery_metadata_sources={}
recovery_tag=os.environ.get('NTU_RECOVERY_TYPE','')
assert recovery_tag in ('','yujie-angular','yujie-angular-v2'),recovery_tag
if recovery_tag:
 proposal_receipt=P.SCRATCH/'stage5-ntu-20261206'/('yujie-angular-type-source-proposal'+('-v2' if recovery_tag.endswith('-v2') else '')+'.json')
 proposal=json.loads(proposal_receipt.read_text())
 src=Path(proposal['proposal'])
 name='dblp-recovered.jsonl.gz'
 canonical=P.data(name,key)
 assert C.fingerprint(canonical)['sha256']==proposal['source_sha256']
 expected=C.fingerprint(src)
 assert expected['sha256']==proposal['proposal_sha256']
 prior=[json.loads(line) for line in gzip.open(canonical,'rt')]
 proposed=[json.loads(line) for line in gzip.open(src,'rt')]
 assert len(prior)==len(proposed)==proposal['rows']
 changes=0
 for old,new in zip(prior,proposed):
  if old.get('pi')=='Yujie ZHANG' and old.get('dblp_key')=='journals/corr/abs-2601-12867':
   assert 'type' not in old and new==dict(old,type='preprint')
   changes+=1
  else:
   assert old==new
 assert changes==1
 dst=O.out_part(overlay,key,'work',layout=O.layout_of())/P.data(name,key).name
 assert overlay.resolve() in dst.resolve().parents
 shutil.copy2(src,dst)
 assert C.fingerprint(dst)==expected
 recovery_metadata_sources[name]=dict(source=str(src),fingerprint=expected,
  preservation_receipt=str(proposal_receipt),receipt_fingerprint=C.fingerprint(proposal_receipt),
  scope='Private exact-row independently reviewed preprint genre normalization; no identity or admission waiver.')
assert state()==before
baseline={}
for name in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']:
 src=P.data(name,key);dst=out/('baseline-'+name);shutil.copy2(src,dst);baseline[name]=str(dst)
env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'))
(out/'input-seal.json').write_text(json.dumps(dict(school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],canonical_inputs=before,reviewed_patches=patches,bibliography_sources=bibliography_sources,primary_page_sources=primary_page_sources,recovery_metadata_sources=recovery_metadata_sources,baseline=baseline,overlay=str(overlay)),indent=2)+'\n')
isolated_runner="import runpy,sys;runpy.run_path(sys.argv[1],run_name='trusted_school_web_bootstrap');sys.argv=sys.argv[2:];runpy.run_path(sys.argv[0],run_name='__main__')"
bootstrap=str(source_root/'tools/school_web.py')
subprocess.run([sys.executable,'-I','-u','-c',isolated_runner,bootstrap,str(source_root/'reports/schools/ntu-stage5-20261206/trace-native.py'),str(out)],env=env,check=True)
check="""import json,sys,datetime as dt;from pathlib import Path;import stage_gate as G;k='ntu';out=Path(sys.argv[1]);g={str(i):G.evaluate(k,str(i)) for i in range(6)};(out/'gates.json').write_text(json.dumps(g,indent=2)+'\\n');print('GATES', {i:(v['gate'],len(v.get('unwaived_items',v.get('items',[])))) for i,v in g.items()},flush=True)"""
subprocess.run([sys.executable,'-I','-c',"import runpy;runpy.run_path("+repr(bootstrap)+",run_name='trusted_school_web_bootstrap');"+check,str(out)],env=env,check=True)
after=state();changed=[p for p in before if before[p]!=after[p]]
outputs={n:C.fingerprint(O.out_part(overlay,key,'derived',layout=O.layout_of())/n) for n in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json']}
(out/'output-receipt.json').write_text(json.dumps(dict(school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],canonical_unchanged=not changed,changed_inputs=changed,outputs=outputs,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()),indent=2)+'\n')
assert not changed,changed
subprocess.run([sys.executable,'-I','-c',isolated_runner,bootstrap,str(source_root/'reports/schools/ntu-stage5-20261206/preserve.py'),str(out)],env=os.environ,check=True)
print('NATIVE_FINISHED',out,flush=True)
