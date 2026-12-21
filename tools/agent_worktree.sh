#!/bin/bash
# One worktree per agent or person (docs/CONTRIBUTING.md). Worktrees live beside the code checkout in worktrees/<name>
# (/n/fs/resemble/homogenizing-science/worktrees/<name>), each on its own branch <kind>/<name>.
#   tools/agent_worktree.sh new <name> [<kind>]   create the worktree and branch <kind>/<name> from main (kind: agent)
#   tools/agent_worktree.sh <name>                 the same (shorthand)
#   tools/agent_worktree.sh land <name>            rebase <kind>/<name> onto main, run the full tests, fast-forward main
#                                                  The test gate runs on a Slurm compute node (srun: partition all, 2 CPUs, 8G, 50 min,
#                                                  excluding node302,node014,node805,node807,node808) because the login host's /tmp is shared and
#                                                  often nearly full. Same env as before; only WHERE the tests run moves. Exit codes: 1 tests
#                                                  failed (main unchanged), 3 srun gave no test result (allocation failure, cancel, time limit:
#                                                  main unchanged, nothing skipped). While waiting for the allocation and during the run the
#                                                  script renews the land lock you hold every 5 min (lock ttl is 1 h).
#                                                  ATLAS_LAND_TESTS_LOCAL=1 runs the tests on this host as before (no srun).
#   tools/agent_worktree.sh rm <name>              remove the worktree (refuses with uncommitted changes) and its branch
#                                                  once merged (-f/--force: also an unmerged branch)
#   tools/agent_worktree.sh ls                     the worktrees
# Data never lives in a worktree: atlas_paths points every data slot at the main checkout's data (CS_ATLAS_CODE
# stays the main checkout); code paths that should come from the worktree are run from it (bin/atlas, tools/...).
set -euo pipefail
main_top=$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir | sed 's#/\.git$##')
cmd=${1:-ls}
case "$cmd" in new|land|rm|ls) shift || true ;; *) cmd=new ;; esac
name=${1:-}; kind=${2:-agent}
dir="$(dirname "$main_top")/worktrees/${name}"
branch_of() { git -C "$main_top" worktree list --porcelain | awk -v d="$1" '$1=="worktree"{w=$2} $1=="branch" && w==d {sub("refs/heads/","",$2); print $2}'; }
need_name() { [ -n "$name" ] || { echo "usage: $0 $cmd <name>"; exit 2; }; [[ "$name" =~ ^[a-z0-9][a-z0-9._-]*$ ]] || { echo "name: lower-case letters, digits, . _ -"; exit 2; }; }
case "$cmd" in
  ls) git -C "$main_top" worktree list ;;
  new)
    need_name
    [ -e "$dir" ] && { echo "$dir exists"; exit 1; }
    mkdir -p "$(dirname "$dir")"
    git -C "$main_top" worktree add "$dir" -b "$kind/$name" main
    echo "worktree $dir on branch $kind/$name. Work and commit there; land with: $0 land $name" ;;
  land)
    need_name
    b=$(branch_of "$dir"); [ -n "$b" ] || { echo "no worktree at $dir"; exit 1; }
    git -C "$dir" diff --quiet && git -C "$dir" diff --cached --quiet || { echo "$dir has uncommitted changes"; exit 1; }
    git -C "$dir" rebase main
    # Tool bootstraps use atlas_paths.TOOLS; pin it to the branch so later imports cannot load stale main modules.
    # Charters and vendor code must likewise come from the branch under test.
    if [ "${ATLAS_LAND_TESTS_LOCAL:-}" = 1 ] || ! command -v srun >/dev/null 2>&1; then
      [ "${ATLAS_LAND_TESTS_LOCAL:-}" = 1 ] || echo "srun not found: running the tests on this host" >&2
      (cd "$dir" && CS_ATLAS_TOOLS="$dir/tools" CS_ATLAS_VENDOR="$dir/vendor" CS_ATLAS_SCHOOL_CONFIGS="$dir/schools" bin/atlas test) || { echo "tests failed: main unchanged"; exit 1; }
    else
      # Compute-node gate. The step writes its test exit code to a marker on shared storage, so "tests failed" (marker rc != 0) is
      # told apart from "srun never ran them" (no marker). Env is propagated (srun default); a TMPDIR that does not exist on the
      # node (a login-host scratch path) is dropped so the node's own /tmp is used.
      rcdir="$(dirname "$main_top")/scratch/land-tests"; mkdir -p "$rcdir"
      rcfile="$rcdir/$name.$$.rc"; rm -f "$rcfile"
      libdir="$(dirname "$main_top")/env/atlas/lib"
      renew() { while sleep "${ATLAS_LAND_RENEW_S:-300}"; do "$dir/bin/atlas" task land-lock check 2>/dev/null | grep -q ours && "$dir/bin/atlas" task land-lock acquire >/dev/null 2>&1; done; }
      renew & renewer=$!
      echo "land: running the full tests on a compute node (srun, partition all); waiting for the allocation..." >&2
      t0=$(date +%s)
      srun --partition=all --exclude=node302,node014,node805,node807,node808 --cpus-per-task=2 --mem=8G --time=00:50:00 --job-name=land-tests --export=ALL \
        bash -c 'cd "$1" || exit 99; { [ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] && [ -w "$TMPDIR" ]; } || unset TMPDIR
                 [ -d "$3" ] && export LD_LIBRARY_PATH="$3${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
                 date +%s > "$2.start"; echo "land: tests started on $(hostname)" >&2
                 CS_ATLAS_TOOLS="$1/tools" CS_ATLAS_VENDOR="$1/vendor" CS_ATLAS_SCHOOL_CONFIGS="$1/schools" bin/atlas test; rc=$?
                 echo "$rc" > "$2"; exit "$rc"' _ "$dir" "$rcfile" "$libdir" && src=0 || src=$?
      pkill -P "$renewer" 2>/dev/null || true; kill "$renewer" 2>/dev/null || true; wait "$renewer" 2>/dev/null || true
      t1=$(date +%s); t_start=$(cat "$rcfile.start" 2>/dev/null || echo "$t1"); rm -f "$rcfile.start"
      echo "land: srun wait $(( t_start - t0 )) s, run $(( t1 - t_start )) s, srun rc=$src" >&2
      if [ ! -s "$rcfile" ]; then
        rm -f "$rcfile"
        echo "srun gave no test result (allocation failed, cancelled, node failure or the 50 min limit; srun rc=$src): tests did NOT run to completion, main unchanged. Retry, or ATLAS_LAND_TESTS_LOCAL=1 on a host with free /tmp." >&2
        exit 3
      fi
      trc=$(cat "$rcfile"); rm -f "$rcfile"
      [ "$trc" = 0 ] || { echo "tests failed: main unchanged"; exit 1; }
    fi
    "$dir/bin/atlas" scan --staged >/dev/null 2>&1 || true
    # landing lock (tools/work_queue.py): one session lands at a time. Warn by default; `git config atlas.landLock enforce` refuses.
    # Session: $ATLAS_SESSION / $CLAUDE_SESSION_ID. Take it first: bin/atlas task land-lock acquire
    if ! "$dir/bin/atlas" task land-lock check >/dev/null 2>&1; then
      if [ "$(git -C "$main_top" config --get atlas.landLock || echo warn)" = enforce ]; then echo "land lock is held by another session or you have no session id (atlas task land-lock status): main unchanged"; exit 1; fi
      echo "WARNING: the land lock is held by another session (atlas task land-lock status); landing anyway (atlas.landLock=warn)" >&2
    elif ! "$dir/bin/atlas" task land-lock check 2>/dev/null | grep -q ours; then
      echo "WARNING: you do not hold the land lock; take it first: bin/atlas task land-lock acquire (atlas.landLock=enforce makes this an error)" >&2
      [ "$(git -C "$main_top" config --get atlas.landLock || echo warn)" = enforce ] && exit 1
    fi
    git -C "$main_top" merge --ff-only "$b" || { echo "main moved or has local changes in these files: rebase again and retry"; exit 1; }
    echo "main fast-forwarded to $b ($(git -C "$main_top" rev-parse --short HEAD))" ;;
  rm)
    need_name
    b=$(branch_of "$dir"); force=${2:-}
    git -C "$main_top" worktree remove "$dir"
    if [ -n "$b" ]; then
      if [ "$force" = -f ] || [ "$force" = --force ]; then git -C "$main_top" branch -D "$b"; else git -C "$main_top" branch -d "$b"; fi
    fi ;;
esac
