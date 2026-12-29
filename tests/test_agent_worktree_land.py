"""tools/agent_worktree.sh land: the test gate runs on this host, never through srun (owner 2026-12-29: no CPU jobs on Slurm, every node has
GPUs), keeps the test exit code, and never lands unverified. A stub srun on PATH records any call, so a regression is caught."""
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'tools' / 'agent_worktree.sh'
GIT = ['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org']


def _git(cwd, *a):
    return subprocess.run([*GIT, *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _fixture(tmp_path):
    """tmp/code (main) + tmp/worktrees/w on agent/w with one commit ahead; stub bin/atlas; stub srun dir."""
    main = tmp_path / 'code'
    (main / 'tools').mkdir(parents=True)
    (main / 'bin').mkdir()
    shutil.copy(SCRIPT, main / 'tools' / 'agent_worktree.sh')
    (main / 'bin' / 'atlas').write_text(textwrap.dedent('''\
        #!/bin/bash
        case "$1" in
          test) echo "stub tests run on $(hostname)"; exit "${STUB_TEST_RC:-0}" ;;
          task) echo ours; exit 0 ;;
          *) exit 0 ;;
        esac
        '''))
    (main / 'bin' / 'atlas').chmod(0o755)
    _git(main, 'init', '-q', '-b', 'main')
    _git(main, 'add', '.')
    _git(main, 'commit', '-q', '-m', 'init')
    subprocess.run([*GIT, 'worktree', 'add', '-q', str(tmp_path / 'worktrees' / 'w'), '-b', 'agent/w', 'main'], cwd=main, check=True)
    (tmp_path / 'worktrees' / 'w' / 'x.txt').write_text('x')
    _git(tmp_path / 'worktrees' / 'w', 'add', 'x.txt')
    _git(tmp_path / 'worktrees' / 'w', 'commit', '-q', '-m', 'work')
    return main


def _stub_srun(tmp_path, body):
    d = tmp_path / 'stubbin'
    d.mkdir()
    (d / 'srun').write_text('#!/bin/bash\n' + body)
    (d / 'srun').chmod(0o755)
    return d


# a stub srun that only records that it was called: land must never reach it
RECORD_CALL = 'echo called > "$SRUN_ARGS"\nexit 1\n'


def _land(tmp_path, main, stubdir, **env):
    e = {**os.environ, 'PATH': f'{stubdir}:{os.environ["PATH"]}', 'SRUN_ARGS': str(tmp_path / 'srun.args'), **env}
    for k in [k for k in e if k.startswith('CS_ATLAS_') or k == 'ATLAS_LAND_TESTS_LOCAL']:
        if k not in env:
            del e[k]
    return subprocess.run(['bash', str(main / 'tools' / 'agent_worktree.sh'), 'land', 'w'], cwd=main, env=e, capture_output=True, text=True)


def _main_head(main):
    return _git(main, 'rev-parse', 'main').strip()


def test_success_runs_the_tests_here_and_lands_without_srun(tmp_path):
    main = _fixture(tmp_path)
    before = _main_head(main)
    r = _land(tmp_path, main, _stub_srun(tmp_path, RECORD_CALL))
    assert r.returncode == 0, r.stderr
    assert 'stub tests run on' in r.stdout and 'fast-forwarded' in r.stdout
    assert _main_head(main) != before
    assert not (tmp_path / 'srun.args').exists()


def test_failing_tests_keep_main_and_a_nonzero_rc(tmp_path):
    main = _fixture(tmp_path)
    before = _main_head(main)
    r = _land(tmp_path, main, _stub_srun(tmp_path, RECORD_CALL), STUB_TEST_RC='7')
    assert r.returncode == 1
    assert 'tests failed: main unchanged' in r.stdout
    assert _main_head(main) == before
    assert not (tmp_path / 'srun.args').exists()


def test_the_old_local_flag_changes_nothing(tmp_path):
    main = _fixture(tmp_path)
    before = _main_head(main)
    r = _land(tmp_path, main, _stub_srun(tmp_path, RECORD_CALL), ATLAS_LAND_TESTS_LOCAL='0')
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / 'srun.args').exists()
    assert _main_head(main) != before
