"""One reusable school closeout: repairs -> sealed inputs -> native job -> reviews.

atlas closeout stages SCHOOL [--json]
atlas closeout plan SCHOOL [--through 6]
atlas closeout preflight SCHOOL [--tests]
atlas closeout research SCHOOL [--previous FILE] [--out FILE] [--json]
atlas closeout research SCHOOL --previous FILE --reviews FILE --out FILE
atlas closeout research-batch SCHOOL [--previous FILE] [--batch-size 20] [--out FILE]
atlas closeout seal SCHOOL [--through 6] --run-dir DIR --repairs FILE
atlas closeout local SCHOOL --run-dir DIR
atlas closeout status|certify|draw|finish SCHOOL --run-dir DIR

Uses the existing builder, audits, gates and recall rules. Never accepts a
review, changes a threshold, publishes, or repairs scientific inputs itself.
Run against the school's reviewed data overlay using the CS_ATLAS_* slots.
"""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import socket
import uuid
import subprocess
import sys

import atlas_paths as P

CODE = Path(__file__).resolve().parents[1]
SOURCE_GATES = (0, 1)
GATES = (0, 1, 2, 3, 4, 5, 7, 8)
# Process v4 (owner decision 1, 2026-11-17): stages 3-8 are judged per PI (tools/pi_states.py), so none waits for another school-wide: each needs only a roster source (stage 1).
# Stage 9 (accuracy sample on the built package) and 10 (release) stay school-wide.
STAGES = {
    0: ('Charter and access', (), 'Confirm charter, host policy and snapshot coverage.'),
    1: ('Faculty sources', (0,), 'Finish the missing department/year source captures.'),
    2: ('Faculty census', (1,), 'Resolve candidate identities and census decisions as one batch.'),
    3: ('PI labs and websites', (1,), 'Complete PI basis, home departments and website evidence.'),
    4: ('Appointment periods', (1,), 'Resolve dated appointment evidence and explicit gap decisions.'),
    5: ('Publication identities', (1,), 'Resolve identity anchors and zero-yield publication cases.'),
    6: ('Students and recall', (1,), 'Finish complete roster repairs, then the fixed independent recall review.'),
    7: ('Papers and links', (1,), 'Resolve exact paper attribution and all unexplained student-paper links.'),
    8: ('Copies and availability', (1,), 'Count current copies and finish the availability ledger.'),
    9: ('Accuracy review', (6, 7, 8), 'Judge the final fixed accuracy sample on this same candidate.'),
    10: ('Research release', tuple(range(10)), 'Freeze and integrate the reviewed research; prepare and verify publication.'),
    11: ('Paper code discovery', (1,), 'Search every current paper for associated code; atlas paper-code queue/status/record (docs/PAPER-CODE.md). Runs alongside catalogue collection.'),
}
OUTPUTS = {
    'build': ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'home-departments-school.json'),
    'copies': ('copies.json',),
    'ledger': ('copies.json', 'unavailable.jsonl.gz', 'unavailable-summary.json'),
    'diagnose': ('link-diagnosis.json',),
    'students': ('student-audit-school.json',),
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, obj):
    path = Path(path)
    temporary = path.with_name(path.name + f'.{os.getpid()}.part')
    temporary.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def fingerprint(path, content=True):
    path = Path(path)
    if not path.exists():
        return None
    stat = path.stat()
    if not path.is_file():
        return dict(kind='directory', modified_ns=stat.st_mtime_ns)
    if not content:
        return dict(bytes=stat.st_size, modified_ns=stat.st_mtime_ns)
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for part in iter(lambda: handle.read(2**20), b''):
            digest.update(part)
    return dict(bytes=stat.st_size, sha256=digest.hexdigest())


@contextlib.contextmanager
def locked(directory):
    with (Path(directory) / '.lock').open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another closeout operation owns this run') from None
        yield


def code_commit():
    return os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(
        ['git', '-C', str(CODE), 'rev-parse', 'HEAD'], text=True).strip()


def maintenance_home_findings(school):
    """Released-stage exemptions do not close a requested home source audit."""
    import stage_audit
    return stage_audit.findings(school, 'homes')


def attach_audit_findings(gate, items, counts, label):
    gate[label] = counts
    if items:
        existing = gate.get('unwaived_items', gate.get('items', []))
        merged = list(dict.fromkeys(existing + items))
        gate.update(gate='fail', items=merged, unwaived_items=merged,
                    open=max(gate.get('open') or 0, len(existing)) + sum(item not in existing for item in items))


def stage_board(school, evaluate=None, through=None):
    """All current gates, explicit prerequisites, and one next eligible stage.

    This evaluates the selected data root; it never substitutes recorded main
    receipts for an isolated candidate, nor treats a planned action as a pass.
    """
    import stage_gate as G
    evaluate = evaluate or G.evaluate
    results = {}
    selected = {n: value for n, value in STAGES.items() if through is None or n <= through}
    for stage in selected:
        try:
            results[stage] = evaluate(school, str(stage))
        except (OSError, ValueError, KeyError) as exc:
            results[stage] = dict(gate='unmeasured', items=[str(exc)])
    if through == 6:
        items, counts = maintenance_home_findings(school)
        attach_audit_findings(results[3], items, counts, 'maintenance_home_audit')
    complete, rows = set(), []
    for stage, (label, requires, action) in selected.items():
        result = results[stage]
        waiting = [n for n in requires if n not in complete]
        if result.get('gate') in ('pass', 'waived') and not waiting:
            complete.add(stage)
        items = result.get('unwaived_items', result.get('items', []))
        status = ('complete' if result.get('gate') == 'pass' else 'waived') if stage in complete else (
            'waiting' if waiting else 'unmeasured' if result.get('gate') == 'unmeasured' else 'needs review' if stage in (6, 9) else 'needs work')
        rows.append(dict(stage=stage, name=label, status=status, gate=result.get('gate'),
                         blocked_by=waiting, findings=items, action=action,
                         check=f'bin/atlas stage-gate {school} {stage} --json'))
    eligible = [r for r in rows if r['stage'] not in complete and not r['blocked_by']]
    return dict(school=school, data_root=str(P.CODE), hierarchy=str(P.HIERARCHY), code_commit=code_commit(),
                stages=rows, next_stage=eligible[0]['stage'] if eligible else None,
                requested_through=through,
                requested_ready=all(r['gate'] == 'pass' and not r['findings'] and not results[r['stage']].get('open')
                                    and not results[r['stage']].get('waived_items') and not results[r['stage']].get('waiver') for r in rows),
                native_ready=all(n in complete for n in GATES),
                research_ready=all(n in complete for n in range(10)),
                publication_note='Stage 10 is the formal research release. A separately verified interim website snapshot is a distinct milestone.')


def render_stages(board):
    lines = [f"{board['school']} — current stage advancement", f"Data: {board['data_root']}", '',
             '| Stage | Work | State | Waiting for | Findings |', '|---:|---|---|---|---:|']
    for row in board['stages']:
        lines.append(f"| {row['stage']} | {row['name']} | {row['status']} | "
                     + ', '.join(map(str, row['blocked_by'])) + f" | {len(row['findings'])} |")
    if board['next_stage'] is not None:
        row = board['stages'][board['next_stage']]
        lines += ['', f"Next: stage {row['stage']} — {row['action']}", row['check']]
        lines += ['- ' + finding for finding in row['findings'][:8]]
    else:
        message = ('All requested stages pass on this data root.' if board.get('requested_through') is not None
                   else 'All research stages pass on this data root.')
        lines += ['', message]
    lines += ['', board['publication_note']]
    return '\n'.join(lines)


def source_preflight(school, evaluate=None):
    """Source coverage cannot be repaired by spending another native build."""
    import stage_gate
    evaluate = evaluate or stage_gate.evaluate
    results = {}
    for stage in SOURCE_GATES:
        try:
            results[str(stage)] = evaluate(school, str(stage))
        except (OSError, ValueError, KeyError) as exc:
            results[str(stage)] = dict(stage=stage, gate='fail', items=['Gate evaluation failed: ' + str(exc)])
    return results


def evidence_view_findings(school):
    """Check the actual candidate against its scientific source before building."""
    import evidence_store as E
    if E.source_of(school) != 'store':
        return []
    return E.check_view(school, root=P.CODE)


def maintenance_input_findings(school):
    """Check sealed home evidence before a stages0-6 job can spend a build."""
    import stage_gate
    path = P.data('home-departments-school.json', school)
    try:
        homes = read(path) or []
        by_name = {row['name']: row for row in homes}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f'{path}: cannot read home-department source: {exc}']
    findings = stage_gate.home_department_findings(school, by_name)
    audit_findings, _ = maintenance_home_findings(school)
    return list(dict.fromkeys(findings + audit_findings))


def environment_preflight(school, tests=False, through=None):
    """Find missing build inputs and test prerequisites before spending a job."""
    from pihier import preflight
    findings = [f'{path}: {why}' for path, why in preflight.problems(school)]
    findings.extend(evidence_view_findings(school))
    if through == 6:
        findings.extend(maintenance_input_findings(school))
    if tests:
        import data_dictionary
        git = subprocess.run(['git', '-C', str(CODE), 'rev-parse', '--is-inside-work-tree'],
                             capture_output=True, text=True)
        if git.returncode or git.stdout.strip() != 'true':
            findings.append('Tests need a real Git checkout; a code archive has no tracked-file index.')
        if (CODE / 'docs/DATA-DICTIONARY.md').read_text() != data_dictionary.render(CODE / 'schemas'):
            findings.append('Generated data dictionary differs from the schemas; regenerate it before the suite.')
        # This is ignored data for a tracked source toolkit, not per-school data.
        relative = Path('hierarchy/labpage-tools-epfl-berkeley/name_lexicon.json')
        if not any((root / relative).is_file() for root in (CODE, Path(P.CODE))):
            findings.append('Name lexicon missing from both code and data roots; restore the existing data fallback.')
    return dict(school=school, code_root=str(CODE), data_root=str(P.CODE),
                test_prerequisites_checked=tests, maintenance_inputs_checked=through == 6,
                findings=findings, ready=not findings)


def private_stage06_outputs(school):
    """Released-school maintenance must never build through canonical symlinks."""
    root = Path(P.CODE).resolve()
    if not root.is_relative_to(Path(P.SCRATCH).resolve()):
        raise ValueError('Stages0-6 closeout requires a private candidate under scratch')
    names = OUTPUTS['build'] + OUTPUTS['diagnose'] + OUTPUTS['students'] + ('student-recall-check.json', 'audit-students.json', 'native-student-acceptance.json')
    paths = [Path(P.data(name, school)) for name in names] + [Path(P.data('student-audit.json'))]
    if any(not path.resolve().is_relative_to(root) for path in paths):
        raise ValueError('Stages0-6 outputs must all resolve inside the private candidate')


def outcome_metrics(seal, state):
    """Count remaining work and native executions, never report volume."""
    cases = seal.get('repairs', {}).get('cases', [])
    unresolved = {case.get('source_family') or case.get('binding', {}).get('url') or case['id']
                  for case in cases if case.get('status') != 'resolved'}
    gates = state.get('final_gates') or state.get('gates', {})
    remaining = sum(max(len(g.get('unwaived_items', g.get('items', []))), int(g.get('gate') != 'pass'),
                        g.get('open') or 0) for g in gates.values()) if gates else None
    started = seal.get('created')
    elapsed = None
    if started:
        elapsed = max(0, int((datetime.datetime.fromisoformat(state.get('finished') or now())
                              - datetime.datetime.fromisoformat(started)).total_seconds()))
    return dict(remaining_requirements=remaining, unresolved_source_classes=len(unresolved),
                qualified_source_holds=sum(case.get('decision') == 'hold' or case.get('disposition') == 'held' for case in cases),
                repair_cases=len(cases), native_builds=state.get('native_builds', 0),
                elapsed_seconds_since_seal=elapsed,
                review_status=state['status'], canonical_promoted=False)


def input_specs(school):
    """Known paths only; hash reviewed content, guard large raw stores by stat.

    Include absent optional inputs so adding evidence also invalidates the seal.
    Shared reviewed inputs must be private copies in a school overlay when other
    schools are changing them. Catalog downloads may continue independently.
    """
    from stale_stages import native_upstream_paths
    paths = {str(path): dict(content=True) for path in native_upstream_paths(school)}
    # Source preflight consumes this derived inventory; it is not a builder
    # output and must stay fixed through execution and review certification.
    paths[str(P.data('hosts.json', school))] = dict(content=True)
    for name, kind, flat, _split in P.DATA_FILES:
        if kind not in ('raw', 'reviewed') or name in ('student-recall-check.json', 'audit-students.json'):
            continue
        if '{school}' not in flat and kind != 'reviewed':
            continue
        path = Path(P.data(name, school if '{school}' in flat else None))
        content = kind == 'reviewed' or path.suffix in ('.json', '.jsonl', '.csv', '.toml')
        paths[str(path)] = dict(content=content)
        if path.suffix == '.sqlite':
            for suffix in ('-journal', '-wal'):
                paths[str(path) + suffix] = dict(content=False)
    # Stage 3 supplies this evidence before the PI build. Capturing it again as
    # an output must not permit changing it after the producer has been sealed.
    paths[str(P.data('home-departments-school.json', school))] = dict(content=True)
    paths[str(P.SCHOOL_CONFIGS / (school + '.toml'))] = dict(content=True)
    return paths


def changed_inputs(seal):
    return [name for name, item in seal['inputs'].items()
            if fingerprint(name, item['content']) != item['fingerprint']]


def phases(school):
    return [
        ('build', [sys.executable, str(CODE / 'tools/pi_hierarchy.py'), school]),
        ('copies', [sys.executable, str(CODE / 'tools/lab_paper_copies.py'), school]),
        ('ledger', [str(P.COLLECTOR_PY), '-I', '-u', str(CODE / 'fulltext-push/unavailable_ledger.py'), school, '--offline']),
        ('diagnose', [sys.executable, str(CODE / 'tools/link_diagnosis.py'), school]),
        ('students', [sys.executable, str(CODE / 'tools/student_audit.py'), school]),
    ]


def repair_cases(path, school):
    board = read(path)
    if board.get('school') != school or not isinstance(board.get('cases'), list):
        raise ValueError('Repair board needs the school key and a cases list')
    ids = [row.get('id') for row in board['cases']]
    if not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('Repair case IDs must be nonempty and unique')
    if 'research' in board:
        import research_plan
        research_plan.validate_board(board)
    unresolved = [r['id'] for r in board['cases'] if r.get('status') != 'resolved']
    if unresolved:
        raise ValueError('Finish the repair batch before building: ' + ', '.join(unresolved))
    receipts = {}
    for case in board['cases']:
        receipt = case.get('receipt') or {}
        path = receipt.get('path', '')
        if path not in receipts:
            receipts[path] = fingerprint(path)
        actual = receipts[path]
        if not actual or not actual.get('sha256') or actual['sha256'] != receipt.get('sha256'):
            raise ValueError('Repair receipt missing or changed: ' + case['id'])
    return board


def seal_run(school, directory, repairs, through=None):
    import school_config as S
    from pihier import preflight
    if through not in (None, 6):
        raise ValueError('Native closeout supports the existing research scope or explicit --through 6')
    if through == 6:
        private_stage06_outputs(school)
    elif S.get(school).get('status') != 'onboarding':
        raise ValueError('Closeout writes only onboarding schools')
    preflight.check(school)
    view_findings = evidence_view_findings(school)
    if view_findings:
        raise ValueError('Candidate differs from its scientific evidence store; reconcile and review the source inputs before sealing: '
                         + '; '.join(view_findings))
    sources = source_preflight(school)
    failed = [stage for stage, result in sources.items() if result.get('gate') not in ('pass', 'waived')]
    if failed:
        raise ValueError('Source prerequisites fail at stages ' + ', '.join(failed)
                         + '; inspect closeout stages and finish source repairs before sealing')
    if through == 6:
        findings = maintenance_input_findings(school)
        if findings:
            raise ValueError('Finish sealed Stage 3 source prerequisites before building: ' + '; '.join(findings))
    board = repair_cases(repairs, school)
    dirty = subprocess.check_output(['git', '-C', str(CODE), 'diff', '--name-only', 'HEAD'], text=True).strip()
    if dirty:
        raise ValueError('Commit the reviewed checkout before sealing: ' + dirty.replace('\n', ', '))
    if Path(directory).exists():
        raise ValueError('Run directory already exists; inspect/resume it or use a new run')
    specs = input_specs(school)
    specs[str(Path(repairs).resolve())] = dict(content=True)
    for case in board['cases']:
        specs[case['receipt']['path']] = dict(content=True)
    inputs = {name: dict(spec, fingerprint=fingerprint(name, spec['content'])) for name, spec in specs.items()}
    seal = dict(schema=1, school=school, code_commit=code_commit(), created=now(), data_root=str(P.CODE),
                hierarchy=str(P.HIERARCHY), school_configs=str(P.SCHOOL_CONFIGS), inputs=inputs, repairs=board,
                charter=fingerprint(P.SCHOOL_CONFIGS / (school + '.toml')), source_preflight=sources,
                through=through, scope_frozen=True)
    Path(directory).mkdir(parents=True)
    write(Path(directory) / 'inputs.json', seal)
    write(Path(directory) / 'state.json', dict(status='sealed', phases=[], artifacts={}, submissions=[], native_builds=0))
    return seal


def validate_seal(school, directory):
    seal = read(Path(directory) / 'inputs.json')
    if seal['school'] != school or seal['code_commit'] != code_commit():
        raise ValueError('School/code differ from the sealed run; use the pinned checkout')
    if seal['data_root'] != str(P.CODE) or seal['hierarchy'] != str(P.HIERARCHY):
        raise ValueError('Data roots differ from the sealed run; restore its CS_ATLAS_* environment')
    # Slurm extracts charters to node-local snapshot paths. Compare their bytes,
    # not their location; node-local paths disappear when the job exits.
    if fingerprint(P.SCHOOL_CONFIGS / (school + '.toml')) != seal['charter']:
        raise ValueError('Running charter differs from the sealed charter')
    changed = changed_inputs(seal)
    if changed:
        raise ValueError('Inputs changed; finish one new repair batch, then seal a new run: ' + ', '.join(changed))
    state = read(Path(directory) / 'state.json')
    if state.get('producer', {}).get('kind') == 'local' and state.get('ready_for_reviews'):
        attempt = Path(state['local_attempt'])
        receipts = {name: fingerprint(attempt / name) for name in
                    ('started.json', 'terminal-state.json', 'completed.json')}
        if receipts != state.get('local_completion'):
            raise ValueError('Certified local completion receipt changed')
    if state.get('status') == 'ready_for_promotion':
        for name, item in state.get('audit_artifacts', {}).items():
            if fingerprint(item['path']) != item['fingerprint']:
                raise ValueError('Finished audit output changed: ' + name)
    return seal


AUDIT_ONLY_PATHS = frozenset({
    'tools/school_closeout.py', 'tools/link_diagnosis.py', 'tools/chain_audit.py',
    'tests/test_closeout_audit_refresh.py', 'tests/test_link_diagnosis_repeat.py', 'docs/RUNBOOK.md',
    'tools/student_audit.py', 'tests/test_student_audit_shared_merge.py',
    # Legacy read-only verifier; never imported by the native producer.
    'reports/schools/epfl-stage06-20261219/verify-native-consolidated.py',
})


def audit_control_tree(source):
    """Keep producer/orchestration controls immutable while adding audit refresh/CLI code."""
    import ast
    tree = ast.parse(source)
    tree.body = [node for node in tree.body
                 if not (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                         and node.name in ('main', 'fork_audits', 'audit_control_tree'))
                 and not (isinstance(node, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == 'AUDIT_ONLY_PATHS' for t in node.targets))]
    return ast.dump(tree, include_attributes=False)


def fork_audits(school, parent, directory, run=subprocess.run):
    """Retain immutable native products only when every producer input/code byte is unchanged.

    The new run records separate native/audit code pins. No review draw or verdict
    carries forward; diagnosis, student audit and all prerequisites run again.
    """
    parent, directory = Path(parent).resolve(), Path(directory).resolve()
    if directory.exists():
        raise ValueError('New audit run directory already exists')
    with locked(parent):
        seal, state = read(parent / 'inputs.json'), read(parent / 'state.json')
        if seal['school'] != school or seal['data_root'] != str(P.CODE) or seal['hierarchy'] != str(P.HIERARCHY):
            raise ValueError('Parent school/data roots differ')
        stage06 = seal.get('through') == 6
        if stage06:
            expected_phases = ['build', 'diagnose', 'students']
            completed = state['phases']
            if (not completed or completed[0] != 'build' or completed != expected_phases[:len(completed)]
                    or state.get('phase_names') != expected_phases
                    or state['status'] not in ('running', 'phase_failed', 'gate_failed', 'awaiting_completion')
                    or (state['status'] == 'phase_failed' and state.get('failed_phase') == 'build')):
                raise ValueError('Parent native build must have finished before an audit-only refresh')
        elif state['status'] not in ('gate_failed', 'awaiting_completion') or state['phases'] != list(OUTPUTS):
            raise ValueError('Parent native phases must have finished')
        if (parent / 'draw-original.json').exists() or state.get('draw_fingerprint'):
            raise ValueError('A review draw exists; do not refresh or rotate that review')
        if changed_inputs(seal) or not set(input_specs(school)) <= set(seal['inputs']):
            raise ValueError('Producer inputs changed or were not sealed; finish a new native build')
        expected_done = len(state['phases']) if stage06 else len(OUTPUTS)
        if fingerprint(P.SCHOOL_CONFIGS / (school + '.toml')) != seal['charter'] or resume_index(state) != expected_done:
            raise ValueError('Parent charter or native outputs changed')
        if any(name not in state['artifacts'] for name in OUTPUTS['build']):
            raise ValueError('Parent native build artifact set is incomplete')
        code = read(P.data('report.json', school)).get('provenance', {}).get('code', {})
        native_commit = (seal.get('audit_refresh') or {}).get('native_code_commit', seal['code_commit'])
        if code.get('commit') != native_commit or code.get('snapshot') is not True or code.get('dirty') is not False:
            raise ValueError('Parent native producer provenance is not clean and bound')
        current = code_commit()
        clean = run(['git', '-C', str(CODE), 'status', '--porcelain', '--untracked-files=normal'], capture_output=True, text=True, check=True)
        delta = run(['git', '-C', str(CODE), 'diff', '--name-only', native_commit, current], capture_output=True, text=True, check=True)
        paths = set(delta.stdout.splitlines())
        if clean.stdout.strip() or not paths or not paths <= AUDIT_ONLY_PATHS:
            raise ValueError('Changes extend beyond the explicit audit-only code allowlist, or checkout is dirty')
        original_control = run(['git', '-C', str(CODE), 'show', native_commit + ':tools/school_closeout.py'], capture_output=True, text=True, check=True)
        current_control = run(['git', '-C', str(CODE), 'show', current + ':tools/school_closeout.py'], capture_output=True, text=True, check=True)
        if audit_control_tree(original_control.stdout) != audit_control_tree(current_control.stdout):
            raise ValueError('Native producer/orchestration controls changed; finish a new native build')
        if state.get('producer', {}).get('kind') == 'local':
            completion = local_terminal(parent, state)
            expected_exit = 0 if state['status'] == 'awaiting_completion' else 1
            if completion['returncode'] != expected_exit:
                raise ValueError('Parent local producer has not reached its expected terminal state')
            terminal = dict(kind='local', worker_pid=completion['worker_pid'],
                            returncode=completion['returncode'])
            execution = dict(native_local=state['producer'])
        else:
            job = str(state.get('job', ''))
            if not job.isdigit():
                raise ValueError('Parent exact producer job is absent')
            result = run(['sacct', '-n', '-P', '-j', job, '--format=JobIDRaw,State,ExitCode'], capture_output=True, text=True, check=True)
            exact = [r for line in result.stdout.splitlines() if len(r := line.split('|')) >= 3 and r[0] == job]
            expected = ['COMPLETED', '0:0'] if state['status'] == 'awaiting_completion' else ['FAILED', '1:0']
            if len(exact) != 1 or exact[0][1:3] != expected:
                raise ValueError('Parent exact job has not reached its expected terminal state')
            terminal = exact[0][:3]
            execution = dict(native_job=job)
        preserved = ['build'] if stage06 else list(OUTPUTS)[:3]
        names = {name for phase in preserved for name in OUTPUTS[phase]}
        artifacts = {name: state['artifacts'][name] for name in names}
        refreshed = dict(seal, code_commit=current, audit_refresh=dict(
            parent=str(parent), parent_seal=fingerprint(parent / 'inputs.json'),
            parent_state=fingerprint(parent / 'state.json'), native_code_commit=native_commit,
            audit_code_commit=current, changed_code_paths=sorted(paths), retained_phases=preserved,
            native_terminal=(seal.get('audit_refresh') or {}).get('native_terminal', terminal),
            native_phase_complete=True, parent_terminal=terminal,
            qualification='Inputs and native producer code unchanged; retain native provenance, rerun audits/gates, carry no review.'))
        prior_execution = seal.get('audit_refresh') or {}
        for key in ('native_job', 'native_local'):
            if key in prior_execution:
                execution = {key: prior_execution[key]}
                break
        refreshed['audit_refresh'].update(execution)
        directory.mkdir(parents=True)
        write(directory / 'inputs.json', refreshed)
        refreshed_state = dict(status='sealed', phases=preserved, artifacts=artifacts, submissions=[],
                               native_builds=state.get('native_builds', 1))
        if stage06:
            refreshed_state['phase_names'] = expected_phases
        write(directory / 'state.json', refreshed_state)
    return refreshed


def capture_outputs(school, phase):
    out = {}
    for name in OUTPUTS[phase]:
        path = Path(P.data(name, school))
        value = fingerprint(path)
        if not value or not value.get('sha256'):
            raise ValueError(f'{phase} did not produce {path}')
        out[name] = dict(value, path=str(path))
    return out


def resume_index(state):
    """Restart at the producer of a changed output, preserving earlier work."""
    names = state.get('phase_names', list(OUTPUTS))
    done = state['phases']
    start = len(done)
    # Some later phases update an earlier product (ledger attaches copies data).
    owners = {name: i for i, phase in enumerate(names) for name in OUTPUTS[phase]}
    for name, entry in state['artifacts'].items():
        if fingerprint(entry['path']) != {k: v for k, v in entry.items() if k != 'path'}:
            start = min(start, owners[name])
    return min(start, len(names))


def local_command(school, directory):
    return ['nice', '-n', '10', sys.executable, str(CODE / 'tools/school_closeout.py'),
            'worker', school, '--run-dir', str(Path(directory).resolve())]


def local_producer(school, directory):
    """A child may use its parent's run lock only inside the official local runner."""
    attempt = Path(os.environ['ATLAS_CLOSEOUT_LOCAL_ATTEMPT']).resolve()
    directory = Path(directory).resolve()
    started = read(attempt / 'started.json')
    seal = read(directory / 'inputs.json')
    if (attempt.parent != directory / 'local-attempts' or os.environ.get('SLURM_JOB_ID')
            or started['launcher_pid'] != os.getppid() or started['host'] != socket.gethostname()
            or started['command'] != local_command(school, directory)
            or started['school'] != school or started['code_commit'] != code_commit()
            or started['seal'] != fingerprint(directory / 'inputs.json')
            or seal['code_commit'] != started['code_commit']
            or read(directory / 'state.json').get('local_attempt') != str(attempt)):
        raise ValueError('Local worker is not bound to its live launcher and sealed run')
    return dict(kind='local', attempt=str(attempt), started=fingerprint(attempt / 'started.json'),
                launcher_pid=os.getppid(), worker_pid=os.getpid(), host=socket.gethostname())


def local_terminal(directory, state, lifecycle=False):
    """Validate the supervisor's actual wait result against its exact worker state."""
    directory = Path(directory).resolve()
    attempt = Path(state['local_attempt']).resolve()
    if attempt.parent != directory / 'local-attempts':
        raise ValueError('Local attempt is outside its sealed run')
    started = read(attempt / 'started.json')
    completed = read(attempt / 'completed.json')
    terminal = read(attempt / 'terminal-state.json')
    producer = terminal.get('producer', {})
    seal = read(directory / 'inputs.json')
    command = started.get('command', [])
    current = dict(state)
    if lifecycle:
        current = {key: state.get(key) for key in terminal}
        for key in ('status', 'ready_for_reviews', 'metrics'):
            if key in terminal:
                current[key] = terminal[key]
    current.pop('local_completion', None)
    if current.get('status') == 'review_ready':
        current.update(status='awaiting_completion', ready_for_reviews=False)
    if (started['school'] != seal['school'] or started['code_commit'] != seal['code_commit']
            or started['seal'] != fingerprint(directory / 'inputs.json')
            or len(command) != 9 or command[:3] != ['nice', '-n', '10']
            or command[-4:] != ['worker', seal['school'], '--run-dir', str(directory)]
            or completed['started'] != fingerprint(attempt / 'started.json')
            or completed['terminal_state'] != fingerprint(attempt / 'terminal-state.json')
            or producer.get('kind') != 'local' or producer.get('attempt') != str(attempt)
            or producer.get('started') != completed['started']
            or producer.get('worker_pid') != completed.get('worker_pid')
            or not isinstance(completed.get('worker_pid'), int) or completed['worker_pid'] <= 0
            or producer.get('launcher_pid') != started['launcher_pid']
            or producer.get('host') != started['host']
            or datetime.datetime.fromisoformat(completed['finished']) < datetime.datetime.fromisoformat(started['started'])
            or current != terminal):
        raise ValueError('Local completion receipt does not match the sealed producer and terminal state')
    return completed


def run_local(school, directory, popen=subprocess.Popen):
    """Hold the run lock, wait for the pinned worker, and retain every attempt/result."""
    directory = Path(directory).resolve()
    if os.environ.get('SLURM_JOB_ID'):
        raise ValueError('CPU closeout runs locally, never in a Slurm allocation')
    if Path(os.environ.get('CS_ATLAS_SNAPSHOT', '/nonexistent')).resolve() != CODE.resolve():
        raise ValueError('Local closeout requires the immutable job_code_snapshot.sh checkout')
    with locked(directory):
        seal = validate_seal(school, directory)
        state = read(directory / 'state.json')
        submission_available(state)
        attempt = directory / 'local-attempts' / uuid.uuid4().hex
        attempt.mkdir(parents=True)
        command = local_command(school, directory)
        started = dict(schema=1, school=school, code_commit=seal['code_commit'],
                       seal=fingerprint(directory / 'inputs.json'), command=command,
                       launcher_pid=os.getpid(), host=socket.gethostname(), started=now())
        write(attempt / 'started.json', started)
        state.update(local_attempt=str(attempt), ready_for_reviews=False)
        state.pop('local_completion', None)
        write(directory / 'state.json', state)
        environment = dict(os.environ, ATLAS_CLOSEOUT_LOCAL_ATTEMPT=str(attempt))
        # The supervisor retains .lock; the authenticated child uses that lock.
        with (attempt / 'worker.log').open('x') as log:
            process = popen(command, cwd=str(P.CODE), env=environment, stdout=log, stderr=subprocess.STDOUT)
            returncode = process.wait()
        terminal = read(directory / 'state.json')
        write(attempt / 'terminal-state.json', terminal)
        write(attempt / 'completed.json', dict(schema=1, started=fingerprint(attempt / 'started.json'),
              worker_pid=process.pid, returncode=returncode, finished=now(),
              terminal_state=fingerprint(attempt / 'terminal-state.json')))
        if returncode:
            raise ValueError(f'Local worker exited {returncode}; retained attempt: {attempt}')
        local_terminal(directory, terminal)
        return terminal


def worker(school, directory, run=subprocess.run, evaluate=None):
    import stage_gate
    evaluate = evaluate or stage_gate.evaluate
    directory = Path(directory)
    seal = validate_seal(school, directory)
    state = read(directory / 'state.json')
    if os.environ.get('ATLAS_CLOSEOUT_LOCAL_ATTEMPT'):
        state['producer'] = local_producer(school, directory)
    else:
        state.pop('producer', None)
    stage06 = seal.get('through') == 6
    if stage06:
        private_stage06_outputs(school)
        state['phase_names'] = ['build', 'diagnose', 'students']
    sources = source_preflight(school, evaluate)
    if any(result.get('gate') not in ('pass', 'waived') for result in sources.values()):
        state.update(status='preflight_failed', gates=sources, ready_for_reviews=False,
                     job=os.environ.get('SLURM_JOB_ID'), completed=now())
        write(directory / 'state.json', state)
        return state
    start = resume_index(state)
    state['phases'] = state['phases'][:start]
    state.pop('final_gates', None)
    state.pop('finished', None)
    state.update(status='running', job=os.environ.get('SLURM_JOB_ID'), gates={}, ready_for_reviews=False)
    write(directory / 'state.json', state)
    selected = [(name, argv) for name, argv in phases(school) if name in state.get('phase_names', OUTPUTS)]
    for name, argv in selected[start:]:
        validate_seal(school, directory)
        if name == 'build':
            if stage06 and not (directory / 'native-before').exists():
                history = directory / 'native-before'
                temporary = directory / '.native-before.part'
                if temporary.exists():
                    raise ValueError('Incomplete native preservation exists; inspect it before resuming')
                temporary.mkdir()
                preserved = {}
                for product in dict.fromkeys(OUTPUTS['build'] + OUTPUTS['diagnose'] + OUTPUTS['students']):
                    source = Path(P.data(product, school))
                    if source.is_file():
                        target = temporary / product
                        shutil.copy2(source, target)
                        if fingerprint(source) != fingerprint(target):
                            raise ValueError('Native product changed during preservation: ' + product)
                        preserved[product] = dict(path=str(history / product), **fingerprint(target))
                write(temporary / 'products.json', preserved)
                temporary.rename(history)
            if stage06:
                state['previous_native_products'] = read(directory / 'native-before/products.json')
            state['native_builds'] = state.get('native_builds', 0) + 1
            write(directory / 'state.json', state)
        with (directory / (name + '.log')).open('a') as log:
            result = run(argv, stdout=log, stderr=subprocess.STDOUT, cwd=str(P.CODE))
        if result.returncode:
            state.update(status='phase_failed', failed_phase=name, exit_code=result.returncode)
            write(directory / 'state.json', state)
            return state
        validate_seal(school, directory)
        state['artifacts'].update(capture_outputs(school, name))
        if name == 'build':
            code = read(P.data('report.json', school)).get('provenance', {}).get('code', {})
            if code.get('commit') != seal['code_commit'] or not code.get('snapshot') or code.get('dirty'):
                state.update(status='phase_failed', failed_phase='build', exit_code='provenance_mismatch')
                write(directory / 'state.json', state)
                raise ValueError('Builder provenance differs from the clean sealed code snapshot')
        state['phases'].append(name)
        write(directory / 'state.json', state)
    # Collect ALL gate findings on this one build instead of discovering a new
    # gate only after each expensive rebuild. Human review gates stay separate.
    state['gates'] = dict(sources)
    for stage in (range(7) if stage06 else GATES):
        if stage in SOURCE_GATES:
            continue
        try:
            state['gates'][str(stage)] = evaluate(school, str(stage))
        except (OSError, ValueError, KeyError) as exc:
            state['gates'][str(stage)] = dict(stage=stage, gate='fail', items=['Gate evaluation failed: ' + str(exc)])
    validate_seal(school, directory)
    prerequisites = [state['gates'][str(n)] for n in range(6)] if stage06 else list(state['gates'].values())
    passed = all(g.get('gate') == 'pass' and not g.get('open') and not g.get('waived_items') for g in prerequisites) if stage06 else all(g['gate'] in ('pass', 'waived') for g in prerequisites)
    state.update(status='awaiting_completion' if passed else 'gate_failed',
                 completed=now())
    state['metrics'] = outcome_metrics(seal, state)
    write(directory / 'state.json', state)
    return state


def certify(school, directory, run=subprocess.run):
    validate_seal(school, directory)
    directory = Path(directory)
    state = read(directory / 'state.json')
    if state['status'] not in ('awaiting_completion', 'review_ready') or resume_index(state) != len(state.get('phase_names', OUTPUTS)):
        raise ValueError('Native outputs/gates are incomplete or changed; inspect state.json')
    if state.get('producer', {}).get('kind') == 'local':
        completed = local_terminal(directory, state)
        if completed['returncode'] != 0:
            raise ValueError('Local producer has not completed successfully; no review draw permitted')
        state.update(status='review_ready', ready_for_reviews=True,
                     local_completion={name: fingerprint(Path(state['local_attempt']) / name)
                                       for name in ('started.json', 'terminal-state.json', 'completed.json')})
        write(directory / 'state.json', state)
        return state
    job = state.get('job')
    if not job or not str(job).isdigit():
        raise ValueError('No exact producer Slurm job recorded')
    result = run(['sacct', '-n', '-P', '-j', str(job), '--format=JobIDRaw,State,ExitCode'], capture_output=True, text=True, check=True)
    rows = [line.split('|') for line in result.stdout.splitlines()]
    exact = [row for row in rows if len(row) >= 3 and row[0] == str(job)]
    if len(exact) != 1 or exact[0][1:3] != ['COMPLETED', '0:0']:
        raise ValueError('Exact producer job has not completed successfully; no review draw permitted')
    state.update(status='review_ready', ready_for_reviews=True, slurm=exact[0][:3])
    write(directory / 'state.json', state)
    return state


def submission_available(state, run=subprocess.run):
    """One scheduler lookup prevents duplicate jobs and permits timeout recovery."""
    if state['status'] in ('awaiting_completion', 'review_ready', 'gate_failed', 'preflight_failed'):
        raise ValueError('Native run is complete; certify it or finish a new repair batch')
    if state.get('local_attempt'):
        completed = read(Path(state['local_attempt']) / 'completed.json')
        if completed.get('returncode') == 0:
            raise ValueError('Prior local worker succeeded; no duplicate execution')
    if state.get('submissions'):
        job = str(next(iter(state['submissions'][-1].values())))
        result = run(['sacct', '-n', '-P', '-j', job, '--format=JobIDRaw,State,ExitCode'],
                     capture_output=True, text=True, check=True)
        exact = [r for line in result.stdout.splitlines() if (r := line.split('|'))[0] == job]
        failures = {'FAILED', 'CANCELLED', 'TIMEOUT', 'OUT_OF_MEMORY', 'NODE_FAIL', 'PREEMPTED', 'BOOT_FAIL', 'DEADLINE'}
        if len(exact) != 1 or len(exact[0]) < 3 or exact[0][1].split()[0] not in failures:
            raise ValueError('Prior job is live, successful, or unknown; no duplicate submission')


def draw_once(school, directory, drawn_by):
    import student_recall as R
    directory = Path(directory)
    seal = validate_seal(school, directory)
    state = read(directory / 'state.json')
    if not state.get('ready_for_reviews') or resume_index(state) != len(state.get('phase_names', OUTPUTS)):
        raise ValueError('Certify the completed native job before drawing the review')
    original = directory / 'draw-original.json'
    if original.exists():
        if fingerprint(original) != state.get('draw_fingerprint'):
            raise ValueError('Original review draw changed; restore the preserved draw before resuming')
        if seal.get('through') == 6 and fingerprint(directory / 'precision-original.json') != state.get('precision_draw_fingerprint'):
            raise ValueError('Original precision draw changed; restore it before resuming')
        return read(original)  # resume the same draw; never rotate its sample
    worksheet = Path(P.data_w('student-recall-check.json', school))
    if worksheet.exists():
        prior = worksheet.read_bytes()
        if R.is_bound(read(worksheet), school):
            raise ValueError('A review already exists on this build; resume it rather than drawing again')
        (directory / 'prior-recall.json').write_bytes(prior)
        if worksheet.is_symlink():
            worksheet.unlink()
            worksheet.write_bytes(prior)
    if seal.get('through') == 6:
        import evidence_store as E
        import stage_audit as A
        if E.source_of(school) == 'store':
            store = E.store_path(school).resolve()
            if not os.environ.get('CS_ATLAS_EVIDENCE_DIR') or not store.is_relative_to(Path(P.SCRATCH).resolve()):
                raise ValueError('Draw maintenance audits in a private evidence-store copy under scratch')
            backup = directory / 'private-audit-before-draw.sqlite'
            if not backup.exists():
                with sqlite3.connect(store.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(backup) as dst:
                    src.backup(dst)
                    if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                        raise ValueError('Private audit backup failed its integrity check')
        population = {key: value[0] for key, value in A.population(school, 'students').items()}
        # Match the existing audit protocol: keep the precommitted seed across
        # repairs while drawing a new unjudged document on changed facts.
        seed = (A.load(school, 'students') or {}).get('seed') or hashlib.sha256(json.dumps(population, sort_keys=True).encode()).hexdigest()[:16]
        precision = A.draw(school, 'students', worker=drawn_by, n=50, seed=seed)
        if precision.get('verdicts') or precision.get('reviewer'):
            raise ValueError('A judged precision draw already exists on this population; resume that review')
        precision_path = directory / 'precision-original.json'
        if precision_path.exists() and read(precision_path) != precision:
            raise ValueError('A different precision draw already exists; preserve it')
        write(precision_path, precision)
        state['precision_draw_fingerprint'] = fingerprint(precision_path)
        write(directory / 'state.json', state)
    record = R.draw(school, drawn_by=drawn_by)
    write(original, record)
    state['draw_fingerprint'] = fingerprint(original)
    write(directory / 'state.json', state)
    return record


def maintenance_precision_findings(school, directory, state):
    """Released gates retain legacy exemptions; this explicit run needs its own50."""
    import stage_audit as A
    original = Path(directory) / 'precision-original.json'
    if not original.is_file() or fingerprint(original) != state.get('precision_draw_fingerprint'):
        return ['Maintenance precision draw missing or changed; draw and judge the fixed final sample'], {}
    drawn, reviewed = read(original), A.load(school, 'students')
    fields = ('population', 'sample', 'sample_hash', 'seed', 'worker', 'n')
    if not reviewed or any(drawn.get(key) != reviewed.get(key) for key in fields):
        return ['Maintenance precision review does not bind this run\'s fixed draw'], {}
    return A.findings(school, 'students')


def finish_stage06(school, directory, evaluate=None, precision_audit=None, home_audit=None):
    """Check fresh existing audit gates; this never accepts reviews or promotes."""
    import stage_gate
    seal = validate_seal(school, directory)
    state = read(Path(directory) / 'state.json')
    if seal.get('through') != 6 or not state.get('ready_for_reviews') or resume_index(state) != len(state.get('phase_names', OUTPUTS)):
        raise ValueError('Finish requires a certified stages0-6 candidate with unchanged outputs')
    evaluate = evaluate or stage_gate.evaluate
    state['final_gates'] = {}
    for n in range(7):
        try:
            state['final_gates'][str(n)] = evaluate(school, str(n))
        except (OSError, ValueError, KeyError) as exc:
            state['final_gates'][str(n)] = dict(gate='fail', open=1, items=['Gate evaluation failed: ' + str(exc)])
    home_items, home_counts = (home_audit or maintenance_home_findings)(school)
    attach_audit_findings(state['final_gates']['3'], home_items, home_counts, 'maintenance_home_audit')
    audit_items, audit_counts = (precision_audit(school) if precision_audit
                                 else maintenance_precision_findings(school, directory, state))
    student_gate = state['final_gates']['6']
    student_gate['maintenance_precision_audit'] = audit_counts
    if audit_items:
        existing = student_gate.get('unwaived_items', student_gate.get('items', []))
        items = list(dict.fromkeys(existing + audit_items))
        student_gate.update(gate='fail', items=items, unwaived_items=items,
                            open=max(student_gate.get('open') or 0, len(existing)) + sum(item not in existing for item in audit_items))
    passed = all(g.get('gate') == 'pass' and not g.get('open') and not g.get('waived_items') and not g.get('waiver')
                 for g in state['final_gates'].values())
    state['audit_artifacts'] = {
        name: dict(path=str(P.data(name, school)), fingerprint=fingerprint(P.data(name, school)))
        for name in ('audit-students.json', 'student-recall-check.json', 'native-student-acceptance.json')
    }
    state.update(status='ready_for_promotion' if passed else 'review_failed')
    if passed:
        state['finished'] = now()
    state['metrics'] = outcome_metrics(seal, state)
    write(Path(directory) / 'state.json', state)
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['stages', 'plan', 'preflight', 'research', 'research-batch', 'seal', 'local', 'submit', 'worker', 'status', 'certify', 'draw', 'finish', 'fork-audits'])
    parser.add_argument('school')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--repairs', type=Path)
    parser.add_argument('--drawn-by', default=os.environ.get('ATLAS_SESSION', ''))
    parser.add_argument('--json', action='store_true', help='Machine-readable stage advancement')
    parser.add_argument('--previous', type=Path, help='Prior research board with explicit whole-source review receipts')
    parser.add_argument('--out', type=Path, help='Write the research board to this file; existing files are preserved')
    parser.add_argument('--reviews', type=Path, help='Explicit whole-source decisions with exact current case bindings and receipt hashes')
    parser.add_argument('--batch-size', type=int, default=20, help='Maximum distinct sources in a research batch')
    parser.add_argument('--from-run', type=Path, help='Completed parent for a strictly audit-only refresh')
    parser.add_argument('--through', type=int, choices=[6], help='Private stages0-6 maintenance, including released schools; no copies/ledger work')
    parser.add_argument('--tests', action='store_true', help='Also preflight Git metadata, schema documentation and existing name lexicon')
    args = parser.parse_args(argv)
    try:
        if args.reviews and args.command != 'research':
            raise ValueError('--reviews is only supported by the research command')
        if args.command in ('research', 'research-batch'):
            import research_plan
            if args.out and (args.out.exists() or args.out.is_symlink()):
                raise ValueError('Research output already exists; preserve it and choose a new path: ' + str(args.out))
            board = research_plan.collect(args.school, read(args.previous) if args.previous else None)
            if args.reviews:
                board = research_plan.apply_reviews(board, read(args.reviews))
            if args.command == 'research-batch':
                board = research_plan.review_batch(board, args.batch_size)
            if args.out:
                # A previous board may be the only durable copy of human review work.
                with args.out.open('x') as handle:
                    json.dump(board, handle, indent=2, ensure_ascii=False)
                    handle.write('\n')
            print(json.dumps(board, indent=2, ensure_ascii=False) if args.json or args.command == 'research-batch'
                  else research_plan.render(board))
            return 0
        if args.command == 'stages':
            board = stage_board(args.school, through=args.through)
            print(json.dumps(board, indent=2) if args.json else render_stages(board))
            return 0
        if args.command == 'preflight':
            result = environment_preflight(args.school, tests=args.tests, through=args.through)
            print(json.dumps(result, indent=2))
            return 0 if result['ready'] else 1
        if args.command == 'plan':
            print(json.dumps(dict(school=args.school, data_root=str(P.CODE), code_commit=code_commit(),
                                  phases=[dict(name=n, argv=a) for n, a in phases(args.school) if args.through != 6 or n in ('build', 'diagnose', 'students')],
                                  gates=list(range(7)) if args.through == 6 else GATES,
                                  source_preflight=source_preflight(args.school),
                                  reviews='After certification: one fixed recall draw; fresh independent review; then existing accuracy workflow.'), indent=2))
            return 0
        if not args.run_dir or (args.command == 'seal' and not args.repairs):
            parser.error('--run-dir is required; seal also requires --repairs')
        if args.command == 'seal':
            result = seal_run(args.school, args.run_dir, args.repairs, through=args.through)
        elif args.command == 'fork-audits':
            if not args.from_run:
                parser.error('fork-audits requires --from-run')
            result = fork_audits(args.school, args.from_run, args.run_dir)
        elif args.command == 'local':
            result = run_local(args.school, args.run_dir)
        elif args.command == 'worker' and os.environ.get('ATLAS_CLOSEOUT_LOCAL_ATTEMPT'):
            local_producer(args.school, args.run_dir)
            result = worker(args.school, args.run_dir)
        else:
            with locked(args.run_dir):
                if args.command == 'status':
                    seal = read(args.run_dir / 'inputs.json')
                    state = read(args.run_dir / 'state.json')
                    result = dict(state, changed_inputs=changed_inputs(seal), metrics=outcome_metrics(seal, state))
                elif args.command == 'submit':
                    raise ValueError('CPU closeout runs locally: use closeout local from a code snapshot')
                elif args.command == 'worker':
                    raise ValueError('CPU worker must run inside closeout local from a code snapshot')
                elif args.command == 'certify':
                    result = certify(args.school, args.run_dir)
                elif args.command == 'finish':
                    result = finish_stage06(args.school, args.run_dir)
                else:
                    result = draw_once(args.school, args.run_dir, args.drawn_by)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if result.get('status') in ('phase_failed', 'gate_failed', 'preflight_failed', 'review_failed') else 0
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        print('Closeout stopped: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
