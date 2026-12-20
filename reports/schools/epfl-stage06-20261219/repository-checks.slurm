#!/bin/bash
#SBATCH --job-name=epfl-s06-repo-checks
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:50:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?committed worktree required}"
: "${EPFL_REPO_CHECK_RUN:?new report directory required}"
export CS_ATLAS_CODE="$SNAPSHOT_REPO"
. "$SNAPSHOT_REPO/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
mkdir "$EPFL_REPO_CHECK_RUN"
printf '%s\n' "$CS_ATLAS_SNAPSHOT_COMMIT" > "$EPFL_REPO_CHECK_RUN/code.commit"
for check in test lint charters; do
    set +e
    bin/atlas "$check" > "$EPFL_REPO_CHECK_RUN/$check.log" 2>&1
    status=$?
    set -e
    printf '%s\n' "$status" > "$EPFL_REPO_CHECK_RUN/$check.exit"
done
printf '%s\n' done > "$EPFL_REPO_CHECK_RUN/worker.done"
