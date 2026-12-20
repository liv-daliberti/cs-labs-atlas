#!/bin/bash
#SBATCH --job-name=epfl-s06-native
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${EPFL_CANDIDATE_ROOT:?private candidate root required}"
: "${EPFL_VERIFY_RUN:?private run directory required}"
: "${SNAPSHOT_REPO:?committed worktree required}"
export CS_ATLAS_CODE="$EPFL_CANDIDATE_ROOT"
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
mkdir -p "$EPFL_VERIFY_RUN"
# Private candidate diagnostics: research release certification is separate.
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" epfl > "$EPFL_VERIFY_RUN/build.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/student_audit.py" epfl > "$EPFL_VERIFY_RUN/student-audit.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/link_diagnosis.py" epfl > "$EPFL_VERIFY_RUN/link-diagnosis.log" 2>&1
set +e
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" epfl 0 1 2 3 4 5 6 --json > "$EPFL_VERIFY_RUN/gates.log" 2>&1
stage_rc=$?
set -e
printf '%s\n' "$stage_rc" > "$EPFL_VERIFY_RUN/gates.exit"
printf '%s\n' "$CS_ATLAS_SNAPSHOT_COMMIT" > "$EPFL_VERIFY_RUN/code.commit"
printf '%s\n' done > "$EPFL_VERIFY_RUN/worker.done"
