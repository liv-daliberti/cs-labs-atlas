#!/bin/bash
#SBATCH --job-name=rutgers-takeover-checks
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:50:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/rutgers-check-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
cd "${RUTGERS_WORKTREE:?}"
test "$(git rev-parse HEAD)" = "$CS_ATLAS_SNAPSHOT_COMMIT"
export CS_ATLAS_TOOLS="$RUTGERS_WORKTREE/tools"
export CS_ATLAS_VENDOR="$RUTGERS_WORKTREE/vendor"
export CS_ATLAS_SCHOOL_CONFIGS="$RUTGERS_WORKTREE/schools"
bin/atlas test
bin/atlas lint
bin/atlas charters
test "$(git rev-parse HEAD)" = "$CS_ATLAS_SNAPSHOT_COMMIT"
echo "Rutgers complete repository checks passed at $CS_ATLAS_SNAPSHOT_COMMIT"
