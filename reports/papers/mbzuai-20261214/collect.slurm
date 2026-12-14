#!/bin/bash
#SBATCH --job-name=mbzuai-bibliography
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mbzuai-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${MBZUAI_REPORT:?}"
mkdir -p "$MBZUAI_REPORT"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/collect.py"
