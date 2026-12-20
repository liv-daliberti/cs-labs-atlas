#!/bin/bash
#SBATCH --job-name=epfl-s06-git-checks
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:50:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${EPFL_REPO_CHECK_DATA_ROOT:?existing canonical data root required}"
: "${EPFL_REPO_CHECK_RUN:?new report directory required}"
: "${SNAPSHOT_REPO:?committed code source required}"
# GNU tac and simulated snapshot tests also need writable temporary space.
# Keep it outside the atlas-code prefix used by the extraction-fallback test.
check_temp=$(mktemp -d "/dev/shm/atlas-test-tmp-${USER}-${SLURM_JOB_ID}.XXXXXX")
export TMPDIR="$check_temp"
trap 'if declare -F snapshot_remove >/dev/null; then snapshot_remove; fi; rm -rf -- "$check_temp"' EXIT
printf 'temporary space probe\n' > "$TMPDIR/.write-probe"
rm "$TMPDIR/.write-probe"
export CS_ATLAS_CODE="$EPFL_REPO_CHECK_DATA_ROOT"
. "$SNAPSHOT_REPO/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
# Tests that enumerate tracked files need a real index. Reuse immutable Git
# objects read-only; creating this local index copies no working-tree files.
git init -q
snapshot_objects=$(git -C "$SNAPSHOT_REPO" rev-parse --path-format=absolute --git-path objects)
printf '%s\n' "$snapshot_objects" > .git/objects/info/alternates
git update-ref --no-deref HEAD "$CS_ATLAS_SNAPSHOT_COMMIT"
git read-tree "$CS_ATLAS_SNAPSHOT_COMMIT"
mkdir "$EPFL_REPO_CHECK_RUN"
printf '%s\n' "$CS_ATLAS_SNAPSHOT_COMMIT" > "$EPFL_REPO_CHECK_RUN/code.commit"
check_overall=0
for check in preflight focused test lint charters; do
    set +e
    case "$check" in
        preflight) bin/atlas closeout preflight epfl --tests > "$EPFL_REPO_CHECK_RUN/$check.log" 2>&1 ;;
        focused) bin/atlas test tests/test_build_order.py tests/test_job_code_snapshot.py tests/test_school_closeout.py tests/test_closeout_audit_refresh.py tests/test_slurm_snapshot.py tests/test_route_school_paths.py tests/test_schemas.py tests/test_visiting.py > "$EPFL_REPO_CHECK_RUN/$check.log" 2>&1 ;;
        *) bin/atlas "$check" > "$EPFL_REPO_CHECK_RUN/$check.log" 2>&1 ;;
    esac
    check_status=$?
    set -e
    printf '%s\n' "$check_status" > "$EPFL_REPO_CHECK_RUN/$check.exit"
    if [ "$check_status" -ne 0 ]; then
        check_overall=1
        if [ "$check" = preflight ] || [ "$check" = focused ]; then exit "$check_status"; fi
    fi
done
printf '%s\n' done > "$EPFL_REPO_CHECK_RUN/worker.done"
exit "$check_overall"
