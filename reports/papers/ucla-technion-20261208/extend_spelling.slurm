#!/bin/bash
#SBATCH --job-name=ucla-spelling-bibliography
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:25:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/spelling-bibliography-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
export CS_ATLAS_CODE="$TASKROOT/private-ucla"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208/collect_after_spelling.py" ucla
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_dump_pages.py" ucla
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208/preflight.py" ucla
