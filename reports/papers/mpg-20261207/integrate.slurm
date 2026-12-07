#!/bin/bash
#SBATCH --job-name=mpg-paper-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=01:00:00
set -euo pipefail
export CS_ATLAS_CODE="${MPG_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$MPG_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$MPG_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$MPG_PRIVATE_ROOT/listings"
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/mpg-20261207"
"$CS_ATLAS_PY" -u "$recipe/merge_window_queries.py"
"$CS_ATLAS_PY" -u "$recipe/merge_all_years.py"
"$CS_ATLAS_PY" -u "$recipe/prepare_private.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" mpg --force
"$CS_ATLAS_PY" -u "$recipe/verify_trial.py"
