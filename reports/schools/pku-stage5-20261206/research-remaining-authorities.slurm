#!/bin/bash
#SBATCH --job-name=pku-remaining-authorities
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --exclude=node302
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/worktrees/pku-stage5-20261206
export SNAPSHOT_REPO
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$(dirname "$CS_ATLAS_TOOLS")/reports/schools/pku-stage5-20261206/research_remaining_authorities.py"
