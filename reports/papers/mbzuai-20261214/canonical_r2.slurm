#!/bin/bash
#SBATCH --job-name=mbzuai-repaired-canonical
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node016
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mbzuai-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export SQLITE_TMPDIR="$CS_ATLAS_SCRATCH/mbzuai-papers-20261214/sqlite-temp-${SLURM_JOB_ID:?}"
mkdir -p "$SQLITE_TMPDIR"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214"
"$CS_ATLAS_PY" -u "$recipe/install_canonical_r2.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" mbzuai --force
export MBZUAI_REPAIR_RESULT=canonical-verification
"$CS_ATLAS_PY" -u "$recipe/verify_repair.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" mbzuai 0 1 2 3 4 --record --json
"$CS_ATLAS_COLLECTOR_PY" -I -u "$CS_ATLAS_FULLTEXT_PUSH/add_works.py" mbzuai --early --no-fetch
