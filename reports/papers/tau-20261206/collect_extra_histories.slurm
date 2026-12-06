#!/bin/bash
#SBATCH --job-name=tau-extra-history
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/collect_extra_histories.py"
