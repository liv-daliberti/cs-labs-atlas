#!/bin/bash
#SBATCH --job-name=tuwien-qualified-native
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${TU_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$TU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TU_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" tuwien --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" tuwien 4
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" tuwien --reviewed
