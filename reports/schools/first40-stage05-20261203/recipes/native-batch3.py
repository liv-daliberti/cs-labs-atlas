import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import atlas_paths as P
import overlay_root as O
import school_closeout as C

root=P.SCRATCH/'first40-stage05-20261203'
key=['nus','hit'][int(os.environ['SLURM_ARRAY_TASK_ID'])]
out=root/'repair-batch3'/key;out.mkdir(exist_ok=True)
original=json.loads((root/'repair-batch3/canonical-baseline.json').read_text())[key]
files=['faculty-periods.json'] if key=='nus' else ['identity-bindings-school.json','faculty-periods.json']
for name in files:
 p=P.data(name,key);expected=original['inputs'][str(p)]
 assert C.fingerprint(p)==expected, ('Canonical repair input changed since review; reconcile before replay',p)
specs=C.input_specs(key)
def state():return {p:C.fingerprint(p,s['content']) for p,s in specs.items()}
before=state()
overlay=root/'repair-replays'/(key+'-'+os.environ['SLURM_JOB_ID'])
O.build(key,overlay,worktree=P.CODE,private=True)
for folder in {O.out_part(overlay,key,'reviewed',layout=O.layout_of()),P.data('census-overrides.json',root=overlay).parent}:
 frozen=folder.with_name(folder.name+'-frozen');shutil.copytree(folder,frozen,symlinks=False);shutil.rmtree(folder);frozen.rename(folder)
source_root=Path(os.environ['CS_ATLAS_TOOLS']).parent
patches={}
for name in files:
 source=P.data(name,key,root=source_root,layout='split');target=O.out_part(overlay,key,'reviewed',layout=O.layout_of())/name
 assert overlay in target.parents and not target.is_symlink()
 shutil.copy2(source,target);patches[name]=dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest())
bibliography=root/'automatic-identities/hit-extended-bibliography' if key=='hit' else root/key
bibliography_sources={}
for name,candidate in [('dblp-dump-persons-school.json.gz','refreshed-dblp-persons-school.json.gz'),('dblp-dump-pages-school.json.gz','refreshed-dblp-pages-school.json.gz')]:
 target=O.out_part(overlay,key,'raw',layout=O.layout_of())/P.data(name,key).name
 assert overlay.resolve() in target.resolve().parents
 source=bibliography/candidate
 expected=C.fingerprint(source)
 shutil.copy2(source,target)
 assert C.fingerprint(target)==expected
 bibliography_sources[name]=dict(path=str(source),fingerprint=expected)
assert state()==before, 'Canonical inputs changed during cloning'
env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'))
preflight="from pathlib import Path;import atlas_paths as P,sys;root=Path(sys.argv[1]).resolve();key=sys.argv[2];assert all(root in P.data(n,key).resolve().parents for n in ['pis.json','students.json','lab_papers.jsonl.gz','report.json','identity-bindings-school.json']);print('PRIVATE_REPAIR_PATHS_VERIFIED',key,flush=True)"
subprocess.run([sys.executable,'-c',preflight,str(overlay),key],env=env,check=True)
seal=dict(school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],overlay=str(overlay),canonical_inputs=before,reviewed_patches=patches,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
seal['bibliography_sources']=bibliography_sources
(out/'repair-input-seal.json').write_text(json.dumps(seal,ensure_ascii=False,indent=2)+'\n')
subprocess.run([sys.executable,'-u',str(Path(os.environ['CS_ATLAS_TOOLS'])/'pi_hierarchy.py'),key],env=env,check=True)
check="""import json,sys,datetime as dt;from pathlib import Path;import stage_gate as G;import atlas_paths as P;k=sys.argv[1];out=Path(sys.argv[2]);g={str(i):G.evaluate(k,str(i)) for i in range(6)};r=dict(school=k,measured_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),gates=g,all_0_to_5_pass=all(x['gate']=='pass' for x in g.values()),notice='Private verified candidate; canonical promotion remains separate.');(out/'repair-gates.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\\n');print('REPAIR_GATES',k,{s:len(x.get('unwaived_items',x.get('items',[]))) for s,x in g.items() if x['gate']!='pass'},flush=True)"""
subprocess.run([sys.executable,'-c',check,key,str(out)],env=env,check=True)
after=state();changed=[p for p in before if before[p]!=after[p]]
outputs={n:C.fingerprint(O.out_part(overlay,key,'derived',layout=O.layout_of())/n) for n in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json','home-departments-school.json']}
(out/'repair-output-receipt.json').write_text(json.dumps(dict(school=key,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],canonical_unchanged=not changed,changed_inputs=changed,outputs=outputs,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()),indent=2)+'\n')
assert not changed, ('Canonical evidence changed during repair replay',changed)
print('REPAIR_VERIFICATION_FINISHED',key,flush=True)
