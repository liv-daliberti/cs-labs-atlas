#!/bin/bash
#SBATCH --job-name=ntu-stage5-native
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=ntu-stage5-native-%j.out
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?}/paths.sh"
. "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u -c 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");sys.argv=sys.argv[2:];runpy.run_path(sys.argv[0],run_name="__main__")' "$CS_ATLAS_TOOLS/school_web.py" "$CS_ATLAS_TOOLS/../reports/schools/ntu-stage5-finish-20261208/native_run.py" "$NTU_STAGE5_PHASE"
