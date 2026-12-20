"""Propose source-specific fixes for existing members losing explicit student status."""
import collections
import copy
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from pihier.links import student_role_ok
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = REPORT / 'proposed-v1-existing-student-roles.json'
    assert not out.exists(), 'Preserve frozen proposals'
    review_path = REPORT / 'independent-current-person-card-source-facts.json'
    reviewed = json.loads(review_path.read_text())
    pages = {p['inventory_page_index']: p for p in reviewed['pages']}
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    ni = {(pi, row['name']): row for pi, group in native.items() for row in group}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    preimages = {(row['pi'], row['student']): row for row in probe['members']}
    corr_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corrections = json.loads(corr_path.read_text())
    grouped = collections.defaultdict(list)
    for finding in reviewed['candidate_index']:
        if not finding['disposition'].startswith('existing_member'):
            continue
        if finding['currentness_disposition'] != 'current_roster_observation_candidate':
            continue
        page = pages[finding['page_index']]
        card = next(c for c in page['cards'] if c['card_index'] == finding['card_index'])
        matches = card['native_same_PI_candidates']
        if len(matches) != 1:
            continue
        member = ni[finding['pi'], matches[0]['name']]
        if not student_role_ok(member):
            grouped[finding['pi'], member['name']].append((finding, page, card))
    cases = []
    for (pi, name), facts in sorted(grouped.items()):
        before = ni[pi, name]
        preimage = preimages[pi, before['person']]
        source_hashes = {page['source']['sha256'] for _, page, _ in facts}
        retained, removed, held = [], [], []
        for rel in before['relations']:
            if not rel.get('years'):
                held.append(dict(relation=copy.deepcopy(rel),
                                 qualification='Retain positive undated provenance; no relationship year or capture-year substitution inferred.'))
            elif rel['sources'] and all(s.get('sha256') in source_hashes for s in rel['sources']):
                removed.append(copy.deepcopy(rel))
            else:
                retained.append(copy.deepcopy(rel))
        observations = collections.defaultdict(list)
        trace = []
        for finding, page, card in facts:
            assert page['source_owner'] == pi and page['ownership_disposition'] == 'own_single_current_PI_lab'
            assert card['student_status_from_this_card'] is True
            role = {'student': 'student', 'phd': 'phd', 'intern': 'intern', 'visiting': 'visiting'}[card['literal_role_class']]
            year = card['source_safe_membership_observation_year']
            source = page['source']
            version = H['original'](source['source_url'], source['sha256'])
            assert version and version['year'] == year
            assert R.norm_text(card['quote']) in R.page_text(version['raw'])
            proof = dict(url=source['source_url'], sha256=source['sha256'], quote=card['quote'])
            if proof not in observations[role, year]:
                observations[role, year].append(proof)
            trace.append(dict(page_index=finding['page_index'], card_index=finding['card_index'],
                              source=source, card=card))
        relations = retained + [dict(type='researched_membership', role=role, years=[year],
                                     sources=sources, years_basis='exact_owned_current_student_card_capture',
                                     programme_span_not_asserted=True)
                                for (role, year), sources in sorted(observations.items())]
        decision = dict(school='epfl', pi=pi, student=before['person'], action='replace_relations',
                        expected_member_sha256=preimage['expected_member_sha256'], relations=relations,
                        roles=list(dict.fromkeys(rel['role'] for rel in relations if rel.get('role'))),
                        reason='Restore the source-explicit student role at its actual owned-roster observation year. Replace only relations bound entirely to the verified current-card source hashes; retain independently sourced episodes and undated holds. Generic student titles do not assert a degree level or personal advising.',
                        evidence=[s for sources in observations.values() for s in sources])
        if held:
            decision['source_holds'] = held
        old = [d for d in corrections if d.get('school') == 'epfl' and d.get('pi') == pi
               and d['student'] in [before['person']] + preimage['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        after = dict(before, roles=decision['roles'], relations=relations)
        assert student_role_ok(after), (pi, name)
        cases.append(dict(case_id=f'{pi}|{before["person"]}|current-card-student-role', name=name,
                          correction=decision, pre_correction_member=preimage['pre_correction_member'],
                          R8_native_member=before, removed_known_card_relations=removed,
                          source_facts=trace, supersedes_existing_correction=old[0] if old else None))
    assert len(cases) == 75
    other = json.loads((REPORT / 'proposed-r8-role-date-repairs.v2.json').read_text())
    targets = {(c['correction']['pi'], c['correction']['student']) for c in cases}
    assert not targets.intersection((c['correction']['pi'], c['correction']['student']) for c in other['cases'])
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in cases], schema)
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exact_independent_source_review', scientific_inputs_changed=False,
                  native_job=33026033, students_sha256=sha(native_path), preimage_probe_sha256=sha(probe_path),
                  corrections_input_sha256=sha(corr_path),
                  source_facts_review=dict(file=review_path.name, sha256=sha(review_path)), cases=cases,
                  qualification='All75 existing same-PI source-card candidates whose R8 record fails actual student_role_ok are covered. Proposed typed roles restore explicit source student status without global eligibility or parser changes. Removal selectors, unrelated retained episodes, currentness and role qualifiers all require exact independent review. V2 additional source families remain separate; no mutation or passing audit approved.')
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), sha256=sha(out), cases=len(cases))))


if __name__ == '__main__':
    main()
