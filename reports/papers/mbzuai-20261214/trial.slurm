#!/bin/bash
#SBATCH --job-name=mbzuai-native-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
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
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/install_trial.py"
if [[ "${MBZUAI_REUSE_DBLP_IDS:-1}" != 1 ]]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" mbzuai
fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" mbzuai --force
if [[ "${MBZUAI_FETCH_AUTHOR_WORKS:-0}" == 1 ]]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/query_authors.py"
else
  "$CS_ATLAS_PY" -u -I "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works mbzuai --from-snapshot
fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" mbzuai --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/measure_trial.py"
