#!/bin/bash
#SBATCH --job-name=northwestern-primary
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${NORTHWESTERN_REPORT:?}"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261206/primary_sources.py" "$NORTHWESTERN_REPORT/primary_sources.py"
"$CS_ATLAS_PY" -u "$NORTHWESTERN_REPORT/primary_sources.py"
