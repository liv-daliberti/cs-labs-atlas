#!/bin/bash
# Launch the x5 summary lanes that have no live job (name x5-sum<L>). SUM_LANES=8 sum_x5_submit.sh [lane ...]
set -euo pipefail
cd "$(dirname "$0")"
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/summaries14b-20261123
N=${SUM_LANES:-8}; rm -f $W/STOP-x5
live=$(squeue -u "$USER" -h -o "%j" | grep -oE '^x5-sum[0-9]+' | sed 's/x5-sum//' || true)
for l in ${@:-$(seq 0 $((N - 1)))}; do
  grep -qx "$l" <<<"$live" && { echo "lane $l live"; continue; }
  j=$(sbatch --parsable --partition=${SUM_PART:-all} --account=${SUM_ACCT:-mltheory} --time=${SUM_TIME:-00:59:00} --job-name=x5-sum$l \
      --export=ALL,SUM_LANE=$l,SUM_LANES=$N,SUM_GEN=0 sum_x5.slurm)
  echo "lane $l -> $j"
done
