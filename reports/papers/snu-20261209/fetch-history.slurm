#!/bin/bash
#SBATCH --job-name=snu-appointment-sources
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:35:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/snu-papers-20261209/history-%j.log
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
RESULT=0
timeout --kill-after=30s 20m "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/periods_school.py" fetch snu --all --live-only > "$TASKROOT/appointment-fetch.log" 2>&1 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
printf 'Appointment-source capture checkpoint retained; no period accepted automatically.\n'
