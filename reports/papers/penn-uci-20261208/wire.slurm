#!/bin/bash
#SBATCH --job-name=penn-uci-native-identities
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=00:25:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/penn-uci-papers-20261208/wire-%A_%a.log
set -euo pipefail
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/penn-uci-papers-20261208"
SCHOOLS=(upenn uci)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
export CS_ATLAS_CODE="$TASKROOT/private-$SCHOOL"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/penn-uci-20261208/wire_identity.py" "$SCHOOL"
