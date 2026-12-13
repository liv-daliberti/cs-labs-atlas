#!/bin/bash
#SBATCH --job-name=tuwien-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=02:00:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/tuwien-20261213"
: "${TU_REPORT:?}" "${TU_PRIVATE_ROOT:?}" "${TU_WORKTREE:?}"
mkdir -p "$TU_REPORT"
cp "$recipe/collect.py" "$TU_REPORT/collect.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" tuwien --out "$TU_PRIVATE_ROOT" --worktree "$TU_WORKTREE" --private
export CS_ATLAS_CODE="$TU_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$TU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TU_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/prepare.py"
"$CS_ATLAS_PY" -u "$TU_REPORT/collect.py"
"$CS_ATLAS_PY" -u "$recipe/prepare.py" --metadata
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" tuwien
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" tuwien --force
"$CS_ATLAS_PY" -u -I "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works tuwien --from-snapshot
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" tuwien --force
"$CS_ATLAS_PY" -u "$recipe/measure.py"
