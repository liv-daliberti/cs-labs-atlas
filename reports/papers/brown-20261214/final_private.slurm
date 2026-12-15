#!/bin/bash
#SBATCH --job-name=brown-final-private
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=3
#SBATCH --mem=40G
#SBATCH --time=00:45:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/brown-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${BROWN_REPORT:?}" "${BROWN_PRIVATE_ROOT:?}"
export SQLITE_TMPDIR="$BROWN_REPORT/sqlite-temp-${SLURM_JOB_ID}"
mkdir -p "$SQLITE_TMPDIR"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/brown-20261214"
export CS_ATLAS_CODE="$BROWN_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$BROWN_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$BROWN_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$BROWN_PRIVATE_ROOT/listings"
export BROWN_MEASUREMENT_NAME=final-private-summary.json
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" brown
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" brown --force
"$CS_ATLAS_PY" -u "$recipe/measure.py"
"$CS_ATLAS_PY" -u "$recipe/export.py"
