#!/bin/bash
#SBATCH --job-name=whu-zhang-primary
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:45:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/whu-stage5-source-20261207/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/whu-stage5-close-20261208/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/whu-stage5-close-20261208/fetch_zhang_publisher.py"
