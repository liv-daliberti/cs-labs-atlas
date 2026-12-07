#!/bin/bash
#SBATCH --job-name=ucr-canonical-paper-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
export CS_ATLAS_CODE="${UCR_CANONICAL_CODE:?}"
unset CS_ATLAS_HIERARCHY CS_ATLAS_SCHOOLS_TREE CS_ATLAS_LISTINGS
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/ucr-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/ucr-20261207"
export UCR_CANONICAL=1
"$CS_ATLAS_PY" -u "$recipe/prepare_canonical.py"
"$CS_ATLAS_PY" -u "$recipe/seed_pi_works.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" ucr --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" ucr --json "$UCR_REPORT/canonical-validation.json"
"$CS_ATLAS_SNAPSHOT/bin/atlas" paper-code status ucr --write
"$CS_ATLAS_PY" -u "$recipe/export_report.py"
"$CS_ATLAS_PY" -u "$recipe/refresh_table.py"
