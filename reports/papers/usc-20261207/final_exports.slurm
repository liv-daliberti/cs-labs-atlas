#!/bin/bash
#SBATCH --job-name=usc-final-linked-exports
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:30:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/usc-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/usc-20261207"
export CS_ATLAS_CODE="${USC_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$USC_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$USC_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$USC_PRIVATE_ROOT/listings"
"$CS_ATLAS_PY" -u "$recipe/owned_list_publications.py"
"$CS_ATLAS_PY" -u "$recipe/merge_bibliography.py"
"$CS_ATLAS_PY" -u "$recipe/canonicalize_bibliography.py"
"$CS_ATLAS_PY" -u "$recipe/export_report.py"
"$CS_ATLAS_PY" -u "$recipe/make_manifest.py"
