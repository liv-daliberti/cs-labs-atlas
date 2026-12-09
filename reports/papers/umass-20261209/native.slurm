#!/bin/bash
#SBATCH --job-name=umass-reviewed-native
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:45:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/umass-papers-20261209/native-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/umass-papers-20261209"
export CS_ATLAS_CODE="$TASKROOT/private-umass"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/census_build.py" umass
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" umass --force
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" umass --json "$TASKROOT/native-validation.json"
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/umass-20261209/verify_native.py"
