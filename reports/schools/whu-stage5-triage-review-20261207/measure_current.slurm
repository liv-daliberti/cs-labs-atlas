#!/bin/bash
#SBATCH --job-name=whu-readonly-triage
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I "$CS_ATLAS_SCRATCH/stage5-whu-triage-independent-20261207/measure_current.py"
