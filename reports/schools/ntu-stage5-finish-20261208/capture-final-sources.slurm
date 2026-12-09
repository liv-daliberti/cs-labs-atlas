#!/bin/bash
#SBATCH --job-name=ntu-stage5-five-sources
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ntu-stage5-finish-20261208/source-%j.out
set -euo pipefail
export CS_ATLAS_CODE=/n/fs/resemble/homogenizing-science/code
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u -c 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");sys.argv=sys.argv[2:];runpy.run_path(sys.argv[0],run_name="__main__")' "$CS_ATLAS_TOOLS/school_web.py" "$CS_ATLAS_TOOLS/../reports/schools/ntu-stage5-finish-20261208/capture_final_sources.py"
