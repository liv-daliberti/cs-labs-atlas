#!/bin/bash
#SBATCH --job-name=rutgers-missing-links-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/rutgers-takeover-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/rutgers-20261207"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" rutgers --out "${RUTGERS_PRIVATE_ROOT:?}" --worktree "${RUTGERS_WORKTREE:?}" --private
export CS_ATLAS_CODE="$RUTGERS_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$RUTGERS_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$RUTGERS_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$RUTGERS_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" - <<'PY'
import os
import shutil
from pathlib import Path
import atlas_paths as P
before = Path(os.environ['RUTGERS_REPORT']) / 'takeover-before'
private = Path(os.environ['RUTGERS_PRIVATE_ROOT']).resolve()
for name in ['pis.json', 'report.json', 'lab_papers.jsonl.gz', 'students.json', 'student_papers.jsonl.gz']:
    target = P.data_w(name, 'rutgers')
    assert target.resolve().is_relative_to(private), target
    shutil.copy2(before / name, target)
PY
"$CS_ATLAS_PY" -u "$recipe/merge_all_years.py"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" rutgers --force
"$CS_ATLAS_PY" -u "$recipe/verify_trial.py"
"$CS_ATLAS_PY" -u "$recipe/takeover_inventory.py"
