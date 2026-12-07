#!/bin/bash
#SBATCH --job-name=cv50-primary
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
set -euo pipefail
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
for rank in 2 12 19 21 24 30 33 39 42 44 50; do
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" primary --rank "$rank"
done
