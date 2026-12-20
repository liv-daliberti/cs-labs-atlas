"""Replay the final exact proposal through real builder functions in memory."""
import collections
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
from pihier import students as S
from pihier.links import student_role_ok

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def main():
    proposal_path = REPORT / 'proposed-r8-consolidated-scientific-repairs.json'
    output = REPORT / 'r8-consolidated-scientific-repairs-worker-replay.json'
    assert not output.exists()
    proposal = json.loads(proposal_path.read_text())
    for binding in proposal['input_bindings'].values():
        assert sha(Path(binding['path'])) == binding['sha256']
    probe = json.loads(Path(proposal['input_bindings']['preimage_probe']['path']).read_text())
    raw = collections.defaultdict(dict)
    for row in probe['members']:
        raw[row['pi']][row['student']] = copy.deepcopy(row['pre_correction_member'])
    ctx = SimpleNamespace(here=P.CODE, school='epfl', n=collections.defaultdict(int),
                          pis=copy.deepcopy(json.loads(P.data('pis.json', 'epfl').read_text())))
    current_corrections = json.loads(Path(proposal['input_bindings']['shared_corrections']['path']).read_text())
    original_read = S.read
    original_additions = S.accepted_additions
    try:
        baseline = copy.deepcopy(raw)
        S.read = lambda path: copy.deepcopy(current_corrections)
        S.corrections(ctx, baseline)
        assert sum(map(len, baseline.values())) == 3979
        final = copy.deepcopy(raw)
        S.read = lambda path: [copy.deepcopy(c['identity_decision']) for c in proposal['identity_cases']]
        merges = S.identity_review(ctx, final)
        assert merges == len(proposal['identity_cases']) == 2
        for case in proposal['identity_cases']:
            pi = case['identity_decision']['pi']
            aid = case['identity_decision']['a'][0]
            bid = case['identity_decision']['b'][0]
            assert final[pi][aid] == case['expected_merged_pre_correction_member']
            assert bid not in final[pi]

        # Re-use researched() itself for all new rows. Existing researched
        # evidence is already present in the immutable preimage probe; feed
        # only proposed additions, with real school decisions still active.
        ctx.ge = collections.defaultdict(lambda: dict(students=[]))
        for group in proposal['few_students_records']:
            ctx.ge[group['pi']]['students'].extend(copy.deepcopy(group['students']))
        S.read = lambda path: [] if path.name in S.RESEARCHED_FILES else original_read(path)
        S.accepted_additions = lambda *args, **kwargs: []
        before_additions = sum(map(len, final.values()))
        S.researched(ctx, final, {})
        assert sum(map(len, final.values())) - before_additions == len(proposal['new_membership_cases'])
        additions = []
        for case in proposal['new_membership_cases']:
            row = final[case['pi']][case['expected_new_student_id']]
            assert row['name'] == case['name'] and row['identityScope'] == 'lab'
            assert len(row['relations']) == len(case['memberships'])
            for rel, membership in zip(row['relations'], case['memberships'], strict=True):
                student = membership['student']
                assert rel['type'] == 'researched_membership'
                assert rel['years'] == student['years'] and rel['role'] == student['role']
                assert rel['sources'] == S.researched_sources(student) + S.reviewed_additional_sources(student) + S.reviewed_additional_sources(dict(additional_sources=student.get('alias_evidence', [])))
            eligible = student_role_ok(row)
            unresolved = all(m['student'].get('student_status_unresolved') is True
                             and m['student'].get('reason_code') == 'hosted_predoctoral_degree_and_student_status_unproven'
                             for m in case['memberships'])
            assert eligible or unresolved, case['case_id']
            additions.append(dict(case_id=case['case_id'], person=row['person'], eligible_student=eligible,
                                  postimage_sha256=digest(row), source_observations=len(row['relations'])))

        # Replace prior scientific decisions at their original positions,
        # rather than stacking two guarded replacements for one member.
        replacement_by_digest = {}
        appended = []
        for case in proposal['correction_cases']:
            d = copy.deepcopy(case['correction'])
            assert digest(final[d['pi']][d['student']]) == d['expected_member_sha256']
            old = case['supersedes_existing_correction']
            if old is None:
                appended.append(d)
            else:
                assert digest(old) not in replacement_by_digest
                replacement_by_digest[digest(old)] = d
        combined = [copy.deepcopy(replacement_by_digest.get(digest(d), d)) for d in current_corrections] + appended
        assert sum(digest(d) in replacement_by_digest for d in current_corrections) == len(replacement_by_digest)
        targets = [(d['pi'], d['student']) for d in combined if d.get('school') == 'epfl' and d.get('expected_member_sha256')]
        assert len(targets) == len(set(targets))
        ctx.n = collections.defaultdict(int)
        S.read = lambda path: copy.deepcopy(combined)
        S.corrections(ctx, final)
    finally:
        S.read = original_read
        S.accepted_additions = original_additions

    corrections = []
    affected = set()
    for case in proposal['correction_cases']:
        d = case['correction']
        key = d['pi'], d['student']
        affected.add(key)
        row = final.get(d['pi'], {}).get(d['student'])
        if d['action'] == 'drop':
            assert row is None
        else:
            assert row['relations'] == d['relations'] and row['roles'] == d['roles']
        corrections.append(dict(case_id=case['case_id'], action=d['action'],
                                postimage_sha256=digest(row) if row else None))
    for case in proposal['identity_cases']:
        identity = case['identity_decision']
        affected.update((identity['pi'], identity[k][0]) for k in ('a', 'b'))
    unchanged = 0
    for pi, group in baseline.items():
        for sid, row in group.items():
            if (pi, sid) not in affected:
                assert final[pi][sid] == row, (pi, sid, row['name'])
                unchanged += 1
    drops = sum(c['correction']['action'] == 'drop' for c in proposal['correction_cases'])
    expected_population = 3979 + len(additions) - merges - drops
    assert sum(map(len, final.values())) == expected_population
    result = dict(school='epfl', author=proposal['author'], proposal=dict(file=proposal_path.name, sha256=sha(proposal_path)),
                  method='Actual pihier.students.identity_review then researched(new rows only, real school decisions) then combined corrections, entirely in memory over the3981-row immutable preimage probe.',
                  scientific_inputs_changed=False, native_written=False, independent_approval=False,
                  counts=dict(raw_preimages=len(probe['members']), baseline_members=3979, within_lab_merges=merges,
                              guarded_corrections=len(corrections), scope_drops=drops, new_people=len(additions),
                              eligible_new_students=sum(c['eligible_student'] for c in additions),
                              post_correction_members=expected_population, unaffected_members_verified_byte_equivalent=unchanged),
                  all_exact_postimages_verified=True, all_new_memberships_verified=True,
                  new_membership_checks=additions, correction_checks=corrections, issues=[])
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), counts=result['counts'])))


if __name__ == '__main__':
    main()
