#!/bin/bash
# The All-AI page over the 40 schools (owner 2026-11-30), after the rewrite lanes: one dependency chain, submitted from the code root of the branch.
#   run_allai40.sh <job ids the chain waits for, colon-joined>      (env: CS_ATLAS_EMBEDDINGS, CS_ATLAS_AI_SCHOOLS=all, SNAPSHOT_REPO, CS_ATLAS_SNAPSHOT_COMMIT)
# 1 one more rewrite task per shard (redoes rewrites whose source abstract changed)   2 merge the shards   3 build_texts (preservation filter)
# 4 v1 detector on the rewrites   5 embed the rewrites, 7 models   6 merge those stores   7 BERTopic on the originals (2 models)
# 8 geometry (bootstrap in parts) and novelty per model   9 preservation report   10 the page's JSON (site_data.py) into $ALLAI40_OUT
set -euo pipefail
cd "$(dirname "$0")/../.."
AFTER=${1:?job ids}; LOGS=${ALLAI40_LOGS:?log dir}; OUT=${ALLAI40_OUT:?site data dir}
MODELS="specter2_proximity specter2_base scincl qwen3_0p6b gte_qwen2_1p5b bge_m3 nomic_v15"
sb() { sbatch --parsable --export=ALL "$@"; }
fix=""; for s in 0 1 2 3 4 5; do fix="$fix:$(sb --dependency=afterany:$AFTER --export=ALL,STYLE=polish,OF=6,SHARD=$s --output=$LOGS/rw40-%j.out ai-writing/allai/rewrite40.slurm)"; done
mg=$(sb --dependency=afterany${fix} --output=$LOGS/allai-run-%j.out ai-writing/allai/run.slurm rewrite.py merge --style polish)
bt=$(sb --dependency=afterok:$mg --output=$LOGS/allai-run-%j.out ai-writing/allai/run.slurm build_texts.py build --style polish)
dt=$(sb --dependency=afterok:$bt --export=ALL,STYLE=polish --output=$LOGS/allai-det-%j.out ai-writing/allai/detect.slurm)
emb=""; for m in $MODELS; do prev=$bt; for r in 1 2 3; do prev=$(sb --dependency=afterany:$prev --export=ALL,MODEL=$m,STYLE=polish,OF=1,SHARD=0 --output=$LOGS/allai-emb-%j.out ai-writing/allai/embed.slurm); done; emb="$emb:$prev"; done
em=$(sb --dependency=afterany${emb} --mem=64G --output=$LOGS/allai-merge-%j.out ai-writing/allai/merge.slurm polish $MODELS)
tp=""; for m in specter2_proximity qwen3_0p6b; do tp="$tp:$(sb --dependency=afterok:$em --output=$LOGS/emb-an-%j.out ai-writing/embeddings/analyze.slurm bertopic $m)"; done
an=""; for m in $MODELS; do
  # 40 schools: ~4x the school cells of the nine-school run, so 10 parts of 20 replicates (200); part 0 also does the point estimates and lab tables
  parts=""; for k in 0 1 2 3 4 5 6 7 8 9; do t=00:59:00; [ $k = 0 ] && t=04:00:00
    parts="$parts:$(ALLAI_PART=$k ALLAI_BOOT=${ALLAI_BOOT:-20} sb --time=$t --dependency=afterok${tp} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm geom $m polish)"; done
  an="$an:$(sb --dependency=afterok${parts} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm combine $m polish)"
  an="$an:$(sb --time=04:00:00 --dependency=afterok${tp} --output=$LOGS/allai-an-%j.out ai-writing/allai/analyze.slurm novelty $m polish)"
done
pr=$(sb --dependency=afterok:$dt:$em --export=ALL,STYLE=polish --output=$LOGS/allai-pres-%j.out ai-writing/allai/preserve_report.slurm)
sd=$(sb --dependency=afterok${an}:$pr --output=$LOGS/allai-run-%j.out ai-writing/allai/run.slurm site_data.py build --out "$OUT")
echo "{\"fix\": \"${fix#:}\", \"merge\": $mg, \"build_texts\": $bt, \"detect\": $dt, \"embed_last\": \"${emb#:}\", \"emb_merge\": $em, \"topics\": \"${tp#:}\", \"analyze\": \"${an#:}\", \"preserve\": $pr, \"site_data\": $sd}"
