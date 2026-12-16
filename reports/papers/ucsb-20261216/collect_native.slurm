#!/bin/bash
#SBATCH --job-name=ucsb-paper-inventory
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
checkpoint="${UCSB_RUN_DIR:?}/checkpoints/$CS_ATLAS_SNAPSHOT_COMMIT"
mkdir -p "$checkpoint"
phase() {
    local name=$1
    shift
    if [ -f "$checkpoint/$name.done" ]; then
        echo "Retaining completed phase: $name"
        return
    fi
    echo "Starting phase: $name"
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/$@"
    date -u +%FT%TZ > "$checkpoint/$name.done"
}
phase census-initial census_build.py ucsb
phase homes home_departments_school.py ucsb
phase dblp-identities dblp_ids_school.py ucsb
phase census-identities census_build.py ucsb
phase dblp-bibliographies dblp_dump_persons.py ucsb
phase dblp-page-ranges dblp_dump_pages.py ucsb
phase native-build pi_hierarchy.py ucsb --force
phase author-bibliographies pi_fulltext_affiliation.py works ucsb --from-snapshot
phase native-with-author-works pi_hierarchy.py ucsb --force
phase identity-proposals oa_identity_candidates.py ucsb
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" ucsb 5 --json > "$UCSB_RUN_DIR/stage5-after.json" || test "$?" = 1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" ucsb catalogue --json > "$UCSB_RUN_DIR/catalogue-after.json" || test "$?" = 1
echo 'UCSB cached publication inventory finished; identity proposals still require review.'
