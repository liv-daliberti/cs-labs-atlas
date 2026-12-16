#!/bin/bash
#SBATCH --job-name=ucsb-missing-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${UCSB_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
ucsb_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('ucsb', 'tmp'))")
export TMPDIR="$ucsb_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
# Exact DOI singleton lookups are public; no API key is needed for this route.
unset OPENALEX_API_KEY
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_recover.py" ucsb --workers 4
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" ucsb --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" ucsb 5 --json > "$UCSB_RUN_DIR/stage5-after.json" || test "$?" = 1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" ucsb catalogue --json > "$UCSB_RUN_DIR/catalogue-after.json" || test "$?" = 1
echo 'UCSB missing-paper search and rebuild finished.'
