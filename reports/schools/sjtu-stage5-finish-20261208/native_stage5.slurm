#!/bin/bash
#SBATCH --job-name=sjtu-stage5-native
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/sjtu-stage5-finish-1208/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/sjtu-stage5-finish-20261208/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/sjtu-stage5-finish-20261208/native_stage5.py"
