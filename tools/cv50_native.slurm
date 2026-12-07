#!/bin/bash
#SBATCH --job-name=cv50-native
#SBATCH --partition=all
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=03:00:00
set -euo pipefail
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" emit
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/cv50_recovery.py" native-all
