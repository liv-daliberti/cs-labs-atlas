#!/bin/bash
#SBATCH --job-name=penn-uci-bibliographies
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/penn-uci-papers-20261208/collect-%A_%a.log
set -euo pipefail
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/penn-uci-papers-20261208"
SCHOOLS=(upenn uci)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
export CS_ATLAS_CODE="$TASKROOT/private-$SCHOOL"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
REPORT="$CS_ATLAS_SNAPSHOT/reports/papers/penn-uci-20261208"
echo "START $SCHOOL $(date -u +%FT%TZ)"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/homepage_links_school.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-homepage-links.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-dblp-ids.log" 2>&1
"$CS_ATLAS_PY" "$REPORT/preserve_prior.py" "$SCHOOL"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_persons.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-dblp-persons.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_pages.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-dblp-pages.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-census.log" 2>&1
"$CS_ATLAS_PY" "$REPORT/preflight.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-preflight.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/oa_identity_candidates.py" "$SCHOOL" > "$TASKROOT/$SCHOOL-oa-proposals.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" "$SCHOOL" --force > "$TASKROOT/$SCHOOL-build.log" 2>&1
"$CS_ATLAS_PY" "$REPORT/audit.py" "$SCHOOL" --out "$TASKROOT/first-build"
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" "$SCHOOL" --json "$TASKROOT/first-build/$SCHOOL-validation.json"
echo "DONE $SCHOOL $(date -u +%FT%TZ); private trial, source audit remains open"
