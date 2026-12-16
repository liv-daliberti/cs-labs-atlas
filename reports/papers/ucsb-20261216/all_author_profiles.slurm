#!/bin/bash
#SBATCH --job-name=ucsb-all-author-profiles
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${UCSB_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
ucsb_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('ucsb', 'tmp'))")
export TMPDIR="$ucsb_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucsb-20261216/all_author_profiles.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/paper_code.py" status ucsb --write > "$UCSB_RUN_DIR/code-status.json"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" ucsb --json "$UCSB_RUN_DIR/validation.json"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucsb-20261216/coverage_report.py"
