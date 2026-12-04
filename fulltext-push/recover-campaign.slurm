#!/bin/bash
#SBATCH --job-name=known-fulltext-goal10k
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS:$CS_ATLAS_FULLTEXT_PUSH" PYTHONDONTWRITEBYTECODE=1
"$CS_ATLAS_PY" -u "$CS_ATLAS_FULLTEXT_PUSH/recover_campaign.py" \
    --run "$RECOVERY_CAMPAIGN_RUN" --report "$RECOVERY_CAMPAIGN_REPORT" \
    --initial-run "$RECOVERY_INITIAL_RUN" --initial-report "$RECOVERY_INITIAL_REPORT" \
    --target 10000 --limit 1000
