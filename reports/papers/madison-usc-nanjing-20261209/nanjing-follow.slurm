#!/bin/bash
#SBATCH --job-name=nanjing-reviewed-follow-sources
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/nanjing-papers-under20-20261209/follow-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
ROOT="$CS_ATLAS_SCRATCH/nanjing-papers-under20-20261209"
export CS_ATLAS_CODE="$ROOT/private-nju"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
RECIPE="$CS_ATLAS_SNAPSHOT/reports/papers/madison-usc-nanjing-20261209"
"$CS_ATLAS_PY" "$RECIPE/repair_controls.py" nju --snapshot "$CS_ATLAS_SNAPSHOT" --worktree "$SNAPSHOT_REPO"
"$CS_ATLAS_PY" -I -u "$RECIPE/nanjing_follow.py" capture
"$CS_ATLAS_PY" -I -u "$RECIPE/nanjing_sources.py" inventory
