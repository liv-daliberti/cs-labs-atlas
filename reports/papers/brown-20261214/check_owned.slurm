#!/bin/bash
#SBATCH --job-name=brown-owned-ids
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/brown-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${BROWN_REPORT:?}" "${BROWN_PRIVATE_ROOT:?}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/brown-20261214/check_owned.py"
