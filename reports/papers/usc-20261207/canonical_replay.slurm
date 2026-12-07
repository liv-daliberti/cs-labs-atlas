#!/bin/bash
#SBATCH --job-name=usc-canonical-independent-replay
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=00:59:00
set -euo pipefail
export CS_ATLAS_CODE="${USC_CANONICAL_CODE:?}"
unset CS_ATLAS_HIERARCHY CS_ATLAS_SCHOOLS_TREE CS_ATLAS_LISTINGS
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/usc-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/usc-20261207"
export USC_CANONICAL_PAPERS="$($CS_ATLAS_PY -c "import atlas_paths as P;print(P.data('lab_papers.jsonl.gz','usc'))")"
export USC_CANONICAL_PI_WORKS="$($CS_ATLAS_PY -c "import atlas_paths as P;print(P.data('pi-works.sqlite','usc'))")"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" usc --out "${USC_REPLAY_ROOT:?}" --worktree "${USC_WORKTREE:?}" --private
export USC_PRIVATE_ROOT="$USC_REPLAY_ROOT"
export CS_ATLAS_CODE="$USC_REPLAY_ROOT"
export CS_ATLAS_HIERARCHY="$USC_REPLAY_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$USC_REPLAY_ROOT/school-data"
export CS_ATLAS_LISTINGS="$USC_REPLAY_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
"$CS_ATLAS_PY" - <<'PY'
import hashlib,os,shutil
from pathlib import Path
import atlas_paths as P
root=Path(os.environ['USC_REPLAY_ROOT']);source=Path(os.environ['USC_CANONICAL_PI_WORKS']);target=P.data('pi-works.sqlite','usc')
assert target.is_relative_to(root)and target.parent.resolve().is_relative_to(root)
if target.is_symlink():target.unlink()
shutil.copy2(source,P.data_w('pi-works.sqlite','usc'))
assert hashlib.sha256(source.read_bytes()).digest()==hashlib.sha256(target.read_bytes()).digest()
print('Independent replay cloned the exact canonical recovery input',flush=True)
PY
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" usc --force
"$CS_ATLAS_PY" -u "$recipe/verify_canonical_replay.py"
export CS_ATLAS_CODE="$USC_CANONICAL_CODE"
unset CS_ATLAS_HIERARCHY CS_ATLAS_SCHOOLS_TREE CS_ATLAS_LISTINGS
export USC_CANONICAL=1 USC_TRIAL_ROOT="$USC_REPLAY_ROOT"
"$CS_ATLAS_PY" -u "$recipe/export_report.py"
"$CS_ATLAS_PY" -u "$recipe/refresh_table.py"
"$CS_ATLAS_PY" -u "$recipe/make_manifest.py"
