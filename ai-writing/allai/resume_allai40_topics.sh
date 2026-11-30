#!/bin/bash
# Resume run_allai40.sh from the BERTopic step (2026-11-30: the 59-minute topic fits timed out on 290k abstracts; the detector needed the stale-rewrite
# fix). Same stages and settings as run_allai40.sh steps 4 and 7-10; topics get 8 h, 32 CPUs, 128 GB.   resume_allai40_topics.sh   (env as run_allai40.sh)
set -euo pipefail
cd "$(dirname "$0")/../.."
LOGS=${ALLAI40_LOGS:?log dir}; OUT=${ALLAI40_OUT:?site data dir}
MODELS="specter2_proximity specter2_base scincl qwen3_0p6b gte_qwen2_1p5b bge_m3 nomic_v15"
sb() { sbatch --parsable --export=ALL "$@"; }
dt=$(sb --export=ALL,STYLE=polish --output=$LOGS/allai-det-%j.out ai-writing/allai/detect.slurm)
tp=""; for m in specter2_proximity qwen3_0p6b; do tp="$tp:$(sb --time=08:00:00 --cpus-per-task=32 --mem=128G --output=$LOGS/emb-an-%j.out ai-writing/embeddings/analyze.slurm bertopic $m)"; done
an=""; for m in $MODELS; do
  parts=""; for k in 0 1 2 3 4 5 6 7 8 9; do t=00:59:00; [ $k = 0 ] && t=04:00:00
    parts="$parts:$(ALLAI_PART=$k ALLAI_BOOT=${ALLAI_BOOT:-20} sb --time=$t --dependency=afterok${tp} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm geom $m polish)"; done
  an="$an:$(sb --dependency=afterok${parts} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm combine $m polish)"
  an="$an:$(sb --time=04:00:00 --dependency=afterok${tp} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm novelty $m polish)"
done
pr=$(sb --dependency=afterok:$dt --export=ALL,STYLE=polish --output=$LOGS/allai-pres-%j.out ai-writing/allai/preserve_report.slurm)
sd=$(sb --dependency=afterok${an}:$pr --output=$LOGS/allai-run-%j.out ai-writing/allai/run.slurm site_data.py build --out "$OUT")
echo "{\"detect\": $dt, \"topics\": \"${tp#:}\", \"analyze\": \"${an#:}\", \"preserve\": $pr, \"site_data\": $sd}"
