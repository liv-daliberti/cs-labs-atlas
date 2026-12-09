#!/bin/bash
#SBATCH --job-name=ntu-sjtu-stage5-progress
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?Set the committed report checkout}/paths.sh"
export SNAPSHOT_REPO="$ATLAS_TASK_SOURCE_ROOT"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/first40-stage05-20261203/ntu-sjtu-final-20261208/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I -u - <<'PY'
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
bootstrap = source / 'tools/school_web.py'
runpy.run_path(str(bootstrap), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import stage_gate as G

assert P.overlay_main() is None
assert all(G.evaluate(key, str(i))['gate'] == 'pass'
           for key in ('ntu', 'sjtu') for i in range(6)), 'Verify both canonical deliveries first.'
recipe = source / 'reports/schools/easy-wins-20261126'
order = json.loads((recipe / 'baseline.json').read_text())['school_order']
root = P.SCRATCH / 'first40-stage05-20261203/ntu-sjtu-final-20261208' / ('progress-' + os.environ['SLURM_JOB_ID'])
root.mkdir(parents=True)
for key in ('ntu', 'sjtu'):
    out = root / key
    out.mkdir()
    env = dict(os.environ, ATLAS_PROGRESS_OUT_DIR=str(out),
               ATLAS_PROGRESS_SHARD_COUNT=str(len(order)),
               ATLAS_PROGRESS_SHARD_INDEX=str(order.index(key)))
    code = 'import runpy;runpy.run_path(' + repr(str(bootstrap)) + ',run_name="trusted_bootstrap");'
    code += 'runpy.run_path(' + repr(str(recipe / 'refresh.py')) + ',run_name="__main__")'
    subprocess.run([sys.executable, '-I', '-u', '-c', code], env=env, check=True)
    measured = json.loads((out / 'snapshot.json').read_text())
    assert [r['school'] for r in measured['rows']] == [key]
    row = measured['rows'][0]
    assert not row['inputs_changed_during_read']
    assert all(row['gates'][str(i)]['gate'] == 'pass' for i in range(6))
    print('VERIFIED_CANONICAL_SCHOOL_PROGRESS', key, out, flush=True)
print('TWO_SCHOOL_CANONICAL_PROGRESS_FINISHED', root, flush=True)
PY
