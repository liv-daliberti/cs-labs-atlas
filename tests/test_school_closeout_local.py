"""Real local subprocess completion must bind the pinned worker and sealed artifacts."""
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

import school_closeout as C


@pytest.fixture
def local(tmp_path, monkeypatch):
    data, out, snapshot = (tmp_path / name for name in ('data', 'run', 'snapshot'))
    for path in (data, out, snapshot / 'tools'):
        path.mkdir(parents=True)
    evidence = data / 'source.json'
    evidence.write_text('{"approved":true}')
    monkeypatch.setattr(C, 'CODE', snapshot)
    monkeypatch.setattr(C.P, 'CODE', data)
    monkeypatch.setattr(C.P, 'HIERARCHY', data / 'hierarchy')
    monkeypatch.setattr(C.P, 'SCHOOL_CONFIGS', data / 'schools')
    monkeypatch.setattr(C.P, 'data', lambda name, *a: data / name)
    monkeypatch.setattr(C, 'code_commit', lambda: 'a' * 40)
    monkeypatch.setattr(C, 'private_stage06_outputs', lambda school: None)
    monkeypatch.delenv('SLURM_JOB_ID', raising=False)
    monkeypatch.delenv('ATLAS_CLOSEOUT_LOCAL_ATTEMPT', raising=False)
    monkeypatch.setenv('CS_ATLAS_SNAPSHOT', str(snapshot))
    monkeypatch.setenv('PYTHONPATH', str(Path(C.__file__).parent))
    seal = dict(school='u', code_commit='a' * 40, data_root=str(data), hierarchy=str(data / 'hierarchy'),
                charter=None, through=6, inputs={str(evidence): dict(content=True, fingerprint=C.fingerprint(evidence))})
    C.write(out / 'inputs.json', seal)
    C.write(out / 'state.json', dict(status='sealed', phases=[], artifacts={}, submissions=[]))
    # Only the scientific phase executables and gate evaluator are synthetic.
    # The real closeout CLI, locks, worker, Popen, wait and receipt code execute.
    script = snapshot / 'tools/school_closeout.py'
    script.write_text(f'''
import sys
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('closeout_under_test', {str(Path(C.__file__))!r})
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
import stage_gate
C.CODE = Path({str(snapshot)!r})
C.P.CODE = Path({str(data)!r})
C.P.HIERARCHY = C.P.CODE / 'hierarchy'
C.P.SCHOOL_CONFIGS = C.P.CODE / 'schools'
C.P.data = lambda name, *a: C.P.CODE / name
C.code_commit = lambda: 'a' * 40
C.private_stage06_outputs = lambda school: None
stage_gate.evaluate = lambda school, stage: dict(stage=int(stage), gate='pass', open=0, items=[], unwaived_items=[], waived_items=[])
def phases(school):
    result = []
    for phase, names in C.OUTPUTS.items():
        code = 'from pathlib import Path; import json,sys; d=Path(' + repr(str(C.P.CODE)) + '); '
        if phase == 'students':
            code += 'sys.exit(7) if (d/"fail").exists() else None; '
        for name in names:
            value = {{'producer': phase}}
            if name == 'report.json':
                value = {{'provenance': {{'code': {{'commit': 'a'*40, 'snapshot': True, 'dirty': False}}}}}}
            code += '(d/' + repr(name) + ').write_text(' + repr(__import__('json').dumps(value)) + '); '
        result.append((phase, [sys.executable, '-c', code]))
    return result
C.phases = phases
try:
    with C.locked(Path({str(out)!r})):
        raise AssertionError('Supervisor did not retain the run lock')
except ValueError:
    pass
raise SystemExit(C.main())
''')
    return SimpleNamespace(data=data, out=out, evidence=evidence, snapshot=snapshot, script=script)


def no_scheduler(*args, **kwargs):
    pytest.fail('Local execution/certification queried the scheduler')


def test_actual_local_worker_certifies_without_scheduler_or_fake_job(local):
    state = C.run_local('u', local.out)
    assert state['status'] == 'awaiting_completion' and state['job'] is None
    attempt = Path(state['local_attempt'])
    completed = C.read(attempt / 'completed.json')
    assert completed['returncode'] == 0
    assert completed['worker_pid'] == state['producer']['worker_pid'] > 0
    assert C.read(attempt / 'started.json')['command'] == C.local_command('u', local.out)
    ready = C.certify('u', local.out, run=no_scheduler)
    assert ready['ready_for_reviews'] and 'slurm' not in ready
    assert C.certify('u', local.out, run=no_scheduler) == ready
    with pytest.raises(ValueError, match='complete'):
        C.run_local('u', local.out)
    assert len(list((local.out / 'local-attempts').iterdir())) == 1


def test_actual_failure_is_retained_and_resumes_without_another_build(local):
    (local.data / 'fail').touch()
    with pytest.raises(ValueError, match='exited 1'):
        C.run_local('u', local.out)
    failed = C.read(local.out / 'state.json')
    first = Path(failed['local_attempt'])
    assert failed['status'] == 'phase_failed' and failed['failed_phase'] == 'students'
    assert C.read(first / 'completed.json')['returncode'] == 1
    with pytest.raises(ValueError, match='incomplete'):
        C.certify('u', local.out, run=no_scheduler)
    old = {p.name: p.read_bytes() for p in first.iterdir()}
    (local.data / 'fail').unlink()
    state = C.run_local('u', local.out)
    assert state['native_builds'] == 1 and Path(state['local_attempt']) != first
    assert {p.name: p.read_bytes() for p in first.iterdir()} == old
    assert C.certify('u', local.out, run=no_scheduler)['ready_for_reviews']


@pytest.mark.parametrize('changed', ['input', 'artifact', 'gates', 'pid', 'command', 'seal', 'receipt', 'missing', 'exit'])
def test_local_certification_rejects_changed_or_missing_proof(local, changed):
    state = C.run_local('u', local.out)
    attempt = Path(state['local_attempt'])
    if changed == 'input':
        local.evidence.write_text('{"approved":false}')
    elif changed == 'artifact':
        (local.data / 'students.json').write_text('changed')
    elif changed == 'gates':
        state['gates']['5']['gate'] = 'fail'
        C.write(local.out / 'state.json', state)
    elif changed == 'missing':
        (attempt / 'completed.json').unlink()
    else:
        target = attempt / ('started.json' if changed in ('command', 'seal') else 'completed.json')
        record = C.read(target)
        if changed == 'pid':
            record['worker_pid'] += 1
        elif changed == 'command':
            record['command'][-3] = 'other-school'
        elif changed == 'seal':
            record['code_commit'] = 'b' * 40
        elif changed == 'receipt':
            record['terminal_state']['sha256'] = '0' * 64
        else:
            record['returncode'] = 1
        C.write(target, record)
    with pytest.raises((ValueError, OSError)):
        C.certify('u', local.out, run=no_scheduler)
    assert not C.read(local.out / 'state.json')['ready_for_reviews']


def test_worker_exit_zero_without_worker_state_cannot_certify(local):
    local.script.write_text('raise SystemExit(0)\n')
    with pytest.raises(ValueError, match='receipt'):
        C.run_local('u', local.out)
    assert not C.read(local.out / 'state.json')['ready_for_reviews']


def test_incomplete_attempt_cannot_be_launched_again(local):
    state = C.read(local.out / 'state.json')
    state['local_attempt'] = str(local.out / 'local-attempts' / 'unfinished')
    C.write(local.out / 'state.json', state)
    with pytest.raises(OSError):
        C.run_local('u', local.out)
    assert not (local.out / 'local-attempts').exists()


def test_cpu_runner_requires_local_snapshot(local, monkeypatch):
    monkeypatch.setenv('SLURM_JOB_ID', '123')
    with pytest.raises(ValueError, match='never in a Slurm'):
        C.run_local('u', local.out)
    monkeypatch.delenv('SLURM_JOB_ID')
    monkeypatch.delenv('CS_ATLAS_SNAPSHOT')
    with pytest.raises(ValueError, match='immutable'):
        C.run_local('u', local.out)


def test_forged_worker_environment_cannot_borrow_launcher_lock(local, monkeypatch):
    attempt = local.out / 'local-attempts' / 'forged'
    attempt.mkdir(parents=True)
    C.write(attempt / 'started.json', dict(launcher_pid=-1))
    monkeypatch.setenv('ATLAS_CLOSEOUT_LOCAL_ATTEMPT', str(attempt))
    assert C.main(['worker', 'u', '--run-dir', str(local.out)]) == 1
    assert C.read(local.out / 'state.json')['status'] == 'sealed'


def test_submit_refuses_cpu_scheduler_submission(local, monkeypatch):
    monkeypatch.setattr(subprocess, 'run', no_scheduler)
    assert C.main(['submit', 'u', '--run-dir', str(local.out)]) == 1
    assert C.read(local.out / 'state.json')['status'] == 'sealed'


def test_local_receipt_stays_bound_after_certification(local):
    state = C.run_local('u', local.out)
    C.certify('u', local.out, run=no_scheduler)
    attempt = Path(state['local_attempt'])
    (attempt / 'started.json').write_text('{}')
    with pytest.raises(ValueError, match='receipt changed'):
        C.validate_seal('u', local.out)


def test_local_audit_refresh_preserves_real_process_provenance(local, monkeypatch):
    state = C.run_local('u', local.out)
    monkeypatch.setattr(C, 'code_commit', lambda: 'b' * 40)
    monkeypatch.setattr(C, 'input_specs', lambda school: {str(local.evidence): dict(content=True)})
    def git_only(argv, **kwargs):
        assert argv[0] == 'git'
        if 'status' in argv:
            output = ''
        elif 'diff' in argv:
            output = 'docs/RUNBOOK.md\n'
        else:
            assert 'show' in argv
            output = 'def worker(): return 1'
        return SimpleNamespace(stdout=output)
    before = {name: (local.data / name).read_bytes() for name in C.OUTPUTS['build']}
    result = C.fork_audits('u', local.out, local.out.parent / 'audit-refresh', run=git_only)
    assert result['audit_refresh']['native_local'] == state['producer']
    assert result['audit_refresh']['native_terminal']['returncode'] == 0
    assert 'native_job' not in result['audit_refresh']
    assert before == {name: (local.data / name).read_bytes() for name in before}
