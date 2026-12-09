#!/bin/bash
#SBATCH --job-name=ntu-identity-frame
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --no-requeue
#SBATCH --output=ntu-identity-frame-%j.out
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?}/paths.sh"
. "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u -c 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");runpy.run_path(sys.argv[2],run_name="__main__")' "$CS_ATLAS_TOOLS/school_web.py" "$CS_ATLAS_TOOLS/../reports/schools/ntu-stage5-finish-20261208/prepare_identity_frame.py"
