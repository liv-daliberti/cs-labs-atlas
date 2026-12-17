#!/bin/bash
#SBATCH --job-name=yale-final-private-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=02:00:00
set -euo pipefail
export TMPDIR="/dev/shm/yale-code-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${YALE_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
yale_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('yale', 'tmp'))")
export TMPDIR="$yale_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
export YALE_IDENTITY_REVIEW_FILE=additional-identity-review-draft.json
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/yale-20261216/apply_reviewed_identities.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/yale-20261216/apply_reviewed_merges.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/yale-20261216/apply_reviewed_periods.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" yale --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/yale-20261216/all_author_profiles.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/paper_code.py" status yale --write > "$YALE_RUN_DIR/code-status.json"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" yale --json "$YALE_RUN_DIR/validation.json"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/yale-20261216/coverage_report.py"
