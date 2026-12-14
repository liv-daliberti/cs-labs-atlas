#!/bin/bash
#SBATCH --job-name=cispa-native-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/cispa-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${CISPA_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CISPA_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CISPA_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$CISPA_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/cispa-20261214/install_trial.py"
if [[ "${CISPA_REUSE_DBLP_IDS:-0}" != 1 ]]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" cispa
fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" cispa
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" cispa
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" cispa --force
if [[ "${CISPA_FETCH_AUTHOR_WORKS:-0}" == 1 ]]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/cispa-20261214/query_authors.py"
else
  "$CS_ATLAS_PY" -u -I "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works cispa --from-snapshot
fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" cispa --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/cispa-20261214/measure_trial.py"
