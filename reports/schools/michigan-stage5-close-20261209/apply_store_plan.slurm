#!/bin/bash
#SBATCH --job-name=michigan-private-store
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:-${SLURM_SUBMIT_DIR:?Submit from the committed worktree}}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209/apply_store_plan.py" "$@"
