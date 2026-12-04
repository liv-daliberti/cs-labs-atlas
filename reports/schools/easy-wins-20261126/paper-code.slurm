#!/bin/bash
#SBATCH --job-name=paper-code-inventory
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
# Submit with atlas submit [--from-worktree] reports/schools/easy-wins-20261126/paper-code.slurm
source "${CS_ATLAS_CODE:?}/paths.sh"
source "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_CODE"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/paper_code.py" status all --write
