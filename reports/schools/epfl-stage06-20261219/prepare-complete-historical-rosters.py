"""Freeze exact historical-roster proposals; never mutate scientific inputs."""
import collections
import copy
import hashlib
import json
import re
import runpy
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-complete-historical-roster-repairs.json'
    assert not output.exists(), 'Preserve frozen proposals'
    facts_path = REPORT / 'independent-r8-error-source-cohort-review.json'
    assert sha(facts_path) == 'f0538f606518f015a1b541e9f2c0267a66547e3e685bb8c5e0b37b71d7ef4d30'
    facts = json.loads(facts_path.read_text())
    native_path = P.data('students.json', 'epfl')
    native = {(pi, r['person']): r for pi, rows in json.loads(native_path.read_text()).items() for r in rows}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    pre = {(r['pi'], r['student']): r for r in json.loads(probe_path.read_text())['members']}
    corrections_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corrections = json.loads(corrections_path.read_text())
    cases, additions, holds, coverage = [], [], [], []

    def proof(source, quote=None):
        url = source.get('url') or source['source_url']
        quote = quote or source['quote']
        version = H['original'](url, source['sha256'])
        assert version and R.norm_text(quote) in R.page_text(version['raw']), (url, quote)
        return dict(url=url, sha256=source['sha256'], quote=quote)

    def relation(role, years, sources, basis, **kw):
        return dict(type='researched_membership', role=role, years=years, sources=sources,
                    years_basis=basis, programme_span_not_asserted=True,
                    degree_conferral_not_asserted=True, **kw)

    def case(key, relations, source_holds, why, trace):
        pi, sid = key
        row = native[key]
        old = [r for r in corrections if r.get('school') == 'epfl' and r.get('pi') == pi
               and r['student'] in [sid] + pre[key]['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        unique = []
        for rel in relations:
            if rel not in unique:
                unique.append(rel)
        assert unique
        decision = dict(school='epfl', pi=pi, student=sid, action='replace_relations',
                        expected_member_sha256=pre[key]['expected_member_sha256'],
                        relations=unique, roles=list(dict.fromkeys(r['role'] for r in unique if r.get('role'))),
                        reason=why, evidence=[s for rel in unique for s in rel['sources']], source_holds=source_holds)
        cases.append(dict(case_id=f'{pi}|{sid}|complete-historical-roster', name=row['name'],
                          correction=decision, pre_correction_member=pre[key]['pre_correction_member'],
                          R8_native_member=row, supersedes_existing_correction=old[0] if old else None,
                          source_facts=trace))

    # LTS4: account for every historical entry before selecting windowed roles.
    source = facts['LTS4']['source_receipt']
    source_hash = source['sha256']
    existing, missing = collections.defaultdict(list), collections.defaultdict(list)
    for f in facts['LTS4']['all421_entry_source_role_date_facts']:
        i, raw = f['source_entry_index'], f['raw_source_entry']
        p = proof(source, raw['quote'])
        cov = dict(source_entry_index=i, name=raw['source_name'], disposition=f['source_safe_action'])
        coverage.append(cov)
        if f['scope_disposition'] != 'owned_single_PI_lab_historical_episode':
            holds.append(dict(source=p, source_fact=f, qualification='Hold only this foreign-hosted project; preserve other positive hosted episodes.'))
            continue
        if not f['active_window_role_years']:
            continue
        if f['literal_source_role_class'] == 'phd_alumnus_source_event':
            holds.append(dict(source=p, source_fact=f, qualification='Printed thesis-title year retained as source event metadata. Existing owned and institutional doctoral event years survive; no competing programme end or new active-student point.'))
            continue
        matches = f['existing_same_PI_candidates']
        if matches:
            assert len(matches) == 1
            existing['Pascal Frossard', matches[0]['person']].append(f)
        elif f['student_status_from_this_entry'] is True:
            name = re.sub(r'\s*\([^)]*\)\s*$', '', raw['source_name']).strip()
            name = re.sub(r'\s*/ENS\)$', '', name).strip()
            assert name and not any(R.name_match(name, r['name']) for (pi, _), r in native.items() if pi == 'Pascal Frossard'), name
            missing[name].append(f)
        else:
            holds.append(dict(source=p, source_fact=f, qualification='Positive historical nonstudent source retained. No missing student admission or unknown person identity inferred.'))
    for key, entries in sorted(existing.items()):
        row = native[key]
        retained, old_holds = [], []
        for rel in row['relations']:
            if rel.get('sources') and all(s.get('sha256') == source_hash for s in rel['sources']):
                old_holds.append(dict(original_relation=copy.deepcopy(rel), qualification='Replaced only this bound roster interpretation with complete own-entry role and period.'))
            else:
                retained.append(copy.deepcopy(rel))
        rels = retained + [relation(f['literal_source_role_class'], f['active_window_role_years'],
                                   [proof(source, f['raw_source_entry']['quote'])],
                                   'explicit_owned_person_local_historical_role_period_clipped_to_window') for f in entries]
        case(key, rels, old_holds,
             'Use the complete owned LTS4 historical role/date entries. Credential PhD does not change explicit staff roles; visiting students keep visiting membership. Preserve independently sourced doctoral, degree and later staff episodes. No individual advising inferred from the roster.', entries)
    for name, entries in sorted(missing.items()):
        memberships = []
        for f in entries:
            p = proof(source, f['raw_source_entry']['quote'])
            student = dict(name=name, role=f['literal_source_role_class'], years=f['active_window_role_years'],
                           relationship='membership', lab_scoped_identity=True, **p,
                           source_name_literal=f['raw_source_entry']['source_name'],
                           source_role_literal=f['literal_source_role_class'],
                           years_basis='explicit_owned_person_local_historical_project_or_visit_period',
                           note='Source-explicit historical lab project or hosted visit. Degree conferral, personal adviser and continuous programme span are not asserted. Institutional parenthetical remains in the literal quote; only explicit foreign-hosted projects are held.')
            memberships.append(dict(student=student, source_entry_index=f['source_entry_index']))
        additions.append(dict(case_id=f'Pascal Frossard|{name}|historical-student-membership',
                              pi='Pascal Frossard', source_name=name, memberships=memberships, source_facts=entries))

    # LINX: eight distinct masters-project names, seven absent same-PI native.
    source = facts['LINX']['source_receipt']
    groups = collections.defaultdict(list)
    for f in facts['LINX']['all_eligible_master_project_observations']:
        groups[f['name']].append(f)
    for name, entries in sorted(groups.items()):
        matches = {m['person'] for f in entries for m in f['existing_same_PI_candidates']}
        rels = [relation('masters', f['active_window_project_years'], [proof(f['source'])],
                         'explicit_owned_historical_master_project_period_clipped_to_window') for f in entries]
        if matches:
            assert len(matches) == 1
            key = ('Michael C. Gastpar', next(iter(matches)))
            case(key, copy.deepcopy(native[key]['relations']) + rels, [],
                 'Preserve existing doctoral and degree episodes and add the independently explicit historical masters-project role. Masters project is not degree conferral or individual adviser evidence.', entries)
        else:
            assert not any(R.name_match(name, r['name']) for (pi, _), r in native.items() if pi == 'Michael C. Gastpar')
            memberships = []
            for f in entries:
                memberships.append(dict(student=dict(name=name, role='masters', years=f['active_window_project_years'],
                    relationship='membership', lab_scoped_identity=True, **proof(f['source']),
                    years_basis='explicit_owned_historical_master_project_period_clipped_to_window',
                    note='Named masters project at LINX; no degree conferral, personal adviser or later membership inferred.')))
            additions.append(dict(case_id=f'Michael C. Gastpar|{name}|historical-master-project', pi='Michael C. Gastpar',
                                  source_name=name, memberships=memberships, source_facts=entries))

    # GCM: exact selectors and complete archived current-card corroboration.
    for f in facts['GCM']['existing_native_role_date_source_recommendations']:
        target = f['native_target']
        key = ('Mark Pauly', target['person'])
        before = native[key]
        assert before['name'] == target['name']
        selectors = {s['index']: s for s in target['relation_selectors']}
        for i, s in selectors.items():
            assert before['relations'][i] == s['before_relation']
        # Keep formal degree/owned-profile provenance, replacing only the
        # source interpretation being re-read against person-local cards.
        selected = set()
        for i, s in selectors.items():
            if s['before_relation']['type'] != 'thesis_adviser' and any('/labs/gcm/' in p['url'] for p in s['before_relation']['sources']):
                selected.add(i)
        retained = [copy.deepcopy(rel) for i, rel in enumerate(before['relations']) if i not in selected]
        replaced = [dict(original_relation=copy.deepcopy(before['relations'][i]),
                         qualification='Complete source-local historical/current observations replace the inherited interpretation. Undated former phases remain undated.') for i in sorted(selected)]
        supported = list(f['supported_episodes'])
        if before['name'] == 'Oliver Gross':
            for v in facts['GCM']['complete_current_card_version_receipts']:
                for card in v['all_current_cards']:
                    if card['name'] == 'Oliver Gross':
                        supported.append(dict(source=v['source_receipt'], person_local_quote=card['quote'],
                                              year=card['source_bound_observed_year'], literal_title=card['role']))
        rels = []
        for episode in supported:
            source = episode['source']
            if 'role' in episode:
                role, years, p = episode['role'], episode['years'], proof(source)
            else:
                title = episode['literal_title']
                role = 'phd' if title == 'Doctoral Assistant' else 'student' if title == 'Project Student' else 'research_staff'
                years, p = [episode['year']], proof(source, episode['person_local_quote'])
            rels.append(relation(role, years, [p], 'explicit_person_local_GCM_period_or_actual_current_card'))
        assert rels, before['name']
        case(key, retained + rels, replaced, f['source_safe_recommendation'] + ' Membership only; preserve independent formal or owned-profile doctoral events.', f)
    assert len({(c['correction']['pi'], c['correction']['student']) for c in cases}) == len(cases)
    assert not validate([c['correction'] for c in cases], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    assert not validate([dict(pi=c['pi'], students=[m['student'] for m in c['memberships']]) for c in additions], json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='pending_final_consolidation_and_exact_review',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corrections_path),
                  independent_source_facts=dict(file=facts_path.name, sha256=sha(facts_path)),
                  cases=cases, new_membership_cases=additions, source_holds=holds, complete_LTS4_entry_coverage=coverage,
                  qualification='Unapplied source-bound proposal. Overlapping prior proposed targets must be consolidated, never stacked. Positive source holds do not assert absence. Independent source-facts review is not exact scientific mutation approval.')
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), guarded_targets=len(cases), new_people=len(additions), new_observations=sum(len(c['memberships']) for c in additions), full_LTS4_rows=len(coverage))))


if __name__ == '__main__':
    main()
