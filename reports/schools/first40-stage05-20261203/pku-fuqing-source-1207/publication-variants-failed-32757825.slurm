#!/bin/bash
#SBATCH --job-name=pku-fuqing-variants
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/pku-fuqing-variants-1207/publication-variants-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
export TMPDIR=/dev/shm
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/first40-stage05-20261203/pku-fuqing-variants-1207/discover_publication_variants.py"
