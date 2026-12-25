import copy
import json

import pytest

import native_student_acceptance as N
import school_closeout as C
import stage_gate as G

ACTUAL_VALIDATE_SEAL = C.validate_seal
ACTUAL_PRIVATE_OUTPUTS = C.private_stage06_outputs


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    paths = {}

    def data(name, school=None):
        return paths.setdefault(name, tmp_path / name)

    monkeypatch.setattr(N.P, 'data', data)
    students = {'PI': [dict(person=f'person:{i}', name=f'Student {i}', roles=['phd'],
                            relations=[dict(type='advising', years=[2026])]) for i in range(40)]}
    data('students.json').write_text(json.dumps(students))
    data('pis.json').write_text(json.dumps([dict(pi='PI', periods=[dict(start='2026', end='2026')])]))
    source = tmp_path / 'actual-original.html'
    source.write_text('<h1>PI doctoral students</h1>')
    directory = tmp_path / 'run'
    directory.mkdir()
    seal = dict(school='cambridge', through=6, code_commit='1' * 40)
    C.write(directory / 'inputs.json', seal)
    artifacts = {name: dict(path=str(data(name)), **C.fingerprint(data(name)))
                 for name in ('students.json', 'pis.json')}
    state = dict(status='review_ready', ready_for_reviews=True, job='123', slurm=['123', 'COMPLETED', '0:0'],
                 phase_names=['build', 'diagnose', 'students'], phases=['build', 'diagnose', 'students'], artifacts=artifacts,
                 gates={str(i): dict(gate='pass', open=0, items=[], unwaived_items=[], waived_items=[]) for i in range(6)})
    C.write(directory / 'state.json', state)
    monkeypatch.setattr(C, 'validate_seal', lambda school, run_dir: seal)
    monkeypatch.setattr(C, 'private_stage06_outputs', lambda school: None)
    return dict(data=data, directory=directory, source=source, state=state, seal=seal)


def drawn(candidate):
    return N.draw('cambridge', candidate['directory'], 'producer-drawer')


def review(candidate, draw):
    return dict(kind=N.KIND, school='cambridge', round=draw['round'], reviewer='independent-reviewer',
                filled_by='source-filler', draw_sha256=draw['event_sha256'], source_holds=[],
                verdicts=[dict(id=key, membership='pass', role_year='pass', evidence='Read actual original and its whole section',
                               originals=[dict(url='https://owned.example/people', path=str(candidate['source']),
                                               sha256=N.file_hash(candidate['source']))]) for key in draw['sample']])


def test_fixed_draw_resume_full_bindings_and_independent_gate(candidate):
    first = drawn(candidate)
    before = N.ledger_path('cambridge').read_bytes()
    assert drawn(candidate) == first
    assert N.ledger_path('cambridge').read_bytes() == before
    assert len(first['sample']) == 30
    result = N.record(review(candidate, first))
    assert result['accepted'] and N.findings('cambridge') == []
    assert N.load('cambridge')['events'][0] == first
    assert not candidate['data']('labpage-additions.json').exists()
    assert not candidate['data']('labpage-acceptance.json').exists()
    assert G.acceptance_gate('cambridge', 'students') == []


@pytest.mark.parametrize('field', ['students.json', 'pis.json'])
def test_new_native_bytes_invalidate_acceptance(candidate, field):
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    path = candidate['data'](field)
    path.write_bytes(path.read_bytes() + b' ')
    assert 'stale' in N.findings('cambridge')[0]


@pytest.mark.parametrize('status', ['RUNNING', 'FAILED'])
def test_uncertified_or_failed_producer_cannot_draw(candidate, status):
    state = candidate['state']
    state['slurm'][1] = status
    C.write(candidate['directory'] / 'state.json', state)
    with pytest.raises(ValueError, match='certified Slurm'):
        drawn(candidate)
    assert not N.ledger_path('cambridge').exists()


@pytest.mark.parametrize('failure', ['missing', 'fail', 'waiver', 'missing_open', 'unwaived', 'items'])
def test_native_kind_cannot_waive_source_prerequisites(candidate, failure):
    state = candidate['state']
    if failure == 'missing': state['gates'].pop('5')
    elif failure == 'fail': state['gates']['5']['gate'] = 'fail'
    elif failure == 'missing_open': state['gates']['5'].pop('open')
    elif failure == 'unwaived': state['gates']['5']['unwaived_items'] = ['Unresolved source finding']
    elif failure == 'items': state['gates']['5']['items'] = ['Contradictory visible finding']
    else: state['gates']['5']['waiver'] = 'not permitted'
    C.write(candidate['directory'] / 'state.json', state)
    with pytest.raises(ValueError, match='stages0-5'):
        drawn(candidate)


def test_nonempty_lp_pool_cannot_be_displaced(candidate):
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    candidate['data']('labpage-additions.json').write_text(json.dumps(dict(students=[dict(name='LP student')])))
    assert N.findings('cambridge')
    assert G.acceptance_gate('cambridge', 'students')
    with pytest.raises(ValueError, match='Nonempty LP'):
        drawn(candidate)


@pytest.mark.parametrize('who', ['producer-drawer', ' PRODUCER-DRAWER ', 'source-filler'])
def test_reviewer_must_differ_from_drawer_and_filler(candidate, who):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    spec['reviewer'] = who
    with pytest.raises(ValueError, match='differ'):
        N.record(spec)


@pytest.mark.parametrize('change', ['missing', 'duplicate', 'reorder', 'draw_hash', 'source_hash', 'source_missing'])
def test_sample_source_or_draw_mutations_fail_closed(candidate, change):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    if change == 'missing': spec['verdicts'].pop()
    elif change == 'duplicate': spec['verdicts'][1] = copy.deepcopy(spec['verdicts'][0])
    elif change == 'reorder': spec['verdicts'].reverse()
    elif change == 'draw_hash': spec['draw_sha256'] = 'f' * 64
    elif change == 'source_hash': spec['verdicts'][0]['originals'][0]['sha256'] = 'f' * 64
    else: candidate['source'].unlink()
    with pytest.raises((ValueError, OSError)):
        N.record(spec)
    assert len(N.load('cambridge')['events']) == 1


@pytest.mark.parametrize('url', ['', 'not-a-url', 'ftp://owned.example/file', 'file:///retained/file',
                                 'http:/missing-host', 'https://', 'https://bad host/file',
                                 '\nhttps://owned.example/file', 'https://[broken'])
def test_source_bindings_require_real_http_url_and_hostname(candidate, url):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    spec['verdicts'][0]['originals'][0]['url'] = url
    with pytest.raises(ValueError, match='Original source URL'):
        N.review_result(sample, spec, check_originals=False)


@pytest.mark.parametrize('sha', ['A' * 64, 'g' * 64, '0' * 63, '0' * 65])
def test_source_bindings_require_exact_lowercase_hex_sha(candidate, sha):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    spec['verdicts'][0]['originals'][0]['sha256'] = sha
    with pytest.raises(ValueError, match='Original source URL'):
        N.review_result(sample, spec, check_originals=False)


def test_error_bars_and_source_correctness_are_separate(candidate):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    for item in spec['verdicts'][:3]: item['membership'] = 'doubtful'
    result = N.review_result(sample, spec)
    assert result['membership_score'] == 1.5 and result['accepted']
    spec['verdicts'][3]['membership'] = 'doubtful'
    assert not N.review_result(sample, spec)['numerical_pass']
    spec = review(candidate, sample)
    spec['verdicts'][0]['role_year'] = 'fail'
    result = N.review_result(sample, spec)
    assert result['numerical_pass'] and not result['source_application_approved']
    spec = review(candidate, sample)
    spec['source_holds'] = ['Known unresolved source-correctness family']
    assert N.review_result(sample, spec)['numerical_pass'] and not N.review_result(sample, spec)['accepted']
    spec['verdicts'][0]['membership'] = 'hold'
    assert not N.review_result(sample, spec)['accepted']


def test_judged_round_and_original_draw_are_immutable(candidate):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    first = N.record(spec)
    before = N.ledger_path('cambridge').read_bytes()
    assert N.record(spec) == first and N.ledger_path('cambridge').read_bytes() == before
    spec['verdicts'][0]['evidence'] = 'Changed judgment'
    with pytest.raises(ValueError, match='immutable'):
        N.record(spec)
    with pytest.raises(ValueError, match='genuinely changed'):
        drawn(candidate)
    assert N.load('cambridge')['events'][0] == sample


def test_twenty_total_rounds_including_prior_lp_history(candidate):
    history = dict(rounds=[dict(round=i, students=dict(sampled=30), result='failed') for i in range(1, 21)])
    candidate['data']('labpage-handcheck.json').write_text(json.dumps(history))
    with pytest.raises(ValueError, match='limit'):
        drawn(candidate)
    assert json.loads(candidate['data']('labpage-handcheck.json').read_text()) == history


def test_prior_history_preserved_and_next_round_counts_it(candidate):
    history = dict(rounds=[dict(round=i, students=dict(sampled=30), result='failed') for i in range(1, 4)])
    candidate['data']('labpage-handcheck.json').write_text(json.dumps(history))
    sample = drawn(candidate)
    assert sample['round'] == 4
    assert json.loads(candidate['data']('labpage-handcheck.json').read_text()) == history


def test_normal_acceptance_recorder_dispatches_native_kind(candidate):
    import labpage_audit as L
    sample = drawn(candidate)
    result = L.record_round(review(candidate, sample))
    assert result['accepted'] and result['result'] == 'pass'


def test_inline_lp_label_cannot_forge_native_kind_acceptance(candidate):
    import labpage_audit as L
    candidate['data']('labpage-acceptance.json').write_text(json.dumps(dict(students=dict(kind=N.KIND, accepted=True))))
    assert G.acceptance_gate('cambridge', 'students')
    with pytest.raises(ValueError, match='explicit native recorder'):
        L.record_round(dict(school='cambridge', acceptance=dict(students=dict(kind=N.KIND, accepted=True))))


def test_changed_native_gets_next_draw_preserving_prior_round(candidate):
    first = drawn(candidate)
    N.record(review(candidate, first))
    prior_events = copy.deepcopy(N.load('cambridge')['events'])
    path = candidate['data']('students.json')
    students = json.loads(path.read_text())
    students['PI'][0]['name'] = 'Corrected student name'
    path.write_text(json.dumps(students))
    directory = candidate['directory'].with_name('second-native-run')
    directory.mkdir()
    C.write(directory / 'inputs.json', candidate['seal'])
    state = copy.deepcopy(candidate['state'])
    state.update(job='124', slurm=['124', 'COMPLETED', '0:0'])
    state['artifacts']['students.json'] = dict(path=str(path), **C.fingerprint(path))
    C.write(directory / 'state.json', state)
    second = N.draw('cambridge', directory, 'producer-drawer')
    assert second['round'] == first['round'] + 1
    assert N.load('cambridge')['events'][:2] == prior_events
    assert second['population'] != first['population']
    assert not N.findings('cambridge') == []
    assert N.record(review(candidate, second))['accepted']
    assert N.load('cambridge')['events'][:2] == prior_events


@pytest.mark.parametrize('source_name', ['few-students-evidence.json', 'thesis-evidence.json', 'student-corrections.json',
                                         'labpage-additions.json', 'labpage-acceptance.json', 'labpage-handcheck.json'])
def test_post_certification_audits_preserve_seal_but_source_changes_do_not(candidate, monkeypatch, tmp_path, source_name):
    import stale_stages
    monkeypatch.setattr(stale_stages, 'native_upstream_paths', lambda school: [])
    monkeypatch.setattr(C.P, 'CODE', tmp_path)
    monkeypatch.setattr(C.P, 'HIERARCHY', tmp_path)
    monkeypatch.setattr(C.P, 'SCHOOL_CONFIGS', tmp_path / 'configs')
    C.P.SCHOOL_CONFIGS.mkdir()
    (C.P.SCHOOL_CONFIGS / 'cambridge.toml').write_text('key="cambridge"\n')
    monkeypatch.setattr(C, 'code_commit', lambda: '1' * 40)
    inputs = ('few-students-evidence.json', 'thesis-evidence.json', 'student-corrections.json',
              'labpage-additions.json', 'labpage-acceptance.json', 'labpage-handcheck.json')
    registered = {entry[0]: entry for entry in C.P.DATA_FILES}
    monkeypatch.setattr(C.P, 'DATA_FILES', [registered[name] for name in
                        inputs + ('audit-students.json', 'student-recall-check.json', N.NAME)])
    # Absent LP files stay absent: native acceptance cannot replace a real pool.
    candidate['data']('few-students-evidence.json').write_text('[]')
    specs = C.input_specs('cambridge')
    assert all(str(candidate['data'](name)) in specs for name in inputs)
    assert all(str(candidate['data'](name)) not in specs for name in ('audit-students.json', 'student-recall-check.json', N.NAME))
    seal = candidate['seal']
    seal.update(data_root=str(C.P.CODE), hierarchy=str(C.P.HIERARCHY),
                charter=C.fingerprint(C.P.SCHOOL_CONFIGS / 'cambridge.toml'),
                inputs={path: dict(config, fingerprint=C.fingerprint(path, config['content'])) for path, config in specs.items()})
    C.write(candidate['directory'] / 'inputs.json', seal)
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    candidate['data']('audit-students.json').write_text('{"final50":"independently judged"}')
    candidate['data']('student-recall-check.json').write_text('{"recall30":"independently judged"}')
    assert C.changed_inputs(seal) == []
    assert ACTUAL_VALIDATE_SEAL('cambridge', candidate['directory']) == seal
    candidate['data'](source_name).write_text('[{"new":"source repair"}]')
    with pytest.raises(ValueError, match='Inputs changed'):
        ACTUAL_VALIDATE_SEAL('cambridge', candidate['directory'])


def test_native_work_audit_cannot_escape_private_output_root(candidate, monkeypatch, tmp_path):
    monkeypatch.setattr(C.P, 'CODE', tmp_path)
    monkeypatch.setattr(C.P, 'SCRATCH', tmp_path.parent)
    ACTUAL_PRIVATE_OUTPUTS('cambridge')
    data = candidate['data']
    monkeypatch.setattr(C.P, 'data', lambda name, school=None: tmp_path.parent / 'outside-audit.json' if name == N.NAME else data(name, school))
    with pytest.raises(ValueError, match='private candidate'):
        ACTUAL_PRIVATE_OUTPUTS('cambridge')


def test_finished_audit_output_manifest_detects_changed_ledger(candidate, monkeypatch, tmp_path):
    monkeypatch.setattr(C, 'code_commit', lambda: '1' * 40)
    monkeypatch.setattr(C.P, 'CODE', tmp_path)
    monkeypatch.setattr(C.P, 'HIERARCHY', tmp_path)
    monkeypatch.setattr(C.P, 'SCHOOL_CONFIGS', tmp_path / 'configs')
    C.P.SCHOOL_CONFIGS.mkdir()
    (C.P.SCHOOL_CONFIGS / 'cambridge.toml').write_text('key="cambridge"\n')
    seal = candidate['seal']
    seal.update(data_root=str(C.P.CODE), hierarchy=str(C.P.HIERARCHY), inputs={},
                charter=C.fingerprint(C.P.SCHOOL_CONFIGS / 'cambridge.toml'))
    C.write(candidate['directory'] / 'inputs.json', seal)
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    state = candidate['state']
    path = N.ledger_path('cambridge')
    state.update(status='ready_for_promotion', audit_artifacts={N.NAME: dict(path=str(path), fingerprint=C.fingerprint(path))})
    C.write(candidate['directory'] / 'state.json', state)
    assert ACTUAL_VALIDATE_SEAL('cambridge', candidate['directory']) == seal
    path.write_bytes(path.read_bytes() + b' ')
    with pytest.raises(ValueError, match='Finished audit output changed'):
        ACTUAL_VALIDATE_SEAL('cambridge', candidate['directory'])


def test_history_tampering_or_duplicate_judgment_is_rejected(candidate):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    recorded = N.record(spec)
    doc = N.load('cambridge')
    doc['events'][0]['worker'] = 'different actor'
    N.ledger_path('cambridge').write_text(json.dumps(doc))
    assert N.findings('cambridge')
    doc['events'][0] = sample
    N.ledger_path('cambridge').write_text(json.dumps(doc))
    # Even an internally rehashed append cannot make a second review of a round.
    N.append('cambridge', doc, {k: v for k, v in recorded.items() if k not in ('event_sha256', 'previous_sha256', 'written_at')})
    with pytest.raises(ValueError, match='repeated'):
        N.load('cambridge')


def test_post_native_gate_never_invokes_source_producers(candidate, monkeypatch):
    from pihier import students
    sample = drawn(candidate)
    N.record(review(candidate, sample))

    def forbidden(*args, **kwargs):
        raise AssertionError('Read-only gate invoked a source producer')

    monkeypatch.setattr(students, 'researched', forbidden)
    monkeypatch.setattr(students, 'corrections', forbidden)
    monkeypatch.setattr(students, 'identity_review', forbidden)
    assert G.acceptance_gate('cambridge', 'students') == []


def test_old_student_history_changes_cannot_rebind_a_native_draw(candidate):
    first = drawn(candidate)
    candidate['data']('labpage-handcheck.json').write_text(json.dumps(dict(rounds=[dict(round=2, students=dict(sampled=30))])))
    with pytest.raises(ValueError, match='history changed'):
        N.record(review(candidate, first))
    assert N.findings('cambridge')


def test_later_lp_round_must_count_native_rounds_and_cannot_reuse_them(candidate):
    first = drawn(candidate)
    N.record(review(candidate, first))
    assert N.total_history('cambridge', pending_lp=2) == [1, 2]
    with pytest.raises(ValueError, match='next unused'):
        N.total_history('cambridge', pending_lp=1)


def test_fixed_source_claim_cannot_be_relabeled_as_the_original_native(candidate):
    sample = drawn(candidate)
    spec = review(candidate, sample)
    spec['verdicts'][0]['fixed'] = True
    with pytest.raises(ValueError, match='new certified native'):
        N.record(spec)


def _papers_rebuild(candidate, asof='2026-12-25'):
    """What a stage 7 rebuild does to pis.json: new paper-output measures and a new as-of stamp, nothing else."""
    path = candidate['data']('pis.json')
    pis = json.loads(path.read_text())
    for p in pis:
        p['funnel'] = dict(name_hits=116, verifiedWorks=102)
        p['counts'] = dict(labPapers=41)
        for q in p.get('periods') or []:
            q['asof'] = asof
    path.write_text(json.dumps(pis, indent=1))


def test_rebind_lets_a_papers_rebuild_keep_stage6_acceptance(candidate):
    """Owner 2026-12-25: stage 7 must not reopen stage 6."""
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    event, changed = N.rebind('cambridge', 'coordinator')
    assert changed and event['event'] == 'rebind' and N.findings('cambridge') == []
    assert N.rebind('cambridge', 'coordinator')[1] is False   # idempotent
    _papers_rebuild(candidate)
    assert N.findings('cambridge') == []
    _papers_rebuild(candidate, asof='2026-12-26')
    assert N.findings('cambridge') == []


def test_without_rebind_a_papers_rebuild_is_still_stale(candidate):
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    _papers_rebuild(candidate)
    assert 'stale' in N.findings('cambridge')[0]
    with pytest.raises(ValueError):
        N.rebind('cambridge', 'coordinator')   # the raw binding no longer holds: never rebind onto a build it was not drawn on


@pytest.mark.parametrize('change', ['period', 'pi', 'student'])
def test_rebound_acceptance_still_fails_on_stage6_facts(candidate, change):
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    N.rebind('cambridge', 'coordinator')
    _papers_rebuild(candidate)
    if change == 'student':
        path = candidate['data']('students.json')
        st = json.loads(path.read_text())
        st['PI'][0]['name'] = 'Someone Else'
        path.write_text(json.dumps(st))
    else:
        path = candidate['data']('pis.json')
        pis = json.loads(path.read_text())
        if change == 'period':
            pis[0]['periods'][0]['start'] = '2025'
        else:
            pis[0]['title'] = 'Emeritus'
        path.write_text(json.dumps(pis))
    assert 'stage 6 view changed' in N.findings('cambridge')[0]


def test_rebind_needs_an_accepted_judgment(candidate):
    drawn(candidate)
    with pytest.raises(ValueError):
        N.rebind('cambridge', 'coordinator')


def test_forged_rebind_event_is_rejected(candidate):
    sample = drawn(candidate)
    N.record(review(candidate, sample))
    N.rebind('cambridge', 'coordinator')
    doc = json.loads(N.ledger_path('cambridge').read_text())
    doc['events'][-1]['native_stage6']['pis.json#stage6'] = '0' * 64
    N.ledger_path('cambridge').write_text(json.dumps(doc))
    assert 'history changed' in N.findings('cambridge')[0]
