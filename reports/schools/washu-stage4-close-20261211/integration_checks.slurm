#!/bin/bash
#SBATCH --job-name=washu-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:50:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/og40-gap-source-20261211/washu/integration-%j.log
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:-${SLURM_SUBMIT_DIR:?Submit from the committed worktree}}/paths.sh"
task_tmp_base="${SLURM_TMPDIR:-/tmp}"
task_tmp_free=$(df --output=avail -k "$task_tmp_base" | tail -1 | tr -d ' ')
if [ "$task_tmp_free" -lt 4000000 ]; then task_tmp_base=/dev/shm; fi
export TMPDIR="$task_tmp_base/washu-integration-$SLURM_JOB_ID"
echo "integration temporary files: $TMPDIR"
mkdir "$TMPDIR"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_SNAPSHOT/reports/schools/washu-stage4-close-20261211/integration_checks.py"
