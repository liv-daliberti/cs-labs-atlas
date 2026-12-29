"""atlas <command>: one entry point over the existing tools (a thin dispatcher; every command runs a script that also
works on its own). Run it from the env (`atlas ...` once the repo is installed into env/atlas, see docs/ENVIRONMENT.md)
or from any checkout with bin/atlas, which runs that checkout's tools.

Python tools run on the interpreter running atlas (env/atlas); the download loop runs on COLLECTOR_PY (atlas_paths).
Paths come from tools/atlas_paths.py as usual (CS_ATLAS_* overrides pass through). `atlas help` lists the commands.
"""
import os
import shlex
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]   # the checkout this dispatcher belongs to

# name: (kind, target, summary). kind: py = a Python script under CODE, sh = a shell script, each = run a py script once
# per school argument, special = handled below.
COMMANDS = {
    'build':      ('py', 'tools/incremental_build.py', 'build only changed school packages: atlas build <school> [...] [--force]'),
    'rebuild':    ('sh', 'hierarchy/rebuild.sh', 'the full rebuild (STAGES=..., SCHOOLS=... in the environment)'),
    'ids':        ('py', 'tools/atlas_ids.py', 'stable atlas ids into the packages'),
    'copies':     ('py', 'tools/lab_paper_copies.py', 'copies.json from the stores: atlas copies <school> [...]'),
    'paper-code': ('py', 'tools/paper_code.py', 'stage 11 per-paper code discovery: atlas paper-code status|queue|record <school> [--write]'),
    'pi-photos':  ('py', 'tools/pi_photos.py', 'stage 13, a reviewed photo of every PI: atlas pi-photos collect|sheet|record|status|export <school>'),
    'doctor':     ('py', 'tools/onboarding_doctor.py', 'read-only onboarding freshness, next actions and website/local-copy gaps: atlas doctor [school ...] [--gates live|recorded|off] [--site-dir DIR] [--out-dir DIR]'),
    'closeout':   ('py', 'tools/school_closeout.py', 'source research checkpoints, stage advancement and resumable closeout: atlas closeout research|stages|plan|seal|submit|status|certify|draw <school> [--run-dir DIR]'),
    'ledger':     ('py', 'fulltext-push/unavailable_ledger.py', 'the unavailability ledger: atlas ledger <school> [...]'),
    'audit':      ('py', 'tools/chain_audit.py', 'the chain audit'),
    'evidence':   ('py', 'tools/evidence_check.py', 'the build-time evidence check'),
    'evidence-store': ('py', 'tools/evidence_store.py', 'per-school evidence store: atlas evidence-store record|find|sync|check|import|export|verify <school> (docs/EVIDENCE-STORE.md)'),
    'validate':   ('py', 'tools/validate.py', 'data files against schemas/: atlas validate [school ...] [--shared --reviewed --tree --export]'),
    'regression': ('py', 'tools/build_regression.py', 'build regression: snapshot | check --before <counts.json>'),
    'make-release': ('py', 'tools/make_release.py', 'cut just the release (refuses on uncommitted code or failed stages)'),
    'tree':       ('py', 'tools/organize_tree.py', 'the organized school/lab/paper tree from a release'),
    'export':     ('py', 'tools/export_release.py', 'the GitHub export: atlas export <repo dir> [--skip-atlas]'),
    'sweep':      ('py', 'tools/sweep_school.py', 'a school\'s OpenAlex sweep + sweep check: atlas sweep <school> [--daily] [--print]'),
    'new-school': ('py', 'tools/new_school.py', 'stage 0 of a new school in one command: atlas new-school <key> --name "University of X" [--dry-run]'),
    'stale':      ('py', 'tools/stale_stages.py', 'which rebuild stages are stale: atlas stale [school ...] [--json | --stages]; STAGES=auto hierarchy/rebuild.sh runs only those'),
    'stage-audit': ('py', 'tools/stage_audit.py', 'the one seeded 50-row independent audit and reviewer template for stages 2, 3, 5, 6: atlas stage-audit draw|review-page|record|show <school> [class]'),
    'stage-gate': ('py', 'tools/stage_gate.py', 'a protocol school\'s stage gates 0-11 and 13: atlas stage-gate <school> [stage ...] [--run [--submit] [--dry-run]] [--traps] [--record] (--run does the stage up to its first review step)'),
    'status':     ('py', 'tools/status_table.py', 'the generated status table (read-only; hierarchy/derived/STATUS-TABLE.csv/.json/.md): atlas status [--gates live|recorded|off] [--top N] [--out-dir D] [--write-legacy]'),
    'overlay-root': ('py', 'tools/overlay_root.py', 'an overlay code root so a worktree run reads the branch\'s reviewed files (ROADMAP #44): atlas overlay-root <school> --out <school tmp dir>/overlay (docs/DATA-LAYOUT.md)'),
    'charters':   ('py', 'tools/school_config.py --check', 'validate every school charter (schools/*.toml)'),
    'collect':    ('special', 'fulltext-push/lab_first_loop.py', 'the lab-first download loop: atlas collect <school> [...]'),
    'test':       ('special', 'pytest', 'the test suite: atlas test [pytest args]; --ci skips tests needing NFS data'),
    'lint':       ('special', 'ruff', 'ruff check (pyproject.toml config): atlas lint [--fix]'),
    'scan':       ('py', 'tools/secret_scan.py', 'secret scan: atlas scan --staged | atlas scan <paths>'),
    'vendor':     ('py', 'tools/vendor_sync.py', 'vendored code: atlas vendor check|sync|list'),
    'paths':      ('py', 'tools/atlas_paths.py', 'every path, or one: atlas paths [NAME]'),
    'relocate':   ('py', 'tools/relocate_project.py', 'the project move (dry run by default)'),
    'submit':     ('special', 'sbatch', 'sbatch with the code pinned: atlas submit [--from-worktree] [sbatch options] script.slurm (CS_ATLAS_SNAPSHOT_COMMIT = main\'s HEAD now; --from-worktree: this worktree\'s committed HEAD)'),
    'release':    ('py', 'tools/atlas_release.py', 'the whole release chain, stopping at the first failure: atlas release [--dry-run] [--yes-push] [--yes-hf] [--resume] [--from STEP] [--wait: run as a Slurm job and block, one sacct call per 120 s]'),
    'pipeline':   ('py', 'tools/atlas_pipeline.py', 'the mechanical chains as Slurm pipelines: atlas pipeline copies|labpage|reader [SCHOOLS="a b"] [--test-only] [--wait] | --list | status'),
    'task':       ('py', 'tools/work_queue.py', 'the shared work queue: atlas task list | add | claim ID | heartbeat ID | done ID --commit C | block | release | show | land-lock acquire|release (claim BEFORE any work)'),
    'note':       ('py', 'tools/coord.py note', 'one UTC line to leases/coord/LOG.md: atlas note "..." [--task T] [--school S]'),
    'ask':        ('py', 'tools/coord.py ask', 'owner questions (leases/coord/QUESTIONS.md): atlas ask --school S --rec "..." "question" | atlas ask --list [--open] [--school S]'),
    'answer':     ('py', 'tools/coord.py answer', 'record the owner answer: atlas answer Q-0007 "..."'),
    'decide':     ('py', 'tools/coord.py decide', 'owner decision to leases/coord/DECISIONS.md: atlas decide "..." [--ref ...]'),
    'coord':      ('py', 'tools/coord.py coord', 'atlas coord sync-legacy (copy stray lines of the frozen old log into LOG.md) | cutover | import-questions'),
    'lease':      ('py', 'tools/agent_lease.py', 'one lease per agent: atlas lease acquire|renew|release|status|check <name>'),
    'parallel':   ('sh', 'hierarchy/submit-parallel.sh', 'per-school Slurm arrays + a merge job: atlas parallel equivalence OLD=<commit> REPORT=<dir> | atlas parallel rebuild'),
    'run':        ('special', '', 'any script of this checkout on the project interpreter: atlas run tools/x.py [...]'),
}


def _paths():
    sys.path.insert(0, str(CODE / 'tools'))
    import atlas_paths
    return atlas_paths


def _usage():
    w = max(map(len, COMMANDS))
    lines = ['usage: atlas <command> [args]', '']
    lines += [f'  {k:<{w}}  {v[2]}' for k, v in COMMANDS.items()]
    lines += ['', f'checkout: {CODE}', f'python:   {sys.executable}']
    return '\n'.join(lines)


def _run(argv, cwd=CODE):
    print('+ ' + ' '.join(shlex.quote(str(a)) for a in argv), file=sys.stderr, flush=True)
    return subprocess.call([str(a) for a in argv], cwd=str(cwd))


def submit_pins(this_checkout, main_checkout, args):
    """(env pins, remaining args) for `atlas submit`: main's HEAD, or with --from-worktree this checkout's own HEAD (a worktree's
    committed, not yet landed code: SNAPSHOT_REPO points job_code_snapshot.sh at it). Uncommitted changes are not in the snapshot."""
    own = '--from-worktree' in args
    args = [a for a in args if a != '--from-worktree']
    repo = Path(this_checkout) if own else Path(main_checkout)
    r = subprocess.run(['git', '-C', str(repo), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    if r.returncode:
        return None, args
    pins = {'CS_ATLAS_SNAPSHOT_COMMIT': r.stdout.strip()}
    if own and repo.resolve() != Path(main_checkout).resolve():
        pins['SNAPSHOT_REPO'] = str(repo)
        dirty = subprocess.run(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True).stdout.strip()
        if dirty:
            print('atlas submit: warning: uncommitted changes in ' + str(repo) + ' are not in the job code snapshot', file=sys.stderr)
    return pins, args


def _gpu_option(word):
    """--gres=gpu[:type]:N, --gpus=N, --gpus-per-node/-task/-socket=N, -GN (a count of 0 is not a GPU request)."""
    if word.startswith('--gres='):
        return 'gpu' in word
    if word.startswith(('--gpus=', '--gpus-per-')):
        return word.split('=', 1)[-1] not in ('', '0')
    if word.startswith('-G') and not word.startswith('--'):
        return word[2:].lstrip('=') not in ('', '0')
    return False


def requests_gpu(args, cwd='.'):
    """True when an `atlas submit` asks Slurm for a GPU, in the options before the script or in the script's #SBATCH header.
    Owner 2026-12-29: no CPU jobs on Slurm. Every node in every partition has GPUs, so CPU-only work runs locally on soak."""
    words, script, i = [], None, 0
    while i < len(args):
        a = args[i]
        if a in ('--gres', '--gpus', '-G'):                       # value in the next word
            words.append((a + '=' if a.startswith('--') else a) + (args[i + 1] if i + 1 < len(args) else ''))
            i += 2
            continue
        if a.startswith('-'):
            words.append(a)
        elif (Path(cwd) / a).is_file():
            script = Path(cwd) / a
            break
        i += 1
    if script is not None:
        for line in script.read_text(errors='replace').splitlines()[1:]:
            if line.startswith('#SBATCH'):
                words.extend(line.split()[1:2])
            elif line.strip() and not line.startswith('#'):
                break
    return any(_gpu_option(w) for w in words)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('-h', '--help', 'help'):
        print(_usage())
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd not in COMMANDS:
        print(f'atlas: unknown command {cmd!r}\n\n{_usage()}', file=sys.stderr)
        return 2
    kind, target, _ = COMMANDS[cmd]
    py = sys.executable
    if kind == 'py':
        script, *fixed = target.split()
        if not (CODE / script).exists():
            print(f'atlas: {script} is not in this checkout ({CODE})', file=sys.stderr)
            return 2
        return _run([py, '-u', CODE / script, *fixed, *args])
    if kind == 'each':
        if not args:
            print(f'atlas {cmd}: name at least one school', file=sys.stderr)
            return 2
        rc = 0
        for school in args:
            rc = _run([py, '-u', CODE / target, school]) or rc
        return rc
    if kind == 'sh':
        return _run(['bash', CODE / target, *args])
    if cmd == 'submit':  # the job runs the code of THIS commit, whatever lands before it starts (tools/job_code_snapshot.sh)
        if not requests_gpu(args, os.getcwd()):
            print('atlas submit: refused, no GPU requested (no --gres=gpu:... / --gpus / -G in the options or the #SBATCH header). '
                  'Owner 2026-12-29: no CPU jobs on Slurm, because every node has GPUs; run CPU work locally on soak (nice).', file=sys.stderr)
            return 3
        pins, args = submit_pins(CODE, Path(_paths().CODE), args)
        if pins is None:
            print('atlas submit: cannot read HEAD of the pinned checkout', file=sys.stderr)
            return 1
        return _run(['sbatch', '--export=ALL,' + ','.join(f'{k}={v}' for k, v in pins.items()), *args], cwd=os.getcwd())
    if cmd == 'test':
        env_ci = '--ci' in args
        args = [a for a in args if a != '--ci']
        if env_ci:
            os.environ['CS_ATLAS_CI'] = '1'
            args = ['-m', 'not nfs', *args]
        return _run([py, '-m', 'pytest', *args])
    if cmd == 'lint':
        ruff = Path(py).with_name('ruff')
        return _run([ruff if ruff.exists() else 'ruff', 'check', '.', *args])
    if cmd == 'collect':
        if not args:
            print('atlas collect: name a school', file=sys.stderr)
            return 2
        P = _paths()
        # the loop takes <store>/.loop.lock itself: a second copy (or the rinse loop) makes it exit at once
        return _run([P.COLLECTOR_PY, '-I', '-u', CODE / target, *args], cwd=CODE / 'fulltext-push')
    if cmd == 'run':
        if not args:
            print('atlas run: name a script', file=sys.stderr)
            return 2
        return _run([py, '-u', CODE / args[0], *args[1:]])
    return 2


if __name__ == '__main__':
    sys.exit(main())
