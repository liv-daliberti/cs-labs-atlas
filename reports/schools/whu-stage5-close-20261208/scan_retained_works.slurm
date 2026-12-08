#!/bin/bash
#SBATCH --job-name=whu-retained-works
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G
#SBATCH --time=00:20:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/whu-stage5-source-20261207/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/whu-stage5-close-20261208/scan_retained_works.py"
