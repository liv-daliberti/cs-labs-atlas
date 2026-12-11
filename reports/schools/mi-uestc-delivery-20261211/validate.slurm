#!/bin/bash
#SBATCH --job-name=mi-uestc-validation
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/validation-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:50:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export TMPDIR="$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/test-tmp-${SLURM_JOB_ID}"
mkdir "$TMPDIR"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_TOOLS/.."
bin/atlas test
bin/atlas lint
bin/atlas charters
bin/atlas vendor check
printf 'VALIDATION_PASS %s\n' "$CS_ATLAS_SNAPSHOT_COMMIT"
