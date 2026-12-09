#!/bin/bash
#SBATCH --job-name=nanjing-source-person-catalog
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:20:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/nanjing-papers-under20-20261209/catalog-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export DBLP_HP_OUT="$CS_ATLAS_SCRATCH/nanjing-papers-under20-20261209/dblp-owned-homepages.json.gz"
test ! -e "$DBLP_HP_OUT"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/dblp_school_homepages.py" nju.edu.cn
