#!/bin/bash
#SBATCH --job-name=mbzuai-coherent-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:45:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mbzuai-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${MBZUAI_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$MBZUAI_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$MBZUAI_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$MBZUAI_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/author_websites.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/author_rendered_site.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/measure_trial.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/export_bibliography.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/freeze_audits.py"
