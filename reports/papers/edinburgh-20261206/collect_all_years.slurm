#!/bin/bash
#SBATCH --job-name=edinburgh-all-years-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:35:00
set -euo pipefail
: "${EDINBURGH_PRIVATE_ROOT:?}"
export CS_ATLAS_CODE="$EDINBURGH_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$EDINBURGH_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$EDINBURGH_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$EDINBURGH_PRIVATE_ROOT/listings"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/collect_all_years.py"
