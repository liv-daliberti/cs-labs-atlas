#!/bin/bash
#SBATCH --job-name=snu-bibliography-sources
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/snu-papers-20261209/collect-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/snu-papers-20261209"
export CS_ATLAS_CODE="$TASKROOT/private-snu"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/homepage_links_school.py" snu > "$TASKROOT/homepage-links.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_ids_school.py" snu > "$TASKROOT/dblp-ids.log" 2>&1
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/snu-20261209/source_guard.py"
DBLP_HP_OUT="$TASKROOT/dblp-snu-homepages.json.gz" "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_school_homepages.py" snu.ac.kr > "$TASKROOT/dblp-homepages.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_persons.py" snu > "$TASKROOT/dblp-persons.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_pages.py" snu > "$TASKROOT/dblp-pages.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" snu > "$TASKROOT/census.log" 2>&1
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/oa_identity_candidates.py" snu > "$TASKROOT/oa-proposals.log" 2>&1
printf 'Source collection complete; proposals need review before native integration.\n'
