#!/bin/bash
#SBATCH --job-name=whu-finite-diagnostic
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:25:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/whu-stage5-source-20261207/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I "$CS_ATLAS_TOOLS/../reports/schools/whu-stage5-source-proposals-20261207/diagnose_retained_zero_cases.py"
