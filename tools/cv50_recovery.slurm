#!/bin/bash
#SBATCH --job-name=cv50-recovery
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=02:00:00
set -euo pipefail
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" index
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" analyze
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" dump
