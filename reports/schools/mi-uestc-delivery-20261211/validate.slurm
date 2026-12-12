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
# The routing audit enumerates tracked paths. Give the immutable archive its
# own index and read-only access to existing objects, never the writer's index.
git init --quiet "$CS_ATLAS_SNAPSHOT"
shared_git_dir=$(git -C "$SNAPSHOT_REPO" rev-parse --git-common-dir)
printf '%s\n' "$shared_git_dir/objects" > "$CS_ATLAS_SNAPSHOT/.git/objects/info/alternates"
git -C "$CS_ATLAS_SNAPSHOT" read-tree "$CS_ATLAS_SNAPSHOT_COMMIT"
git -C "$CS_ATLAS_SNAPSHOT" update-ref HEAD "$CS_ATLAS_SNAPSHOT_COMMIT"
cd "$CS_ATLAS_TOOLS/.."
bin/atlas test
bin/atlas lint
bin/atlas charters
bin/atlas vendor check
printf 'VALIDATION_PASS %s\n' "$CS_ATLAS_SNAPSHOT_COMMIT"
