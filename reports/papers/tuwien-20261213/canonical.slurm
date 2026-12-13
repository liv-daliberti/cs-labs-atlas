#!/bin/bash
#SBATCH --job-name=tuwien-canonical-source
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:40:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" tuwien --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" tuwien 2 3 4 --record --json
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" tuwien --reviewed
