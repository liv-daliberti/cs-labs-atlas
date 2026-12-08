#!/bin/bash
#SBATCH --job-name=ucla-source-name-check
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/source-name-capture-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
export CS_ATLAS_CODE="$TASKROOT/private-ucla"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
cd "$CS_ATLAS_CODE"
export N=0
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/school_web.py" ucla live 'https://samueli.ucla.edu/people/cho-jui-hsieh/'
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/school_web.py" ucla live 'https://catalog.registrar.ucla.edu/browse/Departments/ComputerScience/Faculty-Roster'
echo "DONE $(date -u +%FT%TZ); capture only, no alias or identity decision"
