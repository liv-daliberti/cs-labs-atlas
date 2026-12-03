#!/bin/bash
# X5 delta rounds: papers whose text sits in entropy32-20261123-d<N>/sections (1,116 of the 5,008 sample papers). Same as sum_x5.slurm but
# SUM_E32=20261123-d<N> SUM_DELTA=d<N> SUM_SHARDS='0 1' selects the source, the tag is x5d<N> and the id files ids-d<N>-<shard>.json. Job name x5-d<N>-<part>.
# X5 (wording-neutral whole paper): the 14B summaries (v4 + grounding, summarize.py unchanged in behaviour) for the sampled papers, tag x5.
# Lane L (0..N-1) owns shards L, L+N, ...; one engine load per job, one shared 59-minute budget; exit 75 -> the job resubmits itself.
# Halt: touch $W/STOP-x5.   Launch: sum_x5_submit.sh
#SBATCH --job-name=x5-delta
#SBATCH --gres=gpu:a6000:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/summaries14b-20261123/logs/x5-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=8
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_USE_V1=1 SUM_TP=2 SUM_CHUNK=96
export TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID} TMPDIR=/tmp/sum14b-${SLURM_JOB_ID}; mkdir -p $TMPDIR; trap 'rm -rf $TMPDIR $TRITON_CACHE_DIR' EXIT
HERE=/n/fs/resemble/homogenizing-science/worktrees/x5-wordneutral-1201/ai-writing/summaries
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/summaries14b-20261123
IDS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/wordneutral/ids-${SUM_DELTA:?}-{s}.json
export E32_ID=${SUM_E32:?}
LANE=${SUM_PART:?}; GEN=${SUM_GEN:-0}
SH=${SUM_SHARDS:?}
cd $HERE
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1)
if [ "${used:-0}" -ge 2000 ]; then echo "{\"refused_gpu\": \"$(hostname)\", \"used_mib\": $used}"; rc=3
else $CS_ATLAS_ENV_PY -u summarize.py runmany --shards $SH --ids "$IDS" --tag x5${SUM_DELTA} --budget 3100; rc=$?; fi
echo "{\"lane\": $LANE, \"gen\": $GEN, \"rc\": $rc}"
if { [ $rc = 75 ] || [ $rc = 3 ]; } && [ ! -e $W/STOP-x5 ] && [ $GEN -lt 30 ]; then
  ex=node302,node206; [ $rc = 3 ] && ex="$ex,$(hostname -s)"
  j=$(sbatch --parsable --partition=$SLURM_JOB_PARTITION --account=$SLURM_JOB_ACCOUNT --time=${SUM_TIME:-00:59:00} --exclude=$ex \
      --job-name=x5-${SUM_DELTA}-$LANE --export=ALL,SUM_GEN=$((GEN+1)) $HERE/sum_x5d.slurm)
  echo "$(date -u +%FT%TZ) x5${SUM_DELTA} part=$LANE gen=$((GEN+1)) job=$j after rc=$rc" >> $W/resubmits.log
elif [ $rc != 0 ]; then echo "$(date -u +%FT%TZ) x5${SUM_DELTA} part=$LANE gen=$GEN STOPPED rc=$rc" >> $W/resubmits.log
else echo "$(date -u +%FT%TZ) x5${SUM_DELTA} part=$LANE gen=$GEN DONE" >> $W/resubmits.log; fi
exit $rc
