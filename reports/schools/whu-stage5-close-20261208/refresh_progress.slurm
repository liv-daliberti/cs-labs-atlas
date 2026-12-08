#!/bin/bash
#SBATCH --job-name=whu-progress-stage5
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:25:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/whu-stage5-source-20261207/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/whu-stage5-close-20261208/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I -u - <<'PY'
import json
import os
from pathlib import Path
import runpy

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import stage_gate as G

assert P.overlay_main() is None
assert all(G.evaluate('whu', str(i))['gate'] == 'pass' for i in range(6)), 'Deliver and verify WHU first.'
recipe = source / 'reports/schools/easy-wins-20261126'
order = json.loads((recipe / 'baseline.json').read_text())['school_order']
out = P.SCRATCH / 'whu-stage5-close-20261208' / ('progress-measurement-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
os.environ.update(ATLAS_PROGRESS_OUT_DIR=str(out), ATLAS_PROGRESS_SHARD_COUNT=str(len(order)),
                  ATLAS_PROGRESS_SHARD_INDEX=str(order.index('whu')))
runpy.run_path(str(recipe / 'refresh.py'), run_name='__main__')
snapshot = json.loads((out / 'snapshot.json').read_text())
assert [r['school'] for r in snapshot['rows']] == ['whu']
assert all(snapshot['rows'][0]['gates'][str(i)]['gate'] == 'pass' for i in range(6))
print('WHU_ONLY_CANONICAL_PROGRESS_MEASURED', out, flush=True)
PY
