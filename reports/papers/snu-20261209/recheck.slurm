#!/bin/bash
#SBATCH --job-name=snu-verified-reuse
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:45:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/snu-papers-20261209/recheck-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/snu-papers-20261209"
export CS_ATLAS_CODE="$TASKROOT/private-snu"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -m pytest -q "$CS_ATLAS_SNAPSHOT/reports/papers/snu-20261209/test_preservation.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" snu
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" snu --json "$TASKROOT/native-validation.json"
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/snu-20261209/verify_native.py"
