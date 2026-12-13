#!/bin/bash
#SBATCH --job-name=tuwien-check-environment
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export TMPDIR="$CS_ATLAS_SCRATCH/tuwien-papers-20261213/test-tmp/${SLURM_JOB_ID}"
mkdir -p "$TMPDIR"
cd "${TU_WORKTREE:?}"
test "$(git rev-parse HEAD)" = "$CS_ATLAS_SNAPSHOT_COMMIT"
"$CS_ATLAS_PY" -m pytest \
  tests/test_build_order.py \
  tests/test_local_reuse_all_schools.py::test_import_rejects_metadata_only_and_unconfirmed_identity \
  tests/test_route_school_paths.py::test_live_code_has_no_hardcoded_per_school_paths \
  > "${TU_REPORT:?}/environment-tests-${SLURM_JOB_ID}.log" 2>&1
