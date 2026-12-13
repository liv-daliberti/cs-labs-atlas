#!/bin/bash
#SBATCH --job-name=tuwien-bibliography-export
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/tuwien-20261213"
export CS_ATLAS_CODE="${TU_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$TU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TU_PRIVATE_ROOT/listings"
export TU_EXPORT_ORIGINAL_FRAME=1
"$CS_ATLAS_PY" -u "$recipe/export_bibliography.py"
