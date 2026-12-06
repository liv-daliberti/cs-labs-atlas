#!/bin/bash
#SBATCH --job-name=tau-final-late-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:10:00
set -euo pipefail
export CS_ATLAS_CODE="${TAU_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$TAU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TAU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TAU_PRIVATE_ROOT/listings"
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/merge_all_years.py"
