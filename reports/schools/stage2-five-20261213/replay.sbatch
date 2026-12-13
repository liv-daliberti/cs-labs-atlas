#!/bin/bash
#SBATCH --job-name=stage2-five-replay
#SBATCH --partition=all
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --array=0-4
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/stage2-five-1213/replay-%A-%a.log
set -euo pipefail
task_repo=/n/fs/resemble/homogenizing-science/worktrees/stage2-five-1213
. "$task_repo/paths.sh"
export SNAPSHOT_REPO="$task_repo"
export TMPDIR=/dev/shm
. "$task_repo/tools/job_code_snapshot.sh"
task_schools=(pku usc stonybrook northwestern mbzuai)
task_school=${task_schools[$SLURM_ARRAY_TASK_ID]}
task_overlay="$CS_ATLAS_SCRATCH/stage2-five-1213/$task_school/overlay"
export CS_ATLAS_CODE="$task_overlay"
export CS_ATLAS_HIERARCHY="$task_overlay/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$task_overlay/school-data"
export CS_ATLAS_SCHOOL_CONFIGS="$CS_ATLAS_SCRATCH/stage2-five-1213/$task_school"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/../reports/schools/stage2-five-20261213/replay.py"
