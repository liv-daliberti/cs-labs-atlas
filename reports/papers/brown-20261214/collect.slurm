#!/bin/bash
#SBATCH --job-name=brown-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=3
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/brown-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${BROWN_REPORT:?}" "${BROWN_PRIVATE_ROOT:?}" "${BROWN_WORKTREE:?}"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/brown-20261214"
mkdir -p "$BROWN_REPORT"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" brown --out "$BROWN_PRIVATE_ROOT" --worktree "$BROWN_WORKTREE" --private
export CS_ATLAS_CODE="$BROWN_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$BROWN_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$BROWN_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$BROWN_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/prepare.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/homepage_links_school.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_persons.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_pages.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" brown --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/oa_identity_candidates.py" brown
"$CS_ATLAS_PY" -u "$recipe/measure.py"
