"""Freeze a new source-only stock frame; no native build and no verdicts."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C


def main():
    root=P.SCRATCH/'ntu-stage5-finish-20261208'
    name=os.environ['NTU_STAGE5_IDENTITY_FRAME']
    assert re.fullmatch(r'final-identity-frame-v[3-9]',name)
    frame=root/name; source=root/(name+'-source');overlay=source/'overlay'
    assert not frame.exists() and not source.exists()
    specs=C.input_specs('ntu')
    before={p:C.fingerprint(p,v['content']) for p,v in specs.items()}
    source.mkdir();frame.mkdir()
    code=Path(os.environ['CS_ATLAS_TOOLS']).parent
    O.build('ntu',overlay,worktree=code,private=True)
    reviewed=O.out_part(overlay,'ntu','reviewed',layout='school')
    for folder in {reviewed,P.data('census-overrides.json',root=overlay).parent}:
        frozen=folder.with_name(folder.name+'-frozen')
        shutil.copytree(folder,frozen,symlinks=False);shutil.rmtree(folder);frozen.rename(folder)
    for path in P.reviewed_path('','ntu',code).glob('*.json'):
        shutil.copy2(path,reviewed/path.name)
    charters=source/'school-configs';shutil.copytree(code/'schools',charters)
    (overlay/'schools').unlink();(overlay/'schools').symlink_to(charters)
    env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'))
    command='''import runpy,sys,json,shutil;from pathlib import Path
runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap")
import stage_audit as A;import atlas_paths as P
frame=Path(sys.argv[2]);doc=A.draw("ntu","identity","codex-ntu-stage5-finish-1208",n=50,seed="ntu-identity-stage5-20261206",redraw=True)
pop=A.population("ntu","identity");facts={k:v[1] for k,v in pop.items()};mandatory=A.must_draw("identity",facts)
shutil.copy2(A.json_path("ntu","identity"),frame/"audit-identity.json")
(frame/"facts.json").write_text(json.dumps(facts,ensure_ascii=False,indent=1)+"\\n")
(frame/"review.md").write_text(A.review_page("ntu","identity"))
receipt=dict(school="ntu",population=len(pop),mandatory=len(mandatory),sample=len(doc["sample"]),seed=doc["seed"],sample_hash=doc["sample_hash"],private_audit=str(A.json_path("ntu","identity")),frame=str(frame),sampled_hold_names=[k for k in doc["sample"] if k not in mandatory],source_repaired_worker=doc["worker"],reviewer=None,verdicts=0)
(frame/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=1)+"\\n");print(json.dumps(receipt),flush=True)
'''
    subprocess.run([sys.executable,'-I','-u','-c',command,str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py'),str(frame)],env=env,check=True)
    assert {p:C.fingerprint(p,v['content']) for p,v in specs.items()}==before
    (source/'source-seal.json').write_text(json.dumps(dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],canonical_inputs_unchanged=True,reviewed={p.name:C.fingerprint(p)['sha256'] for p in reviewed.glob('*.json')},frame=str(frame)),indent=1)+'\n')


if __name__=='__main__':
    main()
