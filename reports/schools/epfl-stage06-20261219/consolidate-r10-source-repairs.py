"""Freeze exact source repairs against a bound native and authoritative store."""
import argparse
import collections
import copy
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
import evidence_store as E
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def unique(values):
    seen, result = set(), []
    for value in values:
        key = digest(value)
        if key not in seen:
            seen.add(key)
            result.append(copy.deepcopy(value))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    plan_path, output = Path(args.plan), Path(args.output)
    assert output.resolve().parent == REPORT and not output.exists()
    plan = json.loads(plan_path.read_text())
    assert plan['source_pass_complete'] is True
    baseline_round = plan['native_round']
    assert re.fullmatch(r'R[0-9]+', baseline_round)
    target_round = plan.get('target_round', f'R{int(baseline_round[1:]) + 1}')
    assert re.fullmatch(r'R[0-9]+', target_round) and target_round != baseline_round
    assert plan['scientific_mutations_authorized_by_this_plan'] is False
    assert plan['native_bindings'] == R.bindings('epfl')
    assert not E.check_view('epfl', root=P.CODE)
    for binding in plan['source_fact_bindings']:
        assert sha(REPORT / binding['file']) == binding['sha256']
    parts = {}
    for binding in plan['parts']:
        path = REPORT / binding['file']
        assert path.parent == REPORT and sha(path) == binding['sha256']
        part = json.loads(path.read_text())
        assert part['scientific_inputs_changed'] is False
        parts[path.name] = part
    native_path = P.data('students.json', 'epfl')
    native = {(pi, r['person']): r for pi, rows in R._students('epfl').items() for r in rows}
    probe_path = Path(plan.get('preimage_probe', BASE / 'all-member-preimages-r9-repair-inputs.json'))
    assert probe_path.resolve().is_relative_to(BASE.resolve())
    probe = json.loads(probe_path.read_text())
    raw = {(r['pi'], r['student']): r for r in probe['members']}
    by_target = collections.defaultdict(list)
    additions = {}
    identities = [copy.deepcopy(c) for part in parts.values() for c in part.get('identity_cases', [])]
    identity_preimages = {(c['identity_decision']['pi'], c['identity_decision']['a'][0]): c['expected_merged_pre_correction_member'] for c in identities}
    assert len(identity_preimages) == len(identities)
    for filename, part in parts.items():
        for case in part.get('correction_cases', []):
            d = case['correction']
            key = d['pi'], d['student']
            assert case.get('baseline_native_member', case.get('R9_native_member')) == native[key]
            expected_preimage = identity_preimages.get(key, raw[key]['pre_correction_member'])
            assert case['pre_correction_member'] == expected_preimage
            assert d['expected_member_sha256'] == digest(expected_preimage)
            by_target[key].append((filename, case))
        for case in part.get('new_membership_cases', []):
            pi, name, sid = case['pi'], case['name'], case['expected_new_student_id']
            key = pi, sid
            assert sid == S.external_member_id('epfl', pi, name, lab_scoped=True)
            assert key not in raw and key not in native
            assert not R.is_recorded(name, [r for (q, _), r in native.items() if q == pi]), (pi, name)
            if key not in additions:
                additions[key] = dict(case_id=f'{pi}|{sid}|{target_round}-consolidated-new-membership', pi=pi, name=name, expected_new_student_id=sid, memberships=[], proposal_provenance=[])
            entry = additions[key]
            assert entry['name'] == name
            for membership in case['memberships']:
                student = membership['student']
                assert student['name'] == name and student['relationship'] == 'membership' and student['lab_scoped_identity'] is True
                if membership not in entry['memberships']:
                    entry['memberships'].append(copy.deepcopy(membership))
            entry['proposal_provenance'].append(dict(file=filename, sha256=sha(REPORT / filename), original_case_id=case['case_id']))
    store_corrections = list(E.find('epfl', 'student-corrections.json'))
    cases, overlaps = [], []
    for key, candidates in sorted(by_target.items()):
        row, pre = native[key], copy.deepcopy(raw[key])
        if key in identity_preimages:
            pre['pre_correction_member'] = identity_preimages[key]
            pre['expected_member_sha256'] = digest(identity_preimages[key])
        decisions = [c['correction'] for _, c in candidates]
        drops = [d for d in decisions if d['action'] == 'drop']
        assert not drops or len(decisions) == 1, ('A scoped drop conflicts with another positive mutation; resolve explicitly.', key)
        assert all(d['action'] in {'replace_relations', 'drop'} for d in decisions)
        removed, added = [], []
        for d in decisions:
            if d['action'] == 'drop':
                continue
            removed.extend(r for r in row['relations'] if r not in d['relations'])
            added.extend(r for r in d['relations'] if r not in row['relations'])
        relations = unique([r for r in row['relations'] if r not in removed] + added)
        assert relations or drops
        evidence = unique([s for d in decisions for s in d.get('evidence', [])] + [s for r in relations for s in r['sources']])
        decision = dict(school='epfl', pi=key[0], student=key[1], action='drop' if drops else 'replace_relations', expected_member_sha256=pre['expected_member_sha256'], reason=' '.join(dict.fromkeys(d['reason'] for d in decisions)), evidence=evidence)
        if not drops:
            decision.update(relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)))
        holds = unique([hold for d in decisions for hold in d.get('source_holds', [])])
        if holds:
            decision['source_holds'] = holds
        existing = [x for x in store_corrections if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(existing) <= 1, key
        for _, c in candidates:
            assert c.get('supersedes_evidence_id') == (existing[0][0] if existing else None), key
            assert c['supersedes_existing_correction'] == (existing[0][-1] if existing else None), key
        case = dict(case_id=f'{key[0]}|{key[1]}|{target_round}-consolidated-correction', name=row['name'], correction=decision, baseline_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=existing[0][0] if existing else None, supersedes_existing_correction=existing[0][-1] if existing else None, proposal_provenance=[dict(file=fn, sha256=sha(REPORT / fn), original_case_id=c['case_id']) for fn, c in candidates])
        if len(candidates) > 1:
            overlaps.append(dict(target=list(key), original_case_ids=[c['case_id'] for _, c in candidates], complete_baseline_relation_preimage=row['relations'], removed_baseline_relations=unique(removed), added_relations=unique(added), resolved_relations=relations, qualification='Union of explicit relation-level source repairs against the exact common frozen native baseline, never last-writer replacement. Exact independent review must adjudicate all combined source roles/times.'))
        cases.append(case)
    for identity in identities:
        decision = identity['identity_decision']
        linked = next(c for c in cases if (c['correction']['pi'], c['correction']['student']) == (decision['pi'], decision['a'][0]))
        identity['original_part_coupled_correction_case_id'] = identity['coupled_correction_case_id']
        identity['coupled_correction_case_id'] = linked['case_id']
        linked['coupled_identity_case_id'] = identity['case_id']
    groups = collections.defaultdict(list)
    for case in additions.values():
        groups[case['pi']].extend(m['student'] for m in case['memberships'])
    existing_groups = list(E.find('epfl', 'few-students-evidence.json'))
    by_pi = {r[-1]['pi']: r for r in existing_groups}
    assert len(by_pi) == len(existing_groups)
    operations = []
    for pi, students in sorted(groups.items()):
        old = by_pi.get(pi)
        record = copy.deepcopy(old[-1]) if old else dict(pi=pi, students=[], note=f'Consolidated source-bound EPFL {target_round} repair observations; independent exact case approval and application receipt required.')
        old_count = len(record['students'])
        record['students'].extend(copy.deepcopy(students))
        if old:
            assert record['students'][:old_count] == old[-1]['students']
            assert all(record[k] == v for k, v in old[-1].items() if k != 'students')
        operations.append(dict(pi=pi, action='supersede' if old else 'add', supersedes_evidence_id=old[0] if old else None, before_record=old[-1] if old else None, before_record_sha256=digest(old[-1]) if old else None, record=record, case_ids=[c['case_id'] for c in additions.values() if c['pi'] == pi]))
    fixture = collections.defaultdict(dict)
    for c in additions.values():
        fixture[c['pi']][c['expected_new_student_id']] = dict(person=c['expected_new_student_id'], name=c['name'], roles=list(dict.fromkeys(m['student']['role'] for m in c['memberships'])), relations=[dict(type='researched_membership', role=m['student']['role'], years=m['student']['years'], sources=S.researched_sources(m['student']) + S.reviewed_additional_sources(m['student'])) for m in c['memberships']], identityScope='lab')
        aliases = list(dict.fromkeys(a for m in c['memberships'] for a in m['student'].get('reviewed_aliases', [])))
        if aliases:
            fixture[c['pi']][c['expected_new_student_id']]['aliases'] = aliases
    ctx = SimpleNamespace(pis=[dict(pi=pi) for pi in fixture], n=collections.defaultdict(int), initials_merges=[])
    fixture_before = copy.deepcopy(fixture)
    merge_count = S.merge_within_lab(ctx, fixture)
    if merge_count:
        collisions = []
        for pi, members in fixture.items():
            for sid, member in members.items():
                if member.get('merged'):
                    ids = [sid] + member['merged']
                    collisions.append(dict(pi=pi, survivor=member, original_new_members=[fixture_before[pi][i] for i in ids], new_case_ids=[additions[pi, i]['case_id'] for i in ids]))
        diagnostic = BASE / (plan_path.stem + '.new-name-collision-diagnostic.json')
        value = dict(plan_binding=dict(path=str(plan_path), sha256=sha(plan_path)), status='stopped_before_consolidated_proposal_no_scientific_or_native_writes', merge_count=merge_count, collisions=collisions, builder_name_match_counters=dict(ctx.n), builder_initials_merges=ctx.initials_merges, qualification='Established automatic name matching is not a scientific identity verdict. Preserve original source cases; resolve/protect each candidate before freezing a consolidated proposal.')
        if diagnostic.exists():
            assert json.loads(diagnostic.read_text()) == value
        else:
            diagnostic.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(dict(stopped_name_collisions=merge_count, diagnostic=str(diagnostic), sha256=sha(diagnostic))), flush=True)
    assert merge_count == 0, 'New proposals collide after established name normalization; protect identity before freezing.'
    for c in additions.values():
        actual = fixture[c['pi']][c['expected_new_student_id']]
        c['expected_native_name'] = actual['name']
        c['expected_native_aliases'] = actual.get('aliases', [])
    for layer, records in [('student-corrections', [c['correction'] for c in cases]), ('student-identity-review', [c['identity_decision'] for c in identities]), ('few-students-evidence', [op['record'] for op in operations])]:
        assert not validate(records, json.loads((REPORT.parents[2] / f'schemas/{layer}.schema.json').read_text())), layer
    paths = dict(students=native_path, preimage_probe=probe_path, shared_corrections=E.shared_dir(P.CODE) / 'student-corrections.json', shared_identities=E.shared_dir(P.CODE) / 'student-identity-review.json', few_students=E.school_dir('epfl', P.CODE) / 'few-students-evidence.json')
    all_case_ids = [c['case_id'] for c in identities + cases + list(additions.values())]
    assert len(all_case_ids) == len(set(all_case_ids))
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_actual_full_gather_exhaustive_exact_independent_review_and_fresh20', native_round=baseline_round, scientific_inputs_changed=False, native_changed=False, native_job=plan.get('native_job', 33028239), plan_binding=dict(path=str(plan_path), sha256=sha(plan_path)), input_bindings={name: dict(path=str(p), sha256=sha(p)) for name, p in paths.items()}, proposal_parts=plan['parts'], independent_source_facts_and_errata=plan['source_fact_bindings'], identity_cases=identities, correction_cases=cases, new_membership_cases=list(additions.values()), all_case_ids=all_case_ids, overlap_resolutions=overlaps, few_students_store_operations=operations, authoritative_evidence_store=str(E.store_path('epfl').resolve()), source_holds=[dict(file=fn, sha256=sha(REPORT / fn), qualification='All literal positive holds, before-window records and unproved identity/role/scope claims retained in immutable linked part; never absence evidence.') for fn in parts], counts=dict(identities=len(identities), guarded_corrections=len(cases), new_people=len(additions), new_source_observations=sum(len(c['memberships']) for c in additions.values()), few_student_store_records=len(operations), few_group_supersedes=sum(op['action'] == 'supersede' for op in operations), preserved_old_few_entries=sum(len(op['before_record']['students']) for op in operations if op['before_record']), overlapping_member_repairs=len(overlaps), all_exact_cases=len(all_case_ids)), qualification='No scientific application or final gate signoff authorized. Every original case/source and held positive fact remains bound. Complete actual full-gather replay must verify all guarded preimages, aliases, exact new roles/years/sources and every unaffected member before exact independent approval. Fresh20 and subsequent new-native fixed50/30 reviews remain mandatory.')
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
