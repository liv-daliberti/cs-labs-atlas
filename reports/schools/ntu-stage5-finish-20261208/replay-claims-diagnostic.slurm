#!/bin/bash
#SBATCH --job-name=ntu-source-replay
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:30:00
#SBATCH --no-requeue
#SBATCH --output=ntu-source-replay-%j.out
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?}/paths.sh"
. "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u -c 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");runpy.run_path(sys.argv[2],run_name="__main__")' "$CS_ATLAS_TOOLS/school_web.py" "$CS_ATLAS_TOOLS/../reports/schools/ntu-stage5-finish-20261208/replay_claims_diagnostic.py"
