#!/bin/bash
#SBATCH --job-name=sjtu-owned-ingress
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/stage5-sjtu-owned3-ingress-independent-20261206/reproduce-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_SCRATCH/stage5-sjtu-owned3-ingress-independent-20261206/reproduce_ingress.py"
