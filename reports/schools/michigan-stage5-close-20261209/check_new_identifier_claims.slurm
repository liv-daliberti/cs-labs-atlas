#!/bin/bash
#SBATCH --job-name=michigan-new-claims
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:45:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/michigan-stage5-close-20261209/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/mechanical-checks/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py" "$@"
