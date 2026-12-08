#!/bin/bash
#SBATCH --job-name=technion-preserve-native-frame
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:05:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/technion-preserve-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
export CS_ATLAS_CODE="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208/private-technion"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208/archive_technion_frame.py"
