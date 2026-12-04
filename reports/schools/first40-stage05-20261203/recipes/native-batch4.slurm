#!/bin/bash
#SBATCH --job-name=first40-repair-batch4
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:55:00
#SBATCH --array=0-1%2
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/repair-batch4/native-%A_%a.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
export CS_ATLAS_SNAPSHOT_COMMIT=941e06014e34b8f7217286ea88945266d5047655
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SCRATCH/first40-stage05-20261203/repair-batch4/native.py"
