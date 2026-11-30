#!/bin/bash
# Daily refresh (owner 2026-11-23: pick up new full texts as the download loops fetch them).
# 1) e32.py delta: re-read the store catalogs; papers with a copy that no earlier round split form round N (WORK-dN)
# 2) sections array -> gpu array (aftercorr) -> e32.py paper + analyze.py all on the base (merges every round, re-runs every figure)
# 3) dose_site40.py rebuilds the How much AI data; 4) absfill.py: abstracts of new lab papers with no abstract score (>= 500 new)
# 5) re-submits itself for tomorrow. Stop it: touch <WORK>/REFRESH_STOP (checked before any work) or scancel the pending e32-refresh job.
#SBATCH --job-name=e32-refresh
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-20261123/logs/refresh-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1
ID=${E32_BASE:-20261123}
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-$ID
HERE="${E32_HERE:-/n/fs/resemble/homogenizing-science/code/ai-writing/entropy32}"
SITE40=${E32_SITE40:-/n/fs/resemble/homogenizing-science/code/ai-writing/diversity/site-data}   # ai_hist_schools.json for the next site release (tools/ai_release.py)
cd "$HERE"
if [ -e "$W/REFRESH_STOP" ]; then echo "REFRESH_STOP present: not running, not rescheduling"; exit 0; fi
# never stack rounds: if an earlier round's jobs are still queued or running, only reschedule
if squeue -u "$USER" -h -o "%j" | grep -qE '^e32-(sections|gpu|analyze|schools|schools-prep|schools-figs|ftrefs|ftrefs-merge)$'; then
  echo "earlier round still in the queue; skipping today"
else
  out=$($CS_ATLAS_ENV_PY -u e32.py delta --id "$ID" --min-new 200 | tee /dev/stderr | grep -E '^DELTA=')
  D=$(sed -n 's/^DELTA=\([^ ]*\).*/\1/p' <<<"$out"); N=$(sed -n 's/.*NSHARDS=\([0-9]*\).*/\1/p' <<<"$out")
  if [ -n "$D" ] && [ "$D" != none ]; then
    c=$(sbatch --parsable --array=0-$((N-1)) --export=ALL,E32_ID=$D e32_cpu.slurm)
    g=$(sbatch --parsable --array=0-$((N-1))%14 --dependency=aftercorr:$c --kill-on-invalid-dep=yes --export=ALL,E32_ID=$D e32_gpu.slurm)
    # citation years from the new papers' reference sections (same shards), then re-merge the table
    t=$(sbatch --parsable --array=0-$((N-1)) --dependency=aftercorr:$c --kill-on-invalid-dep=yes --export=ALL,E32_BASE=$ID,FTREFS_DIR=entropy32-$D e32_ftrefs.slurm)
    tm=$(sbatch --parsable --dependency=afterok:$t --kill-on-invalid-dep=yes --job-name=e32-ftrefs-merge --cpus-per-task=2 --mem=16G --time=00:20:00 \
        --output=$W/logs/ftrefs-merge-%j.out --wrap="cd $HERE && $CS_ATLAS_ENV_PY -u ftrefs.py merge --id $ID && $CS_ATLAS_ENV_PY -u ftrefs.py check --id $ID")
    a=$(sbatch --parsable --dependency=afterok:$g:$tm --kill-on-invalid-dep=yes --export=ALL,E32_ID=$ID,STAGE=all e32_analyze.slurm)
    # per-school figures after the all-schools run (prep re-selects schools with >= 1,000 papers in 2023-25 and rewrites their views)
    p=$(sbatch --parsable --dependency=afterok:$a --kill-on-invalid-dep=yes --job-name=e32-schools-prep --cpus-per-task=4 --mem=32G --time=00:30:00 \
        --output=$W/logs/schools-prep-%j.out --wrap="cd $HERE && $CS_ATLAS_ENV_PY -u schools.py prep --id $ID")
    s=$(sbatch --parsable --dependency=afterok:$p --kill-on-invalid-dep=yes --array=0-39 e32_schools.slurm)
    f=$(sbatch --parsable --dependency=afterok:$p --kill-on-invalid-dep=yes --job-name=e32-schools-figs --cpus-per-task=8 --mem=32G --time=00:30:00 \
        --output=$W/logs/schools-figs-%j.out --wrap="cd $HERE && $CS_ATLAS_ENV_PY -u schools.py cosine_fig --id $ID && $CS_ATLAS_ENV_PY -u schools.py citeage_fig --id $ID")
    # the How much AI page's every-school histograms from the merged table (owner 2026-11-30), whatever the entropy analysis did
    sbatch --parsable --dependency=afterany:$a --kill-on-invalid-dep=yes --job-name=e32-site40 --cpus-per-task=8 --mem=48G --time=00:20:00 \
        --output=$W/logs/site40-%j.out --wrap="cd $HERE/../dose && $CS_ATLAS_ENV_PY -u dose_site40.py --out $SITE40" >/dev/null
    echo "round $D: $N shards; sections $c gpu $g analyze $a schools-prep $p schools $s"
  fi
fi
# abstract fill (owner 2026-11-30: every lab paper on the How much AI page): lab papers new since the last fill that have no abstract score;
# a round streams the OpenAlex snapshot (95 chunks, ~1 min each), scores the English abstracts of >= 50 words on one A5000, then rebuilds the page data
if squeue -u "$USER" -h -o "%j" | grep -qE '^e32-absfill'; then
  echo "abstract fill still in the queue; skipping"
else
  R=$(date +%Y%m%d)
  out=$($CS_ATLAS_ENV_PY -u absfill.py need --id "$ID" --round "$R" --min-new 500 | tee /dev/stderr | grep -E '^ROUND=')
  if [ "$out" = "ROUND=$R" ]; then
    PYA="cd $HERE && $CS_ATLAS_ENV_PY -u absfill.py"
    ac=$(sbatch --parsable --array=0-94%20 --export=ALL,E32_BASE=$ID absfill_chunk.slurm)
    am=$(sbatch --parsable --dependency=afterok:$ac --kill-on-invalid-dep=yes --job-name=e32-absfill-merge --cpus-per-task=2 --mem=16G --time=00:30:00 \
        --output=$W/logs/absfill-merge-%j.out --wrap="$PYA merge --id $ID")
    ag=$(sbatch --parsable --array=0-1 --dependency=afterok:$am --kill-on-invalid-dep=yes --export=ALL,E32_BASE=$ID,ABS_NSH=2,ABS_ROUND=$R absfill_gpu.slurm)
    as=$(sbatch --parsable --dependency=afterok:$ag --kill-on-invalid-dep=yes --job-name=e32-absfill-scores --cpus-per-task=1 --mem=8G --time=00:15:00 \
        --output=$W/logs/absfill-scores-%j.out --wrap="$PYA scores --id $ID")
    sbatch --parsable --dependency=afterok:$as --kill-on-invalid-dep=yes --job-name=e32-site40 --cpus-per-task=8 --mem=48G --time=00:20:00 \
        --output=$W/logs/site40-%j.out --wrap="cd $HERE/../dose && $CS_ATLAS_ENV_PY -u dose_site40.py --out $SITE40" >/dev/null
    echo "abstract fill $R: chunks $ac merge $am gpu $ag scores $as"
  fi
fi
sbatch --begin=now+1day --export=ALL,E32_BASE=$ID "$HERE/e32_refresh.slurm" && echo "rescheduled for tomorrow"
