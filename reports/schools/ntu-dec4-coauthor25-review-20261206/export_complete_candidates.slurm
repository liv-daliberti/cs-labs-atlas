#!/bin/bash
#SBATCH --job-name=ntu25-independent
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/stage5-ntu-dec4-coauthor25-independent-20261206/export-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SCRATCH/stage5-ntu-dec4-coauthor25-independent-20261206/export_complete_candidates.py"
