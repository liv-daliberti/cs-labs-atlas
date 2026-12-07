#!/bin/bash
#SBATCH --job-name=usc-final-reviewed-originals
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=24G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/usc-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/usc-20261207"
"$CS_ATLAS_PY" -u "$recipe/bibliography.py"
"$CS_ATLAS_PY" -u "$recipe/apply_identity_inputs.py"
"$CS_ATLAS_PY" -u "$recipe/reconcile_api.py"
