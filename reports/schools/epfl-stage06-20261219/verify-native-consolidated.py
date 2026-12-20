"""Verify a private native against an exact applied proposal and frozen inputs."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import atlas_paths as P
import overlay_root as O
import school_closeout as C
from pihier import students as S

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--job', type=int, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--proposal', required=True)
    parser.add_argument('--input-manifest', required=True)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--replay', required=True)
    args = parser.parse_args()
    output, run = Path(args.output), Path(args.run)
    assert output.resolve().is_relative_to(P.SCRATCH.resolve()) and not output.exists()
    assert run.resolve().is_relative_to(BASE.resolve())
    generic_state = json.loads((run / 'state.json').read_text()) if (run / 'state.json').exists() else None
    if generic_state:
        assert generic_state['status'] in {'awaiting_completion', 'review_ready', 'review_failed', 'ready_for_promotion'}
        assert generic_state['phases'] == ['build', 'diagnose', 'students']
        assert str(generic_state['job']) == str(args.job)
        manifest = json.loads(Path(args.input_manifest).read_text())
        producer = (manifest.get('audit_refresh') or {}).get('native_code_commit', manifest['code_commit'])
    else:
        assert (run / 'worker.done').read_text().strip() == 'done'
        producer = (run / 'code.commit').read_text().strip()
    scheduler = subprocess.check_output(['sacct', '-n', '-j', str(args.job), '--format=JobID,State,ExitCode,Elapsed,MaxRSS', '-P'], text=True)
    summary = next(line.split('|') for line in scheduler.splitlines() if line.split('|')[0] == str(args.job))
    assert summary[1:3] == ['COMPLETED', '0:0'], summary
    proposal_path, seal_path = Path(args.proposal), Path(args.input_manifest)
    baseline_path, replay_path = Path(args.baseline), Path(args.replay)
    assert proposal_path.resolve().parent == REPORT
    proposal = json.loads(proposal_path.read_text())
    seal = json.loads(seal_path.read_text())
    replay = json.loads(replay_path.read_text())
    repair_scope = seal.get('repairs', seal)
    assert repair_scope['scientific_proposal_sha256'] == sha(proposal_path) == replay['proposal']['sha256']
    assert not replay['issues'] and replay['all_exact_postimages_verified'] and replay['all_new_memberships_verified']
    expected = replay['counts']
    for frozen_path in ((proposal_path,) if generic_state else (proposal_path, seal_path)):
        relative = frozen_path.resolve().relative_to(REPORT.parents[2])
        committed = subprocess.check_output(['git', 'show', f'{producer}:{relative}'])
        assert hashlib.sha256(committed).hexdigest() == sha(frozen_path), str(relative)
    if generic_state:
        assert seal['through'] == 6 and seal['scope_frozen']
        if seal.get('audit_refresh'):
            refresh = seal['audit_refresh']
            assert refresh['native_code_commit'] == producer and refresh['audit_code_commit'] == seal['code_commit']
            assert refresh['native_phase_complete'] is True
        else:
            assert seal['code_commit'] == producer
    changed = [path for path, item in seal['inputs'].items() if C.fingerprint(path, item['content']) != item['fingerprint']]
    assert not changed, changed
    # The overlay receipt also inventories non-data files. A new empty
    # incremental-builder lock predates this native; preserve and identify
    # it explicitly while requiring every original data file to match.
    canonical_deltas = O.verify(P.CODE, 'epfl')
    overlay = json.loads((Path(P.CODE) / '.overlay.json').read_text())
    original_hashes = json.loads((Path(P.CODE) / O.RECEIPT).read_text())
    canonical_base = Path(overlay['schools_tree']).parent if overlay['layout'] == 'school' else Path(overlay['main'])
    operational_locks = []
    for relative in canonical_deltas:
        path = canonical_base / relative
        assert relative not in original_hashes and path.name == '.incremental-build.lock' and path.parent.name == 'derived', relative
        assert path.is_file() and path.stat().st_size == 0, relative
        operational_locks.append(dict(path=str(path), bytes=0, sha256=sha(path)))
    pis = json.loads(P.data('pis.json', 'epfl').read_text())
    students_path = P.data('students.json', 'epfl')
    students = json.loads(students_path.read_text())
    members = {(pi, r['person']): r for pi, rows in students.items() for r in rows}
    report = json.loads(P.data('report.json', 'epfl').read_text())
    assert len(pis) == repair_scope['expected_pis'] and len(members) == expected['post_correction_members']
    assert report['provenance']['code']['commit'] == producer
    assert report['provenance']['code']['snapshot'] is True and report['provenance']['code']['dirty'] is False
    assert baseline_path.resolve().is_relative_to(BASE.resolve())
    old = {(pi, r['person']): r for pi, rows in json.loads(baseline_path.read_text()).items() for r in rows}
    assert len(old) == expected['baseline_members']
    affected = set()
    for case in proposal['correction_cases']:
        d = case['correction']
        key = d['pi'], d['student']
        affected.add(key)
        if d['action'] == 'drop':
            assert key not in members
        else:
            row = members[key]
            assert row['relations'] == d['relations'] and row['roles'] == d['roles'], case['case_id']
    for case in proposal['identity_cases']:
        d = case['identity_decision']
        pi, aid, bid = d['pi'], d['a'][0], d['b'][0]
        affected.update([(pi, aid), (pi, bid)])
        assert (pi, bid) not in members and bid in members[pi, aid]['merged']
        assert d['b'][1] in members[pi, aid]['aliases']
    unchanged = 0
    for key, row in old.items():
        if key not in affected:
            assert members[key] == row, (key, row['name'])
            unchanged += 1
    assert unchanged == expected['unaffected_members_verified_byte_equivalent']
    for case in proposal['new_membership_cases']:
        row = members[case['pi'], case['expected_new_student_id']]
        assert row['name'] == case['expected_native_name'] and row.get('aliases', []) == case['expected_native_aliases']
        assert row['identityScope'] == 'lab'
        assert len(row['relations']) == len(case['memberships'])
        for rel, membership in zip(row['relations'], case['memberships'], strict=True):
            student = membership['student']
            sources = S.researched_sources(student) + S.reviewed_additional_sources(student) + S.reviewed_additional_sources(dict(additional_sources=student.get('alias_evidence', [])))
            assert rel == dict(type='researched_membership', role=student['role'], years=student['years'], sources=sources,
                               **({'auto': True} if student.get('auto') else {})), case['case_id']
        assert row['roles'] == list(dict.fromkeys(m['student']['role'] for m in case['memberships']))
    gates = (list(generic_state['gates'].values()) if generic_state else
             [json.loads(line) for line in (run / 'gates.log').read_text().splitlines() if line.startswith('{')])
    assert {g['stage'] for g in gates} == set(range(7))
    for gate in gates:
        if gate['stage'] < 6:
            assert gate['gate'] == 'pass' and gate['open'] == 0 and not gate.get('waived_items') and not gate.get('waiver'), gate
    products = [dict(name=name, path=str(P.data(name, 'epfl')), sha256=sha(P.data(name, 'epfl')),
                     bytes=P.data(name, 'epfl').stat().st_size)
                for name in ['pis.json', 'students.json', 'report.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz']]
    result = dict(school='epfl', job=args.job, producer_commit=producer, scheduler=scheduler.splitlines(),
                  native_build_job=(seal.get('audit_refresh') or {}).get('native_job', args.job),
                  native_build_terminal=(seal.get('audit_refresh') or {}).get('native_terminal'),
                  audit_refresh=seal.get('audit_refresh'),
                  proposal_sha256=sha(proposal_path), input_manifest_sha256=sha(seal_path),
                  baseline_binding=dict(path=str(baseline_path), sha256=sha(baseline_path)),
                  actual_replay_binding=dict(path=str(replay_path), sha256=sha(replay_path)),
                  pis=len(pis), members=len(members), verified_correction_postimages=len(proposal['correction_cases']),
                  verified_new_people=len(proposal['new_membership_cases']),
                  verified_new_source_observations=sum(len(c['memberships']) for c in proposal['new_membership_cases']),
                  verified_within_lab_merges=len(proposal['identity_cases']),
                  unchanged_previous_native_members=unchanged, unchanged_registered_inputs=len(seal['inputs']),
                  canonical_original_derived_and_listings_unchanged=True,
                  canonical_added_empty_operational_locks=operational_locks,
                  products=products, gates=gates,
                  final_precision50_or_recall30_approved=False, canonical_promoted=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), pis=len(pis), members=len(members),
                          unchanged_inputs=len(seal['inputs']), unchanged_members=unchanged,
                          gates=[dict(stage=g['stage'], gate=g['gate'], open=g['open']) for g in gates])), flush=True)


if __name__ == '__main__':
    main()
