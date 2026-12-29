# Slurm jobs run from a code snapshot (docs/CONTRIBUTING.md). Source this after paths.sh, near the top of a job script:
#     . "$CS_ATLAS_CODE/paths.sh" || exit 1
#     . "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
# It extracts the code of ONE commit into job-local scratch (git archive reads the object store, so it is exact even while a
# landing rewrites the main checkout's files) and points the code slots at it:
#     CS_ATLAS_TOOLS, TESTS, VENDOR, SCHOOL_CONFIGS, FULLTEXT_PUSH, AI_WRITING   -> $CS_ATLAS_SNAPSHOT/<dir>
# CS_ATLAS_CODE and every data slot (hierarchy/, census/, periods/, stores/, ...) keep pointing at the main checkout, so
# the job reads and writes the same data. The script then runs its tools as "$CS_ATLAS_TOOLS/x.py", not "tools/x.py".
# The commit is CS_ATLAS_SNAPSHOT_COMMIT when set (`atlas submit` sets it to main's HEAD at submit time; or sbatch
# --export=ALL,CS_ATLAS_SNAPSHOT_COMMIT=<sha>), else HEAD of the main checkout at job start. It is printed in the job log, and
# tools/provenance.py records it as report.json provenance.code.commit (with snapshot: true).
# SNAPSHOT_REPO=<checkout> takes the code from another checkout of the repository (a worktree under test; default the main
# checkout). SNAPSHOT_DIR=<dir> puts the snapshot there (the caller removes it); otherwise it is $TMPDIR/atlas-code-<user>-<jobid>,
# removed by an EXIT trap this file installs only when the caller has none (else call snapshot_remove from your trap).
# Owner 2026-12-29: no CPU jobs on Slurm. Every node in every partition has GPUs, so a Slurm job that was given no GPU stops here,
# before it does any work. Run CPU work locally on soak instead (`atlas submit` already refuses such scripts; this also catches plain sbatch).
if [ -n "${SLURM_JOB_ID:-}" ] && [ -z "${SLURM_JOB_GPUS:-}${SLURM_STEP_GPUS:-}${SLURM_GPUS_ON_NODE:-}${CUDA_VISIBLE_DEVICES:-}" ]; then
  echo "job_code_snapshot: refused: Slurm job $SLURM_JOB_ID has no GPU. No CPU jobs on Slurm (every node has GPUs); run it locally on soak" >&2
  return 3 2>/dev/null || exit 3
fi
_c=${CS_ATLAS_SNAPSHOT_COMMIT:-}
_how=submit
[ -n "$_c" ] || { _c=HEAD; _how=job-start; }
_c=$(git -C "${SNAPSHOT_REPO:-$CS_ATLAS_CODE}" rev-parse --verify "$_c^{commit}" 2>/dev/null) || { echo "job_code_snapshot: no such commit '${CS_ATLAS_SNAPSHOT_COMMIT:-HEAD}' in ${SNAPSHOT_REPO:-$CS_ATLAS_CODE}" >&2; return 1; }
_own=
if [ -z "${SNAPSHOT_DIR:-}" ]; then
  _base=${TMPDIR:-/tmp}
  # a node whose /tmp is full (node805, 2026-10-30 and 2026-11-03) would fail every job on it: fall back to /dev/shm below SNAPSHOT_MIN_KB free
  _avail=$(df --output=avail -k "$_base" 2>/dev/null | tail -1 | tr -d ' ')
  if [ "${_avail:-0}" -lt "${SNAPSHOT_MIN_KB:-1000000}" ] && [ -d /dev/shm ]; then _base=/dev/shm; echo "job_code_snapshot: $_base fallback, ${TMPDIR:-/tmp} has ${_avail:-?} kB free" >&2; fi
  SNAPSHOT_DIR=$_base/atlas-code-${USER:-u}-${SLURM_JOB_ID:-$$}; _own=1; unset _base _avail
fi
snapshot_remove() { [ -n "${CS_ATLAS_SNAPSHOT:-}" ] && rm -rf "$CS_ATLAS_SNAPSHOT"; }
_extract() { mkdir -p "$SNAPSHOT_DIR" && git -C "${SNAPSHOT_REPO:-$CS_ATLAS_CODE}" archive "$_c" | tar -x -C "$SNAPSHOT_DIR"; }
# 2026-12-08: a /tmp that fills between the check and the extraction (node010, node807, node913 killed seven school loops) gets one retry in /dev/shm
if ! _extract; then
  [ -n "$_own" ] && [ -d /dev/shm ] && [ "${SNAPSHOT_DIR%/*}" != /dev/shm ] || { echo "job_code_snapshot: could not extract $_c" >&2; return 1; }
  rm -rf "$SNAPSHOT_DIR"; SNAPSHOT_DIR=/dev/shm/${SNAPSHOT_DIR##*/}; echo "job_code_snapshot: extraction failed, retrying in /dev/shm" >&2
  _extract || { rm -rf "$SNAPSHOT_DIR"; echo "job_code_snapshot: could not extract $_c" >&2; return 1; }
fi
unset -f _extract
[ -z "$_own" ] || [ -n "$(trap -p EXIT)" ] || trap snapshot_remove EXIT
export CS_ATLAS_SNAPSHOT=$SNAPSHOT_DIR CS_ATLAS_SNAPSHOT_COMMIT=$_c
export CS_ATLAS_TOOLS=$SNAPSHOT_DIR/tools CS_ATLAS_TESTS=$SNAPSHOT_DIR/tests CS_ATLAS_VENDOR=$SNAPSHOT_DIR/vendor
export CS_ATLAS_SCHOOL_CONFIGS=$SNAPSHOT_DIR/schools CS_ATLAS_FULLTEXT_PUSH=$SNAPSHOT_DIR/fulltext-push CS_ATLAS_AI_WRITING=$SNAPSHOT_DIR/ai-writing
echo "code snapshot: commit $_c ($_how) at $SNAPSHOT_DIR; data stays at $CS_ATLAS_CODE"
unset _c _how _own
