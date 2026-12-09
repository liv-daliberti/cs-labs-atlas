#!/bin/bash
#SBATCH --job-name=sjtu-stage5-native
#SBATCH --partition=cs
#SBATCH --account=allcs
#SBATCH --no-requeue
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=02:00:00
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/sjtu-stage5-finish-20261208/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/sjtu-stage5-finish-20261208/native_stage5.py"
