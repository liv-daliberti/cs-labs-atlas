#!/bin/bash
#SBATCH --job-name=seu-primary-bridges
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=00:15:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/seu-stage5-close-20261208/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/seu-stage5-close-20261208/root/bridge-job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/seu-stage5-close-20261208/fetch_primary_bridges.py"
