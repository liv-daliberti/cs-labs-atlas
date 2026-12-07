#!/bin/bash
#SBATCH --job-name=edinburgh-primary
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:35:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/collect_history.py" --retry-retained-archives
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/collect_primary.py"
