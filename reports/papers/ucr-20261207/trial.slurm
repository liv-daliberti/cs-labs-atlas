#!/bin/bash
#SBATCH --job-name=ucr-private-paper-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/ucr-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/ucr-20261207"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" ucr --out "${UCR_PRIVATE_ROOT:?}" --worktree "${UCR_WORKTREE:?}" --private
export CS_ATLAS_CODE="$UCR_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$UCR_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$UCR_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$UCR_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
"$CS_ATLAS_PY" -u "$recipe/seed_pi_works.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" ucr --force
"$CS_ATLAS_PY" -u "$recipe/verify_trial.py"
