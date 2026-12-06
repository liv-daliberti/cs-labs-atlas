"""Freeze reviewed source proposals and draw real audits, without canonical writes."""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import atlas_paths as P
import overlay_root as O
import school_closeout as C

batch = Path(os.environ['FIRST40_BATCH_DIR'])
source = Path(os.environ['CS_ATLAS_TOOLS']).parent
for school, names in {
    'ucsd': ['identity-bindings-school.json', 'group-source-evidence.json',
             'audit-identity.json', 'pi-publication-lists.json'],
    'pku': ['identity-bindings-school.json'],
}.items():
    out = batch / school
    out.mkdir(parents=True, exist_ok=False)
    specs = C.input_specs(school)
    before = {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
    overlay = out / 'overlay'
    O.build(school, overlay, worktree=source, private=True)
    for folder in {O.out_part(overlay, school, 'reviewed', layout=O.layout_of()),
                   P.data('census-overrides.json', root=overlay).parent}:
        frozen = folder.with_name(folder.name + '-frozen')
        shutil.copytree(folder, frozen, symlinks=False)
        shutil.rmtree(folder)
        frozen.rename(folder)
    patches = {}
    for name in names:
        src = P.data(name, school, root=source, layout='split')
        dst = O.out_part(overlay, school, 'reviewed', layout=O.layout_of()) / name
        assert overlay.resolve() in dst.resolve().parents and not dst.is_symlink()
        shutil.copy2(src, dst)
        patches[name] = dict(path=str(src), sha256=hashlib.sha256(src.read_bytes()).hexdigest())
    env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
               CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'),
               CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
               CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
               CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'))
    code = '''import json,sys;from pathlib import Path;import stage_audit as A
key=sys.argv[1];out=Path(sys.argv[2]);draw=A.draw(key,'identity','codex-stage5-20261206',redraw=True)
(out/'frozen-draw.json').write_text(json.dumps(draw,ensure_ascii=False,indent=2)+'\\n')
facts=A.population(key,'identity')
(out/'frozen-cases.json').write_text(json.dumps({n:dict(fingerprint=fp,facts=f) for n,(fp,f) in facts.items()},ensure_ascii=False,indent=2)+'\\n')
(out/'review-page.md').write_text(A.review_page(key,'identity')+'\\n')
print('REAL_IDENTITY_DRAW',key,len(draw['population']),len(draw['sample']),draw['seed'],draw['sample_hash'],flush=True)
'''
    subprocess.run([sys.executable, '-c', code, school, str(out)], env=env, check=True)
    after = {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
    changed = [p for p in before if before[p] != after[p]]
    receipt = dict(school=school, snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                   reviewed_patches=patches, overlay=str(overlay), canonical_unchanged=not changed,
                   changed_inputs=changed, prepared_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (out / 'draw-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    assert not changed, changed
