#!/bin/bash
#SBATCH --job-name=buffalo-paper-inventory
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=02:00:00
set -euo pipefail
export TMPDIR="/dev/shm/buffalo-code-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${BUFFALO_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
buffalo_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('buffalo', 'tmp'))")
export TMPDIR="$buffalo_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
checkpoint="${BUFFALO_RUN_DIR:?}/checkpoints/$CS_ATLAS_SNAPSHOT_COMMIT"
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
phase census-initial census_build.py buffalo
# Retain frozen home and faculty-scope decisions; this task collects papers only.
phase dblp-identities dblp_ids_school.py buffalo
phase census-identities census_build.py buffalo
phase dblp-bibliographies dblp_dump_persons.py buffalo
phase dblp-page-ranges dblp_dump_pages.py buffalo
phase native-build pi_hierarchy.py buffalo --force
phase author-bibliographies pi_fulltext_affiliation.py works buffalo --from-snapshot
phase native-with-author-works pi_hierarchy.py buffalo --force
phase identity-proposals oa_identity_candidates.py buffalo
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" buffalo 5 --json > "$BUFFALO_RUN_DIR/stage5-after.json" || test "$?" = 1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" buffalo catalogue --json > "$BUFFALO_RUN_DIR/catalogue-after.json" || test "$?" = 1
echo 'BUFFALO cached publication inventory finished; identity proposals still require review.'
