#!/bin/bash
#SBATCH --job-name=tamu-paper-inventory
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=02:00:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${TAMU_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
tamu_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('tamu', 'tmp'))")
export TMPDIR="$tamu_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
checkpoint="${TAMU_RUN_DIR:?}/checkpoints/$CS_ATLAS_SNAPSHOT_COMMIT"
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
phase census-initial census_build.py tamu
phase homes home_departments_school.py tamu
phase dblp-identities dblp_ids_school.py tamu
phase census-identities census_build.py tamu
phase dblp-bibliographies dblp_dump_persons.py tamu
phase dblp-page-ranges dblp_dump_pages.py tamu
phase native-build pi_hierarchy.py tamu --force
phase author-bibliographies pi_fulltext_affiliation.py works tamu --from-snapshot
phase native-with-author-works pi_hierarchy.py tamu --force
phase identity-proposals oa_identity_candidates.py tamu
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" tamu 5 --json > "$TAMU_RUN_DIR/stage5-after.json" || test "$?" = 1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" tamu catalogue --json > "$TAMU_RUN_DIR/catalogue-after.json" || test "$?" = 1
echo 'TAMU cached publication inventory finished; identity proposals still require review.'
