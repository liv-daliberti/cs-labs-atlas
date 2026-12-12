#!/bin/bash
#SBATCH --job-name=washu-private-repair
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/og40-gap-source-20261211/washu/prepare-%j.log
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:-${SLURM_SUBMIT_DIR:?Submit from the committed worktree}}/paths.sh"
task_dir="$CS_ATLAS_SCRATCH/og40-gap-source-20261211/washu"
export TMPDIR="$task_dir/tmp-$SLURM_JOB_ID"
mkdir "$TMPDIR"
export SNAPSHOT_DIR="$task_dir/job-code-$SLURM_JOB_ID"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_SNAPSHOT/reports/schools/washu-stage4-close-20261211/prepare_private.py" "$@"
