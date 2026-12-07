#!/bin/bash
#SBATCH --job-name=stonybrook-report-export
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
set -euo pipefail
export CS_ATLAS_CODE="${STONYBROOK_CANONICAL_CODE:?}"
unset CS_ATLAS_HIERARCHY CS_ATLAS_SCHOOLS_TREE CS_ATLAS_LISTINGS
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/stonybrook-20261207"
"$CS_ATLAS_PY" -u "$recipe/finish_integration.py"
"$CS_ATLAS_PY" -u "$recipe/update_report.py"
