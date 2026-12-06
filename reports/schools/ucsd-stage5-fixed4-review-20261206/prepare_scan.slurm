#!/bin/bash
#SBATCH --job-name=ucsd-four-independent
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:30:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/stage5-ucsd-fixed4-independent-20261206/prepare-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_SCRATCH/stage5-ucsd-fixed4-independent-20261206/prepare_scan.py"
