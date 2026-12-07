#!/bin/bash
#SBATCH --job-name=sjtu-owned-ingress
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=48G
#SBATCH --time=00:59:00
#SBATCH --array=0
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/sjtu-owned-ingress-1207/native-%A_%a.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
export TMPDIR=/dev/shm
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
export FIRST40_BATCH_DIR="$CS_ATLAS_SCRATCH/first40-stage05-20261203/sjtu-owned-ingress-1207"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/../reports/schools/owned-work-ingress-20261206/native_sjtu.py"
