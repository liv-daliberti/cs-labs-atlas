"""School closeout prevents moving-input reviews and resumes expensive work safely."""
import json
from types import SimpleNamespace

import pytest

import school_closeout as C


@pytest.fixture
def case(tmp_path, monkeypatch):
    data, out = tmp_path / 'data', tmp_path / 'run'
    data.mkdir(); out.mkdir()
    evidence = data / 'reviewed.json'
    evidence.write_text('{"approved": true}')
    monkeypatch.setattr(C.P, 'CODE', data)
    monkeypatch.setattr(C.P, 'HIERARCHY', data / 'hierarchy')
    monkeypatch.setattr(C.P, 'SCHOOL_CONFIGS', data / 'schools')
    monkeypatch.setattr(C.P, 'data', lambda name, *a: data / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, *a: data / name)
    monkeypatch.setattr(C, 'code_commit', lambda: 'a' * 40)
    monkeypatch.setattr(C, 'maintenance_home_findings', lambda school: ([], {}))
    monkeypatch.setenv('SLURM_JOB_ID', '123')
    seal = dict(school='u', code_commit='a' * 40, data_root=str(data), hierarchy=str(data / 'hierarchy'),
                school_configs=str(data / 'schools'), charter=None,
                inputs={str(evidence): dict(content=True, fingerprint=C.fingerprint(evidence))})
    C.write(out / 'inputs.json', seal)
    C.write(out / 'state.json', dict(status='sealed', phases=[], artifacts={}, submissions=[]))
    calls = []

    def run(argv, **kw):
        name = next(name for name, command in C.phases('u') if command == argv)
        calls.append(name)
        for output in C.OUTPUTS[name]:
            (data / output).write_text(json.dumps({'producer': name}))
        if name == 'build':
            C.write(data / 'report.json', {'provenance': {'code': {'commit': 'a' * 40, 'snapshot': True, 'dirty': False}}})
        return SimpleNamespace(returncode=0)

    return SimpleNamespace(data=data, out=out, evidence=evidence, run=run, calls=calls, seal=seal)


def passing(_school, stage):
    return dict(stage=int(stage), gate='pass', items=[])


def test_stage06_diagnosis_surfaces_home_failures_hidden_by_legacy_gates(monkeypatch):
    monkeypatch.setattr(C, 'maintenance_home_findings', lambda school: (
        ['PI: homes audit failed row is not fixed yet'], {'audit_homes_failed': 1}))
    board = C.stage_board('u', passing, through=6)
    home = next(row for row in board['stages'] if row['stage'] == 3)
    assert home['gate'] == 'fail' and not board['requested_ready']
    assert home['findings'] == ['PI: homes audit failed row is not fixed yet']


def test_stage06_finish_requires_home_audit_even_when_native_gates_pass(case, monkeypatch):
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    result = C.finish_stage06('u', case.out, passing,
                             precision_audit=lambda school: ([], {}),
                             home_audit=lambda school: (['homes audit stale'], {'audit_homes_sample': 50}))
    assert result['status'] == 'review_failed'
    assert result['final_gates']['3']['open'] == 1
    assert result['final_gates']['3']['maintenance_home_audit']['audit_homes_sample'] == 50


def terminal(job='123', state='COMPLETED', exit_code='0:0'):
    return lambda *a, **kw: SimpleNamespace(stdout=f'{job}|{state}|{exit_code}|\n')


def test_native_checks_all_prerequisite_gates_on_one_build(case):
    seen = []

    def gates(school, stage):
        seen.append(int(stage))
        return dict(stage=int(stage), gate='fail' if stage in ('5', '7') else 'pass', items=[f'finding {stage}'])

    state = C.worker('u', case.out, run=case.run, evaluate=gates)
    assert case.calls == list(C.OUTPUTS)
    assert seen == list(C.GATES)
    assert state['status'] == 'gate_failed'
    assert state['gates']['5']['items'] and state['gates']['7']['items']
    with pytest.raises(ValueError, match='incomplete'):
        C.certify('u', case.out, run=terminal())
    assert not (case.out / 'draw-original.json').exists()


@pytest.mark.parametrize('failed_stage', ['0', '1'])
def test_source_prerequisite_failure_spends_no_native_work_and_cannot_certify(case, failed_stage):
    seen = []

    def source_gap(school, stage):
        seen.append(stage)
        return dict(gate='fail' if stage == failed_stage else 'pass', items=['Original source gap'])

    state = C.worker('u', case.out, run=case.run, evaluate=source_gap)
    assert state['status'] == 'preflight_failed'
    assert seen == ['0', '1']  # Collect all source failures before stopping.
    assert case.calls == []
    assert not state['ready_for_reviews']
    assert not list(case.out.glob('*.log'))
    with pytest.raises(ValueError, match='incomplete'):
        C.certify('u', case.out, run=terminal())
    with pytest.raises(ValueError, match='complete'):
        C.submission_available(state)


def test_source_preflight_reports_both_missing_sources_and_measurement_errors():
    def broken(school, stage):
        if stage == '0':
            raise FileNotFoundError('host inventory absent')
        return dict(gate='fail', items=['AIR2021 missing'])

    sources = C.source_preflight('u', broken)
    assert 'host inventory absent' in sources['0']['items'][0]
    assert sources['1']['items'] == ['AIR2021 missing']


def test_source_failure_prevents_sealing_before_repair_hashing_or_directory_creation(tmp_path, monkeypatch):
    import school_config as S
    from pihier import preflight
    monkeypatch.setattr(S, 'get', lambda school: {'status': 'onboarding'})
    monkeypatch.setattr(preflight, 'check', lambda school: None)
    monkeypatch.setattr(C, 'source_preflight', lambda school: {'0': {'gate': 'pass'}, '1': {'gate': 'fail'}})
    monkeypatch.setattr(C, 'repair_cases', lambda *a: pytest.fail('Hashed repairs despite known source failure'))
    out = tmp_path / 'must-not-exist'
    with pytest.raises(ValueError, match='Source prerequisites fail at stages 1'):
        C.seal_run('u', out, tmp_path / 'repairs.json')
    assert not out.exists()


def test_downstream_gate_pass_never_hides_transitive_prerequisite_failure():
    board = C.stage_board('u', lambda school, stage: dict(gate='fail' if stage == '1' else 'pass', items=[]))
    assert board['next_stage'] == 1
    assert not board['native_ready'] and not board['research_ready']
    for stage in range(2, 11):
        assert board['stages'][stage]['gate'] == 'pass'
        assert board['stages'][stage]['status'] == 'waiting'
        assert board['stages'][stage]['blocked_by']


def test_worker_accepts_only_evaluator_authorized_waiver_and_preserves_it(case):
    def waived(school, stage):
        return dict(gate='waived' if stage == '1' else 'pass', items=['exact authorized source exception'] if stage == '1' else [])

    state = C.worker('u', case.out, run=case.run, evaluate=waived)
    assert state['status'] == 'awaiting_completion'
    assert state['gates']['1']['gate'] == 'waived'
    assert case.calls == list(C.OUTPUTS)


def test_late_phase_failure_resumes_without_rebuilding(case):
    def fail_diagnosis(argv, **kw):
        if 'link_diagnosis.py' in argv[1]:
            return SimpleNamespace(returncode=9)
        return case.run(argv, **kw)

    assert C.worker('u', case.out, run=fail_diagnosis, evaluate=passing)['status'] == 'phase_failed'
    assert case.calls == ['build', 'copies', 'ledger']
    assert C.worker('u', case.out, run=case.run, evaluate=passing)['status'] == 'awaiting_completion'
    assert case.calls == list(C.OUTPUTS)


def test_stale_or_dirty_builder_provenance_cannot_certify_a_new_build(case):
    def stale_report(argv, **kw):
        result = case.run(argv, **kw)
        if 'pi_hierarchy.py' in argv[1]:
            C.write(case.data / 'report.json', {'provenance': {'code': {'commit': 'old', 'snapshot': True}}})
        return result

    with pytest.raises(ValueError, match='Builder provenance differs'):
        C.worker('u', case.out, run=stale_report, evaluate=passing)
    assert case.calls == ['build']


def test_one_broken_gate_still_reports_other_gate_findings(case):
    seen = []

    def broken(school, stage):
        seen.append(stage)
        if stage == '3':
            raise ValueError('malformed website register')
        return passing(school, stage)

    state = C.worker('u', case.out, run=case.run, evaluate=broken)
    assert seen == [str(n) for n in C.GATES]
    assert state['status'] == 'gate_failed' and 'malformed website register' in state['gates']['3']['items'][0]


def test_changed_reviewed_content_blocks_any_new_native_work(case):
    case.evidence.write_text('{"approved":false}')
    with pytest.raises(ValueError, match='Inputs changed'):
        C.worker('u', case.out, run=case.run, evaluate=passing)
    assert case.calls == []


def test_missing_optional_input_added_after_seal_is_detected(case):
    optional = case.data / 'optional.json'
    case.seal['inputs'][str(optional)] = dict(content=True, fingerprint=None)
    optional.write_text('{}')
    assert str(optional) in C.changed_inputs(case.seal)


def test_snapshot_charter_location_can_change_but_its_bytes_cannot(case, monkeypatch):
    original = case.data / 'schools/u.toml'
    original.parent.mkdir()
    original.write_text('key="u"')
    case.seal['charter'] = C.fingerprint(original)
    C.write(case.out / 'inputs.json', case.seal)
    snapshot = case.data / 'snapshot/schools'
    snapshot.mkdir(parents=True)
    (snapshot / 'u.toml').write_bytes(original.read_bytes())
    monkeypatch.setattr(C.P, 'SCHOOL_CONFIGS', snapshot)
    C.validate_seal('u', case.out)
    (snapshot / 'u.toml').write_text('key="different"')
    with pytest.raises(ValueError, match='charter differs'):
        C.validate_seal('u', case.out)


def test_changed_artifact_restarts_at_its_producer(case):
    C.worker('u', case.out, run=case.run, evaluate=passing)
    state = C.read(case.out / 'state.json')
    (case.data / 'link-diagnosis.json').write_text('changed')
    assert C.resume_index(state) == 3
    with pytest.raises(ValueError):
        C.certify('u', case.out, run=terminal())
    C.worker('u', case.out, run=case.run, evaluate=passing)
    assert case.calls.count('build') == 1
    assert case.calls.count('diagnose') == 2


@pytest.mark.parametrize('state,exit_code', [('RUNNING', '0:0'), ('FAILED', '1:0'), ('COMPLETED', '1:0')])
def test_review_certification_requires_actual_terminal_success(case, state, exit_code):
    C.worker('u', case.out, run=case.run, evaluate=passing)
    with pytest.raises(ValueError, match='not completed successfully'):
        C.certify('u', case.out, run=terminal(state=state, exit_code=exit_code))
    assert not C.read(case.out / 'state.json')['ready_for_reviews']


def test_successful_certification_is_bound_to_exact_job_and_outputs(case):
    C.worker('u', case.out, run=case.run, evaluate=passing)
    with pytest.raises(ValueError):
        C.certify('u', case.out, run=terminal(job='999'))
    ready = C.certify('u', case.out, run=terminal())
    assert ready['ready_for_reviews'] and ready['slurm'] == ['123', 'COMPLETED', '0:0']


def test_draw_once_preserves_failed_prior_draw_and_never_rotates(case, monkeypatch):
    import student_recall as R
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    prior = {'binds': {'old': 'hash'}, 'result': 'failed'}
    C.write(case.data / 'student-recall-check.json', prior)
    calls = []
    monkeypatch.setattr(R, 'bindings', lambda school: {'new': 'hash'})
    monkeypatch.setattr(R, 'draw', lambda school, drawn_by: calls.append((school, drawn_by)) or {'seed': 123, 'sample': [1, 2]})
    first = C.draw_once('u', case.out, 'drawer')
    assert C.draw_once('u', case.out, 'other') == first
    assert calls == [('u', 'drawer')]
    assert C.read(case.out / 'prior-recall.json') == prior
    C.write(case.out / 'draw-original.json', {'seed': 999, 'sample': [7]})
    with pytest.raises(ValueError, match='Original review draw changed'):
        C.draw_once('u', case.out, 'other')


def test_duplicate_submission_refused_but_timeout_can_resume():
    state = dict(status='running', submissions=[{'closeout': '123'}])
    for scheduler_state in ('PENDING', 'RUNNING', 'COMPLETED'):
        with pytest.raises(ValueError, match='no duplicate'):
            C.submission_available(state, run=terminal(state=scheduler_state))
    C.submission_available(state, run=terminal(state='TIMEOUT', exit_code='0:15'))


def test_repair_batch_requires_every_existing_review_receipt(tmp_path):
    receipt = tmp_path / 'approved.json'
    receipt.write_text('{"reviewed":true}')
    board = tmp_path / 'repairs.json'
    data = dict(school='u', cases=[dict(id='dates', status='open')])
    C.write(board, data)
    with pytest.raises(ValueError, match='Finish the repair batch'):
        C.repair_cases(board, 'u')
    data['cases'][0].update(status='resolved', receipt=dict(path=str(receipt), sha256=C.fingerprint(receipt)['sha256']))
    C.write(board, data)
    assert C.repair_cases(board, 'u') == data
    receipt.write_text('changed')
    with pytest.raises(ValueError, match='receipt missing or changed'):
        C.repair_cases(board, 'u')


def test_single_run_lock_prevents_two_writers(case):
    with C.locked(case.out):
        with pytest.raises(ValueError, match='Another closeout'):
            with C.locked(case.out):
                pytest.fail('second writer entered')


@pytest.mark.parametrize('name', ['census-faculty.json', 'census-faculty-hierarchy.json',
                                 'collection.json.gz', 'listings.json', 'coverage.json',
                                 'dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz',
                                 'labpage-pubs.jsonl.gz', 'hosts.json'])
@pytest.mark.parametrize('initially_present', [True, False])
def test_changed_or_new_upstream_input_refuses_work_before_build(case, monkeypatch, name, initially_present):
    monkeypatch.setattr(C.P, 'SITE_DATA', case.data / 'site')
    upstream = case.data / name
    if initially_present:
        upstream.write_text('old source population')
    specs = C.input_specs('u')
    assert str(upstream) in specs and specs[str(upstream)]['content']
    # Stage-3 home evidence is also captured as an artifact, but remains an
    # immutable pre-build input; the PI builder does not write this evidence.
    products = set(C.OUTPUTS['build']) - {'home-departments-school.json'}
    assert all(str(case.data / output) not in specs for output in products)
    assert str(case.data / 'home-departments-school.json') in specs
    case.seal['inputs'] = {path: dict(spec, fingerprint=C.fingerprint(path, spec['content']))
                           for path, spec in specs.items()}
    C.write(case.out / 'inputs.json', case.seal)
    upstream.write_text('new source population')
    with pytest.raises(ValueError, match='Inputs changed'):
        C.worker('u', case.out, run=case.run, evaluate=passing)
    assert not case.calls


def test_native_outputs_use_registered_school_products():
    registry = {name: (kind, flat) for name, kind, flat, _ in C.P.DATA_FILES}
    for name in C.OUTPUTS['build']:
        kind, flat = registry[name]
        assert kind == 'derived' and '{school}' in flat
    assert 'home-departments-school.json' in C.OUTPUTS['build']
    assert 'home-departments.json' not in C.OUTPUTS['build']


def test_stage_three_homes_are_frozen_before_build_and_recorded_as_artifacts(case):
    home = case.data / 'home-departments-school.json'
    shared = case.data / 'home-departments.json'
    specs = C.input_specs('u')
    assert specs[str(home)] == specs[str(shared)] == dict(content=True)
    assert shared.name not in C.OUTPUTS['build']
    home.write_text('[{"name":"PI","home_department":"CS"}]')
    case.seal['inputs'][str(home)] = dict(content=True, fingerprint=C.fingerprint(home))
    C.write(case.out / 'inputs.json', case.seal)
    home.write_text('[{"name":"PI","home_department":"EE"}]')
    with pytest.raises(ValueError, match='Inputs changed'):
        C.worker('u', case.out, run=case.run, evaluate=passing)
    assert case.calls == []


def test_stage06_board_measures_only_requested_gates():
    seen = []

    def measured(school, stage):
        seen.append(int(stage))
        return passing(school, stage)

    board = C.stage_board('u', measured, through=6)
    assert seen == list(range(7))
    assert board['requested_ready']
    assert not board['research_ready']


def test_stage06_worker_preserves_native_skips_downstream_work_and_requires_fresh_reviews(case, monkeypatch):
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    old_students = b'{"old":[]}'
    (case.data / 'students.json').write_bytes(old_students)
    C.write(case.out / 'inputs.json', case.seal)

    def pending_review(school, stage):
        return dict(gate='fail' if stage == '6' else 'pass', open=2 if stage == '6' else 0,
                    items=['Fresh precision and recall required'] if stage == '6' else [])

    state = C.worker('u', case.out, run=case.run, evaluate=pending_review)
    assert case.calls == ['build', 'diagnose', 'students']
    assert (case.out / 'native-before/students.json').read_bytes() == old_students
    assert state['native_builds'] == 1
    assert state['status'] == 'awaiting_completion'
    assert state['gates']['6']['gate'] == 'fail'
    C.certify('u', case.out, run=terminal())
    failed = C.finish_stage06('u', case.out, pending_review, precision_audit=lambda school: ([], {}))
    assert failed['status'] == 'review_failed'
    assert failed['metrics']['remaining_requirements'] == 2
    completed = C.finish_stage06('u', case.out, passing, precision_audit=lambda school: ([], {}))
    assert completed['status'] == 'ready_for_promotion'
    assert completed['metrics']['remaining_requirements'] == 0
    assert not completed['metrics']['canonical_promoted']
    assert case.calls == ['build', 'diagnose', 'students']


def test_stage06_cannot_build_through_a_canonical_output_symlink(tmp_path, monkeypatch):
    data = tmp_path / 'private'
    data.mkdir()
    canonical = tmp_path / 'canonical'
    canonical.mkdir()
    (data / 'students.json').symlink_to(canonical / 'students.json')
    monkeypatch.setattr(C.P, 'CODE', data)
    monkeypatch.setattr(C.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(C.P, 'data', lambda name, *args: data / name)
    with pytest.raises(ValueError, match='all resolve inside'):
        C.private_stage06_outputs('u')
    assert not list(canonical.iterdir())


def test_stage06_finish_refuses_authorized_waivers_instead_of_calling_them_passes(case, monkeypatch):
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())

    def waived(school, stage):
        return dict(gate='waived' if stage == '4' else 'pass', open=0, items=[])

    assert C.finish_stage06('u', case.out, waived, precision_audit=lambda school: ([], {}))['status'] == 'review_failed'


def test_stage06_seal_accepts_a_released_school_only_in_private_target_scope(tmp_path, monkeypatch):
    import school_config as S
    from pihier import preflight
    data = tmp_path / 'private'
    data.mkdir()
    monkeypatch.setattr(C.P, 'CODE', data)
    monkeypatch.setattr(C.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(C.P, 'data', lambda name, *args: data / name)
    monkeypatch.setattr(S, 'get', lambda school: {'status': 'released'})
    monkeypatch.setattr(preflight, 'check', lambda school: None)
    monkeypatch.setattr(C, 'source_preflight', lambda school: {'0': {'gate': 'pass'}, '1': {'gate': 'pass'}})
    monkeypatch.setattr(C, 'maintenance_input_findings', lambda school: [])
    monkeypatch.setattr(C, 'repair_cases', lambda *args: {'school': 'u', 'cases': []})
    monkeypatch.setattr(C, 'input_specs', lambda school: {})
    monkeypatch.setattr(C.subprocess, 'check_output', lambda *args, **kwargs: '')
    monkeypatch.setattr(C, 'code_commit', lambda: 'a' * 40)
    with pytest.raises(ValueError, match='only onboarding'):
        C.seal_run('u', tmp_path / 'default', tmp_path / 'repairs.json')
    seal = C.seal_run('u', tmp_path / 'scoped', tmp_path / 'repairs.json', through=6)
    assert seal['through'] == 6 and seal['scope_frozen']


@pytest.fixture
def maintenance_sources(tmp_path, monkeypatch):
    import stage_gate as G
    import school_config as S
    from pihier import preflight
    data = tmp_path / 'private'
    data.mkdir()
    monkeypatch.setattr(C.P, 'CODE', data)
    monkeypatch.setattr(C.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(C.P, 'data', lambda name, *args: data / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, *args: data / name)
    monkeypatch.setattr(S, 'get', lambda school: {'status': 'released', 'departments': [{'name': 'Computing'}]})
    basis = dict(url='https://example.test/people', sha256='a' * 64, quote='Named faculty')
    monkeypatch.setattr(G, 'pis_of', lambda school: [dict(name=n, pi_basis=basis) for n in ('A', 'B')])
    monkeypatch.setattr(preflight, 'check', lambda school: None)
    monkeypatch.setattr(C, 'source_preflight', lambda school: {'0': {'gate': 'pass'}, '1': {'gate': 'pass'}})
    homes = [dict(name=n, status='accepted', home_department='Computing', also=[], evidence=basis) for n in ('A', 'B')]
    C.write(data / 'home-departments-school.json', homes)
    return SimpleNamespace(data=data, homes=homes)


def test_stage06_seal_rejects_unknown_home_unit_before_creating_run(maintenance_sources, tmp_path, monkeypatch):
    f = maintenance_sources
    f.homes[0]['home_department'] = 'Unregistered clinical department'
    C.write(f.data / 'home-departments-school.json', f.homes)
    monkeypatch.setattr(C, 'repair_cases', lambda *a: pytest.fail('Reached sealing despite known source error'))
    out = tmp_path / 'native'
    with pytest.raises(ValueError, match='Unregistered clinical department'):
        C.seal_run('u', out, tmp_path / 'repairs.json', through=6)
    assert not out.exists()


def test_stage06_seal_rejects_incomplete_home_audit_before_creating_run(maintenance_sources, tmp_path, monkeypatch):
    import stage_audit as A
    A.draw('u', 'homes', 'source-worker')
    A.record('u', 'homes', 'independent-reviewer', [dict(name='A', verdict='pass', evidence='Read actual source')])
    monkeypatch.setattr(C, 'repair_cases', lambda *a: pytest.fail('Reached sealing despite incomplete audit'))
    out = tmp_path / 'native'
    with pytest.raises(ValueError, match='verdicts do not cover exactly'):
        C.seal_run('u', out, tmp_path / 'repairs.json', through=6)
    assert not out.exists()


def test_complete_registered_homes_pass_same_pre_native_checks(maintenance_sources):
    import stage_audit as A
    A.draw('u', 'homes', 'source-worker')
    A.record('u', 'homes', 'independent-reviewer',
             [dict(name=n, verdict='pass', evidence='Read actual source') for n in ('A', 'B')])
    assert C.maintenance_input_findings('u') == []


def test_explicit_stage06_preflight_checks_sealed_sources(maintenance_sources, monkeypatch):
    from pihier import preflight
    monkeypatch.setattr(preflight, 'problems', lambda school: [])
    monkeypatch.setattr(C, 'evidence_view_findings', lambda school: [])
    assert C.environment_preflight('u')['ready']
    result = C.environment_preflight('u', through=6)
    assert not result['ready'] and result['maintenance_inputs_checked']
    assert any('audit missing' in item for item in result['findings'])


@pytest.mark.parametrize('body', [None, '{not json'])
def test_stage06_preflight_reports_unreadable_homes_as_findings(maintenance_sources, monkeypatch, body):
    from pihier import preflight
    path = maintenance_sources.data / 'home-departments-school.json'
    if body is None:
        path.unlink()
    else:
        path.write_text(body)
    monkeypatch.setattr(preflight, 'problems', lambda school: [(path, 'missing or malformed home source')])
    monkeypatch.setattr(C, 'evidence_view_findings', lambda school: [])
    result = C.environment_preflight('u', through=6)
    assert not result['ready'] and result['maintenance_inputs_checked']
    assert any('cannot read home-department source' in item for item in result['findings'])


def test_environment_preflight_catches_the_three_expensive_suite_setup_failures(tmp_path, monkeypatch):
    import data_dictionary
    from pihier import preflight
    code = tmp_path / 'code'
    (code / 'docs').mkdir(parents=True)
    (code / 'docs/DATA-DICTIONARY.md').write_text('stale')
    monkeypatch.setattr(C, 'CODE', code)
    monkeypatch.setattr(C.P, 'CODE', tmp_path / 'data')
    monkeypatch.setattr(preflight, 'problems', lambda school: [])
    monkeypatch.setattr(C.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(returncode=128, stdout=''))
    monkeypatch.setattr(data_dictionary, 'render', lambda schemas: 'current')
    result = C.environment_preflight('u', tests=True)
    assert not result['ready']
    assert len(result['findings']) == 3
    assert any('Git checkout' in value for value in result['findings'])
    assert any('dictionary' in value for value in result['findings'])
    assert any('lexicon' in value for value in result['findings'])


def test_store_view_drift_stops_sealing_before_repairs_or_native_work(tmp_path, monkeypatch):
    import evidence_store as E
    import school_config as S
    from pihier import preflight
    candidate = tmp_path / 'candidate'
    monkeypatch.setattr(C.P, 'CODE', candidate)
    monkeypatch.setattr(S, 'get', lambda school: {'status': 'onboarding'})
    monkeypatch.setattr(preflight, 'check', lambda school: None)
    monkeypatch.setattr(preflight, 'problems', lambda school: [])
    monkeypatch.setattr(E, 'source_of', lambda school: 'store')
    seen = []

    def drift(school, root=None):
        seen.append((school, root))
        return ['labpage-evidence.json differs: candidate has one group, source has 347']

    monkeypatch.setattr(E, 'check_view', drift)
    monkeypatch.setattr(C, 'source_preflight', lambda school: pytest.fail('Checked gates despite known source drift'))
    monkeypatch.setattr(C, 'repair_cases', lambda *args: pytest.fail('Hashed repairs despite known source drift'))
    result = C.environment_preflight('cmu')
    assert not result['ready'] and '347' in result['findings'][0]
    directory = tmp_path / 'run'
    with pytest.raises(ValueError, match='reconcile and review'):
        C.seal_run('cmu', directory, tmp_path / 'repairs.json')
    assert seen == [('cmu', candidate), ('cmu', candidate)]
    assert not directory.exists()


def test_json_sourced_preflight_does_not_require_an_evidence_store(monkeypatch):
    import evidence_store as E
    monkeypatch.setattr(E, 'source_of', lambda school: 'json')
    monkeypatch.setattr(E, 'check_view', lambda *args, **kwargs: pytest.fail('JSON source needs no store'))
    assert C.evidence_view_findings('u') == []


def test_stage06_draw_refuses_to_write_a_canonical_audit_store(case, monkeypatch):
    import evidence_store as E
    import stage_audit as A
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    monkeypatch.delenv('CS_ATLAS_EVIDENCE_DIR', raising=False)
    monkeypatch.setattr(E, 'source_of', lambda school: 'store')
    monkeypatch.setattr(E, 'store_path', lambda school: case.data / 'canonical-evidence.sqlite')
    monkeypatch.setattr(A, 'draw', lambda *args, **kwargs: pytest.fail('Must not draw into canonical evidence'))
    with pytest.raises(ValueError, match='private evidence-store copy'):
        C.draw_once('u', case.out, 'preparer')
    assert not (case.out / 'draw-original.json').exists()


def test_stage06_repaired_population_keeps_precision_seed_but_carries_no_verdicts(case, monkeypatch):
    import evidence_store as E
    import stage_audit as A
    import student_recall as R
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    population = {f'PI | member{i}': ('repaired' if i == 3 else 'unchanged', {}) for i in range(60)}
    old_population = {key: ('wrong' if key == 'PI | member3' else value[0]) for key, value in population.items()}
    old = dict(seed='precommitted', population=old_population, n=50, reviewer='independent', verdicts=[{'verdict': 'fail'}])
    saved = []
    monkeypatch.setattr(E, 'source_of', lambda school: 'json')
    monkeypatch.setattr(A, 'population', lambda *args: population)
    monkeypatch.setattr(A, 'load', lambda *args: old)
    monkeypatch.setattr(A, 'save', lambda school, cls, doc: saved.append(doc))
    monkeypatch.setattr(R, 'draw', lambda school, drawn_by: dict(sample=[1], seed=123))
    C.draw_once('u', case.out, 'preparer')
    fresh = C.read(case.out / 'precision-original.json')
    assert fresh['seed'] == old['seed']
    assert fresh['population'] == {key: value[0] for key, value in population.items()}
    assert fresh['sample'] == A.drawn_sample('u', 'students', fresh['population'], 50, old['seed'])
    assert fresh['reviewer'] is None and fresh['verdicts'] == []
    assert saved == [fresh]


def test_stage06_finish_collects_all_gates_when_one_cannot_be_measured(case, monkeypatch):
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    seen = []

    def missing(school, stage):
        seen.append(stage)
        if stage == '3':
            raise FileNotFoundError('Current lab evidence missing')
        return passing(school, stage)

    state = C.finish_stage06('u', case.out, missing, precision_audit=lambda school: ([], {}))
    assert seen == [str(n) for n in range(7)]
    assert state['status'] == 'review_failed'
    assert 'Current lab evidence missing' in state['final_gates']['3']['items'][0]


def test_stage06_released_gate_pass_cannot_hide_an_unfixed_precision_failure(case, monkeypatch):
    import stage_audit as A
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    original = case.out / 'precision-original.json'
    draw = dict(population={'PI | member': 'fingerprint'}, sample=['PI | member'], sample_hash='sample', seed='seed', worker='preparer', n=50)
    C.write(original, draw)
    state = C.read(case.out / 'state.json')
    state['precision_draw_fingerprint'] = C.fingerprint(original)
    C.write(case.out / 'state.json', state)
    monkeypatch.setattr(A, 'load', lambda *args: dict(draw, reviewer='independent'))
    monkeypatch.setattr(A, 'findings', lambda *args: (['PI: students audit failed row is not fixed'], {'audit_students_failed': 1}))
    result = C.finish_stage06('u', case.out, passing)
    assert result['status'] == 'review_failed'
    assert result['final_gates']['6']['gate'] == 'fail'
    assert result['metrics']['remaining_requirements'] == 1
    def already_reported(school, stage):
        return dict(gate='fail', open=1, items=['PI: students audit failed row is not fixed']) if stage == '6' else passing(school, stage)
    assert C.finish_stage06('u', case.out, already_reported)['metrics']['remaining_requirements'] == 1
    monkeypatch.setattr(A, 'load', lambda *args: dict(draw, seed='different'))
    assert 'does not bind' in C.maintenance_precision_findings('u', case.out, state)[0][0]


def test_stage06_finish_requires_its_fixed_precision_draw_even_if_all_global_gates_pass(case, monkeypatch):
    monkeypatch.setattr(C.P, 'SCRATCH', case.data.parent)
    case.seal['through'] = 6
    C.write(case.out / 'inputs.json', case.seal)
    C.worker('u', case.out, run=case.run, evaluate=passing)
    C.certify('u', case.out, run=terminal())
    assert C.finish_stage06('u', case.out, passing)['status'] == 'review_failed'
