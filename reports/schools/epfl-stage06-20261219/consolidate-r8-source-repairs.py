"""Combine frozen reviewed-source proposals into one exact scientific batch."""
import collections
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
PARTS = {
    'proposed-r8-role-date-repairs.v2.json': 'b22a74ad9d3bd1ce920553aefb663e08fe4b84afa63b5b080770cd38458e6ed3',
    'proposed-v1-existing-student-roles.json': '6d6b3d73dbcaa6c67404b21b1394e494e2215f59b55c8da5e3ddb09488be319e',
    'proposed-v2-source-role-repairs.json': '5c059b24ff4062f5ba09d7162f81dd02dceb904412e2254a06575b73881d6827',
    'proposed-asl-source-episode-repairs.json': '115a984a574a361bb366f1dbe9aae48787e7e181b6de366ffbd63cbeafa178d9',
    'proposed-complete-historical-roster-repairs.json': 'c8316e95f08260f241ac077829685d58089f02a4a0dc8bca2fadeafafdc59446',
    'proposed-ban-source-identity-and-guard.json': 'f7d7e1398889b0294aefd49f76cfb706f024bdf2c7b9ffcbb878222ad5f5c62d',
    'proposed-dang-source-identity-and-guard.json': '9ace85eb3a813b28e5f420cbfae9f7a1c0f8887584e3be5eec9129079da26cfd',
    'proposed-systemf-exact-memberships.json': '2e7fd5b8cdfa507fa3ee5cf0671485ac90deda2d4a51217f08e847ddaf7a246e',
    'proposed-v1-person-card-memberships.v2.json': 'f9edd3a5098c8c0f341326a90d065489b61537e960c2a7c8a973c7e9a0d668df',
    'proposed-r8-custom-roster-memberships.json': 'fc2ac8ced3ae5278804cb1f5095ca6418ebd36f793d814612925b7ab47f162f0',
    'proposed-v2-additional-current-memberships.json': '5457a94e5c8492cb70d25207e16fc7e304754fea3003b86d405f5880d9068f53',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def main():
    output = REPORT / 'proposed-r8-consolidated-scientific-repairs.json'
    assert not output.exists(), 'Preserve frozen exact proposals'
    parts = {}
    for filename, expected in PARTS.items():
        path = REPORT / filename
        assert sha(path) == expected, filename
        parts[filename] = json.loads(path.read_text())
    # The complete LASeR cohort has its own source-bound exact proposal. Do
    # not freeze the final batch while that source audit is still running.
    laser_path = REPORT / 'proposed-laser-source-scope-repairs.json'
    parts[laser_path.name] = json.loads(laser_path.read_text())
    part_bindings = [dict(file=fn, sha256=sha(REPORT / fn)) for fn in parts]
    native_path = P.data('students.json', 'epfl')
    native = {(pi, r['person']): r for pi, rows in json.loads(native_path.read_text()).items() for r in rows}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    raw = {(r['pi'], r['student']): r for r in probe['members']}
    corrections_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corrections = json.loads(corrections_path.read_text())
    cases, overlaps = {}, []
    correction_parts = list(parts)[:5] + [laser_path.name]
    for filename in correction_parts:
        for candidate in parts[filename]['cases']:
            c = copy.deepcopy(candidate)
            d = c['correction']
            key = (d['pi'], d['student'])
            assert c['R8_native_member'] == native[key]
            assert c['pre_correction_member'] == raw[key]['pre_correction_member']
            assert d['expected_member_sha256'] == raw[key]['expected_member_sha256']
            if key in cases:
                assert filename == 'proposed-complete-historical-roster-repairs.json'
                previous = cases[key]
                assert key[0] in {'Mark Pauly', 'Pascal Frossard'}
                overlaps.append(dict(target=list(key), name=c['name'],
                                     superseded_unapplied_case_id=previous['case_id'],
                                     superseded_part=previous['proposal_provenance']['file'],
                                     selected_case_id=c['case_id'], selected_part=filename,
                                     reason='Complete independently researched historical/card source family supersedes narrower unapplied draft. No store write occurred. Jae2024 and all independently sourced episodes remain.'))
            c['proposal_provenance'] = dict(file=filename, sha256=sha(REPORT / filename), original_case_id=c['case_id'])
            c['case_id'] = f'{key[0]}|{key[1]}|consolidated-correction'
            cases[key] = c
    assert len(overlaps) == 14
    identities = []
    for filename in ['proposed-ban-source-identity-and-guard.json', 'proposed-dang-source-identity-and-guard.json']:
        part = parts[filename]
        decision = part['identity_decision']
        d = part['correction']
        key = d['pi'], d['student']
        assert key not in cases
        identity_case_id = part['case_ids'][0]
        correction_case_id = f'{key[0]}|{key[1]}|consolidated-correction'
        identities.append(dict(case_id=identity_case_id, identity_decision=copy.deepcopy(decision),
                               coupled_correction_case_id=correction_case_id,
                               unmerged_pre_correction_members=part['unmerged_pre_correction_members'],
                               expected_merged_pre_correction_member=part['expected_merged_pre_correction_member'],
                               native_records_before=part['native_records_before'],
                               proposal_provenance=dict(file=filename, sha256=sha(REPORT / filename))))
        cases[key] = dict(case_id=correction_case_id, name=decision['canonical_name'], correction=copy.deepcopy(d),
                          coupled_identity_case_id=identity_case_id,
                          pre_correction_member=part['expected_merged_pre_correction_member'],
                          R8_native_member=native[key], supersedes_existing_correction=part['supersedes_existing_correction'],
                          proposal_provenance=dict(file=filename, sha256=sha(REPORT / filename)))

    # Bind every superseded scientific row to its exact active store record.
    store_rows = list(E.find('epfl', 'student-corrections.json'))
    for c in cases.values():
        old = c['supersedes_existing_correction']
        if old is not None:
            matching = [row for row in store_rows if row[-1] == old]
            assert len(matching) == 1, (c['case_id'], len(matching))
            c['supersedes_evidence_id'] = matching[0][0]
        else:
            c['supersedes_evidence_id'] = None
        d = c['correction']
        old_matches = [r for r in corrections if r.get('school') == 'epfl' and r.get('pi') == d['pi']
                       and r['student'] in [d['student']] + c['pre_correction_member'].get('merged', [])]
        assert old_matches == ([old] if old is not None else [])

    additions, addition_keys = [], set()
    for filename in ['proposed-systemf-exact-memberships.json', 'proposed-v1-person-card-memberships.v2.json',
                     'proposed-r8-custom-roster-memberships.json', 'proposed-v2-additional-current-memberships.json',
                     'proposed-r8-role-date-repairs.v2.json', 'proposed-complete-historical-roster-repairs.json']:
        part = parts[filename]
        source_cases = part['new_membership_cases'] if filename in {'proposed-r8-role-date-repairs.v2.json', 'proposed-complete-historical-roster-repairs.json'} else part['cases']
        for original in source_cases:
            pi = original.get('pi', part.get('pi'))
            memberships = copy.deepcopy(original.get('memberships') or [dict(student=original['student'])])
            name = memberships[0]['student']['name']
            sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
            key = pi, sid
            assert key not in addition_keys and key not in raw and key not in native and key not in cases, (pi, name)
            assert all(m['student']['name'] == name and m['student']['lab_scoped_identity'] is True
                       and m['student']['relationship'] == 'membership' for m in memberships)
            addition_keys.add(key)
            additions.append(dict(case_id=f'{pi}|{sid}|consolidated-new-membership', pi=pi, name=name,
                                  expected_new_student_id=sid, memberships=memberships,
                                  proposal_provenance=dict(file=filename, sha256=sha(REPORT / filename), original_case_id=original['case_id'])))
    assert len(additions) == 397
    few_groups = collections.defaultdict(list)
    for c in additions:
        few_groups[c['pi']].extend(m['student'] for m in c['memberships'])
    few_records = [dict(pi=pi, students=rows,
                        note='Complete independently reviewed source-bound EPFL R8 repair batch. Individual case/source bindings retained in the consolidated proposal and application receipt.') for pi, rows in sorted(few_groups.items())]
    for layer, rows in [('student-corrections', [c['correction'] for c in cases.values()]),
                        ('student-identity-review', [c['identity_decision'] for c in identities]),
                        ('few-students-evidence', few_records)]:
        assert not validate(rows, json.loads((REPORT.parents[2] / f'schemas/{layer}.schema.json').read_text()))
    source_facts = [dict(file=p.name, sha256=sha(p)) for p in sorted(REPORT.glob('independent-*.json'))
                    if any(term in p.name for term in ['source-facts', 'source-cohort-review', 'recall-r8-diagnostic-review'])]
    all_case_ids = [c['case_id'] for c in identities] + [c['case_id'] for c in cases.values()] + [c['case_id'] for c in additions]
    assert len(all_case_ids) == len(set(all_case_ids))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exhaustive_exact_independent_review_and_fresh20',
                  scientific_inputs_changed=False, native_job=33026033,
                  input_bindings=dict(students=dict(path=str(native_path), sha256=sha(native_path)),
                                      preimage_probe=dict(path=str(probe_path), sha256=sha(probe_path)),
                                      shared_corrections=dict(path=str(corrections_path), sha256=sha(corrections_path)),
                                      shared_identities=dict(path=str(E.shared_dir(P.CODE) / 'student-identity-review.json'), sha256=sha(E.shared_dir(P.CODE) / 'student-identity-review.json')),
                                      few_students=dict(path=str(E.school_dir('epfl', P.CODE) / 'few-students-evidence.json'), sha256=sha(E.school_dir('epfl', P.CODE) / 'few-students-evidence.json'))),
                  proposal_parts=part_bindings, independent_source_facts_and_errata=source_facts,
                  overlap_resolutions=overlaps, identity_cases=identities,
                  correction_cases=sorted(cases.values(), key=lambda c: c['case_id']),
                  new_membership_cases=additions, few_students_records=few_records,
                  all_case_ids=all_case_ids,
                  source_holds=[dict(file=fn, sha256=sha(REPORT / fn), qualification='Retain every positive source hold/uncertainty in this immutable linked artifact; none is absence evidence.') for fn in parts],
                  counts=dict(identities=len(identities), guarded_corrections=len(cases),
                              new_people=len(additions), new_source_observations=sum(len(c['memberships']) for c in additions),
                              few_student_store_records=len(few_records), all_exact_cases=len(all_case_ids),
                              superseded_unapplied_narrow_drafts=len(overlaps)),
                  qualification='Only this exact artifact, all case IDs, and all linked source-facts errata can receive mutation approval. Source-facts reports and earlier unapplied drafts are not approvals. Both identity merges and coupled refreshed guards must be applied together. No fake recovery, absence from inaccessible sources, global role change, seed/threshold change, native promotion or passing Stage6 signoff.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), counts=result['counts'])))


if __name__ == '__main__':
    main()
