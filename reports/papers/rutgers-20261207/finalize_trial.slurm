#!/bin/bash
#SBATCH --job-name=rutgers-final-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
export CS_ATLAS_CODE="${RUTGERS_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$RUTGERS_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$RUTGERS_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$RUTGERS_PRIVATE_ROOT/listings"
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/rutgers-20261207"
"$CS_ATLAS_PY" -u "$recipe/review_history.py"
"$CS_ATLAS_PY" -u "$recipe/merge_all_years.py"
"$CS_ATLAS_PY" -u "$recipe/freeze_sources.py"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" rutgers --force
"$CS_ATLAS_PY" -u "$recipe/verify_trial.py"
