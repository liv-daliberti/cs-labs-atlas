#!/bin/bash
#SBATCH --job-name=stonybrook-finalize-sources
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=12G
#SBATCH --time=00:20:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/stonybrook-20261207"
"$CS_ATLAS_PY" -u "$recipe/merge_window_queries.py"
"$CS_ATLAS_PY" -u "$recipe/merge_all_years.py"
"$CS_ATLAS_PY" -u "$recipe/apply_peng_scope.py"
"$CS_ATLAS_PY" -u "$recipe/freeze_sources.py"
export CS_ATLAS_CODE="${STONYBROOK_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$STONYBROOK_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$STONYBROOK_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$STONYBROOK_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
