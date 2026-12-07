#!/bin/bash
#SBATCH --job-name=pku-fuqing-frozen-scan
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:20:00
#SBATCH --exclude=node302,node014
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/worktrees/pku-stage5-20261206
export SNAPSHOT_REPO
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u -c 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="atlas_school_web_bootstrap");runpy.run_path(sys.argv[2],run_name="__main__")' "$CS_ATLAS_TOOLS/school_web.py" "$(dirname "$CS_ATLAS_TOOLS")/reports/schools/pku-stage5-20261206/scan_fuqing_frozen.py"
