#!/bin/bash
#SBATCH --job-name=epfl-s06-git-checks
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:50:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${EPFL_REPO_CHECK_CODE:?detached committed test worktree required}"
: "${EPFL_REPO_CHECK_DATA_ROOT:?existing canonical data root required}"
: "${EPFL_REPO_CHECK_RUN:?new report directory required}"
: "${CS_ATLAS_SNAPSHOT_COMMIT:?exact code pin required}"
cd "$EPFL_REPO_CHECK_CODE"
test "$(git rev-parse HEAD)" = "$CS_ATLAS_SNAPSHOT_COMMIT"
git diff --quiet
git diff --cached --quiet
export CS_ATLAS_CODE="$EPFL_REPO_CHECK_DATA_ROOT"
export CS_ATLAS_TOOLS="$EPFL_REPO_CHECK_CODE/tools"
export CS_ATLAS_TESTS="$EPFL_REPO_CHECK_CODE/tests"
export CS_ATLAS_VENDOR="$EPFL_REPO_CHECK_CODE/vendor"
export CS_ATLAS_SCHOOL_CONFIGS="$EPFL_REPO_CHECK_CODE/schools"
. "$EPFL_REPO_CHECK_CODE/paths.sh"
mkdir "$EPFL_REPO_CHECK_RUN"
printf '%s\n' "$CS_ATLAS_SNAPSHOT_COMMIT" > "$EPFL_REPO_CHECK_RUN/code.commit"
check_overall=0
for check in test lint charters; do
    set +e
    bin/atlas "$check" > "$EPFL_REPO_CHECK_RUN/$check.log" 2>&1
    check_status=$?
    set -e
    printf '%s\n' "$check_status" > "$EPFL_REPO_CHECK_RUN/$check.exit"
    if [ "$check_status" -ne 0 ]; then check_overall=1; fi
done
printf '%s\n' done > "$EPFL_REPO_CHECK_RUN/worker.done"
exit "$check_overall"
