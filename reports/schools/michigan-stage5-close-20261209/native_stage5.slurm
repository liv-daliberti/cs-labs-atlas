#!/bin/bash
#SBATCH --job-name=michigan-stage5-native
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=20G
#SBATCH --time=00:59:00
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:-${SLURM_SUBMIT_DIR:?Submit from the committed worktree}}/paths.sh"
export TMPDIR="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/native-tmp-${SLURM_JOB_ID}"
mkdir "$TMPDIR"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
# Mechanical claim verification reopens producer paths; retain this exact snapshot.
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209/native_stage5.py" "$@"
