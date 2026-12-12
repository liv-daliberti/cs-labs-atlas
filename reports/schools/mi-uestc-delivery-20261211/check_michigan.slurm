#!/bin/bash
#SBATCH --job-name=mi-dblp-fullcheck
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/mechanical-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:45:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
checker="$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py"
candidate="${1:-$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/native-32831443}"
native_commit=$({ "$CS_ATLAS_PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["code_commit"])' "$candidate/input-seal.json"; })
native_tools_root="$CS_ATLAS_SNAPSHOT/native-producer"
mkdir "$native_tools_root"
git -C "$SNAPSHOT_REPO" archive "$native_commit" | tar -x -C "$native_tools_root"
export CS_ATLAS_TOOLS="$native_tools_root/tools"
export CS_ATLAS_SCHOOL_CONFIGS="$native_tools_root/schools"
"$CS_ATLAS_PY" -I -u "$checker" --candidate "$candidate" --run-label "dblp-${SLURM_JOB_ID}"
