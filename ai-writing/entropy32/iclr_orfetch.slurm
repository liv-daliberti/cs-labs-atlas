#!/bin/bash
# X10 ICLR OpenReview collection (D-0097 extends D-0047). One self-requeueing job: list (once) -> prep job (attribution, abstracts, links, plan) -> pilot -> one fetch chunk per job.
# >= 10 s between requests (shared lock). A stop-for-the-day (429/401/403/challenge) exits 76 and the job re-queues for the next UTC day. Stop: touch $W/STOP (or scancel).
#SBATCH --job-name=iclr-orfetch
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201/logs/orfetch-%j.out
set -uo pipefail
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
# code: the commit pinned in $W/CODE_COMMIT (commit on branch agent/x10-orfetch-1201, read from the main checkout's object store), extracted per job
export SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/code
export CS_ATLAS_SNAPSHOT_COMMIT=$(cat $W/CODE_COMMIT)
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1
HERE=$CS_ATLAS_AI_WRITING/entropy32
cd $HERE
PYI="$CS_ATLAS_ENV_PY -u iclr_or.py"
SELF="$HERE/iclr_orfetch.slurm"
[ -e $W/STOP ] && { echo "STOP file: not re-queueing"; exit 0; }
[ -e $W/HALT ] && { echo "HALT file: $(cat $W/HALT)"; exit 0; }
others=$(squeue -h -u $USER -n iclr-orfetch -t R -o %i | grep -vx "$SLURM_JOB_ID" | wc -l)
[ "$others" -gt 0 ] && { echo "another iclr-orfetch job is running: exit"; exit 0; }
tomorrow() { sbatch --begin="$(date -d "$(date -u -d 'tomorrow 00:05' '+%Y-%m-%d %H:%M:%S') UTC" '+%Y-%m-%dT%H:%M:%S')" "$SELF"; }
later() { sbatch --begin=now+${1}minutes "$SELF"; }
# 1. listing (cached pages are never requested twice)
if [ "$(sqlite3 -readonly $W/listing.sqlite "select value from meta where key='complete'" 2>/dev/null)" = "" ]; then
  $PYI list; rc=$?
  if [ $rc -ne 0 ]; then echo "listing stopped (rc $rc); re-queue for the next UTC day"; tomorrow; exit 0; fi
  $PYI counts > $W/listing-counts.txt
fi
# 2. prep (attribution, abstracts, links, plan) on a GPU node, then it submits the chain again
if [ ! -e $W/papers.parquet ]; then
  if [ -z "$(squeue -h -u $USER -n iclr-prep -o %i)" ]; then sbatch --export=ALL "$HERE/iclr_prep.slurm"; fi
  later 25; exit 0
fi
# 3. GPU scoring of finished chunks that have none (a failed GPU task is submitted again)
if [ -z "$(squeue -h -u $USER -n iclr-gpu -o %i)" ]; then
  for g in $($PYI gpu-missing); do sbatch --export=ALL --array=$g "$HERE/iclr_gpu.slurm"; done
fi
# 4. the next chunk
c=$($PYI next)
echo "next: $c"
case "$c" in
  done) echo "all chunks complete"; exit 0;;
  halt) echo "HALT"; exit 0;;
  gpu0) later 10; exit 0;;
  wait) $PYI check 0 || exit 0; later 1; exit 0;;
esac
$PYI fetch $c --budget 3000; rc=$?
if [ $rc -eq 76 ]; then echo "stopped for the day on chunk $c"; tomorrow; exit 0; fi
if [ $rc -eq 0 ]; then
  sbatch --export=ALL --array=$c "$HERE/iclr_gpu.slurm"
  if [ "$c" != 0 ]; then $PYI check $c || exit 0; fi
elif [ $rc -ne 75 ]; then echo "fetch failed rc $rc: HALT"; echo "fetch rc $rc on chunk $c" > $W/HALT; exit 1; fi
sbatch --export=ALL "$SELF"
