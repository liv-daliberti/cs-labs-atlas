#!/bin/bash
#SBATCH --job-name=ucsb-reviewed-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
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
run() { "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/$@"; }
run oa_identity_school.py ucsb
run census_build.py ucsb
run pi_hierarchy.py ucsb --force
run pi_fulltext_affiliation.py works ucsb --from-snapshot
run pi_fulltext_affiliation.py works ucsb --snapshot-cutoff 2026-10-14 --source-cache "$UCSB_RUN_DIR/author-works-sources.sqlite"
run pi_hierarchy.py ucsb --force
run stage_gate.py ucsb 5 --json > "$UCSB_RUN_DIR/stage5-after.json" || test "$?" = 1
run stage_gate.py ucsb catalogue --json > "$UCSB_RUN_DIR/catalogue-after.json" || test "$?" = 1
echo 'Stable UCSB reviewed-paper rebuild finished.'
