#!/bin/bash
#SBATCH --job-name=whu-earliest-profiles
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:45:00
set -euo pipefail
export WAYBACK_LOW=1
. /n/fs/resemble/homogenizing-science/worktrees/whu-stage5-source-20261207/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/whu-stage5-close-20261208/fetch_earliest_profiles.py"
