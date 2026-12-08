"""Run the normal builder privately over five finite, reviewed source additions."""
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

B = P.SCRATCH / 'ntu-target40-20261208'
OUT = B / 'native-final-five'
OUT.mkdir(exist_ok=False)
ROOT = Path(os.environ['CS_ATLAS_TOOLS']).parent
PLAN = json.loads((B / 'materialization-final-five.json').read_text())
specs = C.input_specs('ntu')


def state():
    return {str(p): C.fingerprint(p, spec['content']) for p, spec in specs.items()}


before = state()
assert C.fingerprint(P.data('pi-works.sqlite', 'ntu'))['sha256'] == PLAN['raw_preimage']['sha256']
overlay = OUT / 'overlay'
O.build('ntu', overlay, worktree=ROOT, private=True)
for folder in {O.out_part(overlay, 'ntu', 'reviewed', layout=O.layout_of()),
               P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
reviewed = O.out_part(overlay, 'ntu', 'reviewed', layout=O.layout_of())
patch = ROOT / 'hierarchy/ntu/reviewed/identity-bindings-school.json'
assert C.fingerprint(patch)['sha256'] == PLAN['reviewed_sha256']
shutil.copy2(patch, reviewed / patch.name)
raw = Path(PLAN['proposed_raw']['path'])
assert C.fingerprint(raw)['sha256'] == PLAN['proposed_raw']['sha256']
destination = O.out_part(overlay, 'ntu', 'raw', layout=O.layout_of()) / raw.name
if destination.is_symlink():
    destination.unlink()
shutil.copy2(raw, destination)
assert overlay.resolve() in destination.resolve().parents
assert state() == before
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'),
           CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'),
           CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'),
           CS_ATLAS_CAPTURES=str(overlay / 'captures'))
seal = dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before,
            reviewed_sha256=PLAN['reviewed_sha256'], proposed_raw=PLAN['proposed_raw'],
            overlay=str(overlay), normal_builder=True, force=True)
(OUT / 'input-seal.json').write_text(json.dumps(seal, indent=2) + '\n')
bootstrap = ROOT / 'tools/school_web.py'
runner = ('import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");'
          'import incremental_build;raise SystemExit(incremental_build.main(["ntu","--force"]))')
subprocess.run([sys.executable, '-I', '-u', '-c', runner, str(bootstrap)], env=env, check=True)
after = state()
changed = [p for p in before if before[p] != after[p]]
derived = O.out_part(overlay, 'ntu', 'derived', layout=O.layout_of())
receipt = dict(code_commit=seal['code_commit'], canonical_unchanged=not changed,
               changed_inputs=changed, outputs={n: C.fingerprint(derived / n) for n in
               ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json']},
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(OUT / 'output-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
assert not changed, changed
print('NATIVE_FINISHED', OUT, flush=True)
