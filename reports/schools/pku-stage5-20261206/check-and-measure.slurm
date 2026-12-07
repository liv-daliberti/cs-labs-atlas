#!/bin/bash
#SBATCH --job-name=pku-canonical-stage5
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:35:00
set -euo pipefail
export CS_ATLAS_CODE=/n/fs/resemble/homogenizing-science/code
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export LD_LIBRARY_PATH="$CS_ATLAS_ENV/atlas/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
recipe="$CS_ATLAS_TOOLS/../reports/schools/pku-stage5-20261206"
"$CS_ATLAS_PY" -u "$recipe/check_canonical.py"
"$CS_ATLAS_PY" -u "$recipe/measure_canonical.py"
