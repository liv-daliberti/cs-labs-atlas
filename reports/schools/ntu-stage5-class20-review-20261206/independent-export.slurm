#!/bin/bash
#SBATCH --job-name=ntu20-independent
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:15:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/stage5-ntu-class20-independent-20261206/candidates-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SCRATCH/stage5-ntu-class20-independent-20261206/export_candidates.py"
