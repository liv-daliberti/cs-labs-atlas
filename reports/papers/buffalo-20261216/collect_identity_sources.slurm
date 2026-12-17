#!/bin/bash
#SBATCH --job-name=buffalo-identity-sources
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:30:00
set -euo pipefail
export TMPDIR="/dev/shm/buffalo-identity-${SLURM_JOB_ID:?}"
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
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/buffalo-20261216/collect_identity_sources.py"
