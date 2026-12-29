"""tools/job_code_snapshot.sh: a job runs the code of one commit, whatever happens to the main checkout while it runs."""
import os
import subprocess
from pathlib import Path

HELPER = Path(__file__).resolve().parents[1] / 'tools' / 'job_code_snapshot.sh'


def git(repo, *a):
    return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@example.org', *a], capture_output=True, text=True, check=True).stdout.strip()


def repo_with_code(tmp_path):
    r = tmp_path / 'code'
    (r / 'tools').mkdir(parents=True)
    (r / 'tools' / 'x.py').write_text('print("v1")\n')
    (r / 'schools').mkdir()
    git(r, 'init', '-q')
    git(r, 'add', '-A')
    git(r, 'commit', '-qm', 'v1')
    return r


def run(r, script, env_extra=None):
    env = dict(os.environ, CS_ATLAS_CODE=str(r), TMPDIR=str(r.parent), SLURM_JOB_ID='42', SLURM_JOB_GPUS='0')   # a GPU job: see the CPU-job test
    for name in ['CS_ATLAS_SNAPSHOT_COMMIT', 'SNAPSHOT_REPO', 'SNAPSHOT_DIR', 'SNAPSHOT_MIN_KB']:
        env.pop(name, None)
    env.update(env_extra or {})
    return subprocess.run(['bash', '-c', f'. {HELPER} || exit 9\n{script}'], capture_output=True, text=True, env=env)


def test_snapshot_pins_the_commit_while_the_checkout_is_rewritten(tmp_path):
    r = repo_with_code(tmp_path)
    v1 = git(r, 'rev-parse', 'HEAD')
    # the job starts at v1; then a "landing" rewrites the live file, deletes another and moves HEAD
    script = f'''
cat "$CS_ATLAS_TOOLS/x.py"
echo 'print("v2")' > {r}/tools/x.py; rm -rf {r}/schools
git -C {r} -c user.name=t -c user.email=t@example.org commit -qam v2
cat "$CS_ATLAS_TOOLS/x.py"; echo "commit=$CS_ATLAS_SNAPSHOT_COMMIT"; echo "code=$CS_ATLAS_CODE tools=$CS_ATLAS_TOOLS"
'''
    p = run(r, script)
    assert p.returncode == 0, p.stderr
    out = p.stdout.splitlines()
    assert out[0].startswith('code snapshot: commit ' + v1) and '(job-start)' in out[0]
    assert out[1] == 'print("v1")' and out[2] == 'print("v1")'              # unchanged by the landing
    assert f'commit={v1}' in out and f'code={r} tools={tmp_path}/atlas-code-{os.environ.get("USER", "u")}-42/tools' in out
    assert (r / 'tools' / 'x.py').read_text() == 'print("v2")\n'                     # the live checkout did move
    assert not (tmp_path / f'atlas-code-{os.environ.get("USER", "u")}-42').exists()  # removed by the EXIT trap


def test_submit_time_commit_wins_over_head_and_bad_commit_fails(tmp_path):
    r = repo_with_code(tmp_path)
    v1 = git(r, 'rev-parse', 'HEAD')
    (r / 'tools' / 'x.py').write_text('print("v2")\n')
    git(r, 'commit', '-qam', 'v2')
    p = run(r, 'cat "$CS_ATLAS_TOOLS/x.py"', {'CS_ATLAS_SNAPSHOT_COMMIT': v1})
    assert p.stdout.splitlines()[0].endswith('data stays at ' + str(r)) and '(submit)' in p.stdout and p.stdout.splitlines()[1] == 'print("v1")'
    bad = run(r, 'echo not-reached', {'CS_ATLAS_SNAPSHOT_COMMIT': '0' * 40})
    assert bad.returncode == 9 and 'no such commit' in bad.stderr and 'not-reached' not in bad.stdout


def test_atlas_paths_follow_the_snapshot_and_provenance_records_it(tmp_path, monkeypatch):
    import atlas_paths
    import provenance
    env = {'CS_ATLAS_CODE': str(tmp_path / 'code'), 'CS_ATLAS_TOOLS': str(tmp_path / 'snap' / 'tools')}
    p = atlas_paths._resolve(env)
    assert p['TOOLS'] == tmp_path / 'snap' / 'tools' and p['CODE'] == tmp_path / 'code' and p['HIERARCHY'] == tmp_path / 'code' / 'hierarchy'
    monkeypatch.setenv('CS_ATLAS_SNAPSHOT_COMMIT', 'a' * 40)
    st = provenance.code_state()
    assert st['commit'] == 'a' * 40 and st['snapshot'] is True


def test_a_full_tmp_falls_back_to_dev_shm(tmp_path):
    r = repo_with_code(tmp_path)
    out = run(r, 'echo "$CS_ATLAS_SNAPSHOT"', {'SNAPSHOT_MIN_KB': '999999999999'})
    assert out.returncode == 0 and out.stdout.splitlines()[-1].startswith('/dev/shm/atlas-code-') and 'fallback' in out.stderr
    assert run(r, 'echo "$CS_ATLAS_SNAPSHOT"').stdout.splitlines()[-1].startswith(str(tmp_path))


def test_a_tmp_that_fills_during_the_extraction_gets_one_retry_in_dev_shm(tmp_path):
    r = repo_with_code(tmp_path)
    fake = tmp_path / 'bin'
    fake.mkdir()
    (fake / 'tar').write_text('#!/bin/bash\ncase "$*" in *${TAR_OK:-/dev/shm/atlas-code-}*) exec /usr/bin/tar "$@";; esac\ncat >/dev/null; echo "No space left on device" >&2; exit 2\n')
    (fake / 'tar').chmod(0o755)
    path = {'PATH': f'{fake}:{os.environ["PATH"]}'}
    p = run(r, 'echo "$CS_ATLAS_SNAPSHOT"; cat "$CS_ATLAS_TOOLS/x.py"', path)
    assert p.returncode == 0 and 'retrying in /dev/shm' in p.stderr, p.stderr
    assert p.stdout.splitlines()[-2].startswith('/dev/shm/atlas-code-') and p.stdout.splitlines()[-1] == 'print("v1")'
    assert not Path(p.stdout.splitlines()[-2]).exists()                               # removed by the EXIT trap
    bad = run(r, 'echo not-reached', dict(path, TAR_OK='/nowhere'))
    assert bad.returncode == 9 and 'could not extract' in bad.stderr and 'not-reached' not in bad.stdout


def test_provenance_checks_the_snapshot_source_not_data_overlay_links(tmp_path, monkeypatch):
    import provenance
    source = repo_with_code(tmp_path)
    (source / 'tools' / 'pi_hierarchy.py').write_text('print("builder")\n')
    git(source, 'add', 'tools/pi_hierarchy.py')
    git(source, 'commit', '-qm', 'builder')
    commit = git(source, 'rev-parse', 'HEAD')
    overlay = tmp_path / 'private-data-overlay'
    overlay.mkdir()
    (overlay / '.git').symlink_to(source / '.git', target_is_directory=True)
    (overlay / 'tools').symlink_to(source / 'tools', target_is_directory=True)
    monkeypatch.setattr(provenance.P, 'WORK', overlay)
    monkeypatch.setenv('CS_ATLAS_SNAPSHOT_COMMIT', commit)
    monkeypatch.setenv('SNAPSHOT_REPO', str(source))
    state = provenance.code_state()
    assert state['commit'] == commit and state['snapshot'] is True
    assert not state['dirty'] and state['dirty_paths'] == []
    # A real uncommitted source edit is still a failure, with a bound diff.
    (source / 'tools' / 'pi_hierarchy.py').write_text('print("uncommitted")\n')
    state = provenance.code_state()
    assert state['dirty'] and 'tools/pi_hierarchy.py' in state['dirty_paths']
    assert len(state['diff_sha256']) == 64


def test_fixture_repository_is_independent_of_enclosing_job_snapshot(tmp_path, monkeypatch):
    fixture = repo_with_code(tmp_path / 'fixture')
    enclosing = repo_with_code(tmp_path / 'enclosing')
    (enclosing / 'tools/x.py').write_text('print("enclosing job")\n')
    git(enclosing, 'commit', '-qam', 'different enclosing checkout')
    monkeypatch.setenv('SNAPSHOT_REPO', str(enclosing))
    monkeypatch.setenv('SNAPSHOT_DIR', str(tmp_path / 'enclosing-snapshot'))
    result = run(fixture, 'cat "$CS_ATLAS_TOOLS/x.py"')
    assert result.returncode == 0, result.stderr
    assert 'commit ' + git(fixture, 'rev-parse', 'HEAD') in result.stdout
    assert result.stdout.splitlines()[1] == 'print("v1")'
    assert not (tmp_path / 'enclosing-snapshot').exists()


def test_a_slurm_job_without_a_gpu_is_refused_before_any_work(tmp_path):
    """Owner 2026-12-29: no CPU jobs on Slurm (every node has GPUs). The helper stops such a job before extracting anything."""
    r = repo_with_code(tmp_path)
    env = {'SLURM_JOB_GPUS': '', 'SLURM_STEP_GPUS': '', 'SLURM_GPUS_ON_NODE': '', 'CUDA_VISIBLE_DEVICES': ''}
    p = run(r, 'echo "work ran"', env)
    assert p.returncode == 9 and 'work ran' not in p.stdout          # sourcing failed, so `|| exit 9` ended the job
    assert 'refused' in p.stderr and 'no GPU' in p.stderr
    assert not list(tmp_path.glob('atlas-code-*'))


def test_outside_slurm_the_guard_does_not_apply(tmp_path):
    r = repo_with_code(tmp_path)
    p = run(r, 'cat "$CS_ATLAS_TOOLS/x.py"', {'SLURM_JOB_ID': '', 'SLURM_JOB_GPUS': ''})
    assert p.returncode == 0, p.stderr
    assert p.stdout.splitlines()[-1] == 'print("v1")'
