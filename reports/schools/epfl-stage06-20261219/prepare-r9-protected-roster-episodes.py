"""Preserve independently read earlier episodes on existing same-PI records."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    facts_path = REPORT / 'independent-r9-sacs-biorob-complete-source-facts.json'
    assert sha(facts_path) == '34c4ec3fafcbfd51d1da7995dc4b9dc424c738b651b275407a289a407d0a0909'
    facts = json.loads(facts_path.read_text())
    originals = {}
    for receipt in facts['source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        expected = receipt['source']['sha256']
        assert hashlib.sha256(raw).hexdigest() == expected
        originals[expected] = R.page_text(raw)
    native = {(pi, row['person']): row for pi, rows in R._students('epfl').items() for row in rows}
    preimages = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    active = list(E.find('epfl', 'student-corrections.json'))
    additions, holds = {}, []
    for fact in facts['protected_existing_full_native_comparisons_and_episode_recommendations']:
        source = fact['source_fact']
        matches = fact['existing_same_PI_candidate_rows']
        if not matches:
            assert source['name'] == 'Alexa Ray Lowe'
            holds.append(fact)
            continue
        assert len(matches) == 1
        pi = 'Auke Ijspeert' if fact['family'] == 'BioRob' else 'Anne-Marie Kermarrec'
        row = matches[0]
        key = pi, row['person']
        assert row == native[key]
        role = source['role']
        years = source['academic_year_endpoints'] if fact['family'] == 'BioRob' else source['years']
        assert years and all(2016 <= y <= 2026 for y in years)
        proofs = [{k: p[k] for k in ('url', 'sha256', 'quote')} for p in source['proofs']]
        assert all(R.norm_text(p['quote']) in originals[p['sha256']] for p in proofs)
        relation = dict(type='researched_membership', role=role, years=years, sources=proofs, years_basis='literal_academic_year_project_cohort_not_personal_programme_span' if fact['family'] == 'BioRob' else 'source_printed_person_local_role_period_or_semester_cohort', source_role_literal=source['source_project_type'] if fact['family'] == 'BioRob' else source['role_heading'], source_cohort_literal=source['source_cohort'] if fact['family'] == 'BioRob' else source['cohort_literal'], programme_span_not_asserted=True, degree_conferral_not_asserted=True, exact_calendar_semester_not_asserted=fact['family'] == 'BioRob')
        additions.setdefault(key, []).append(dict(relation=relation, independent_source_facts=fact))
    cases = []
    for key, episodes in sorted(additions.items()):
        row = native[key]
        pre = preimages[key]
        old = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        relations = copy.deepcopy(row['relations'])
        for item in episodes:
            if item['relation'] not in relations:
                relations.append(item['relation'])
        decision = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations', expected_member_sha256=pre['expected_member_sha256'], relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)), reason='Preserve all independently supported existing doctoral/staff/other memberships and attach the complete source-positive earlier project, internship, masters or lab-role episodes to the existing same-PI member. Source academic cohorts/person-local periods are not continuous personal programmes, conferral or degree-home claims. Explicit native aliases remain unchanged; unresolved AlexaRayLowe identity is held without attaching2024 or creating a second person.', evidence=[p for item in episodes for p in item['relation']['sources']])
        cases.append(dict(case_id=f'{key[0]}|{key[1]}|R9-protected-existing-roster-episodes', name=row['name'], correction=decision, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, independently_reviewed_new_episode_facts=episodes))
    assert len(cases) == 39 and sum(len(v) for v in additions.values()) == 46 and len(holds) == 1
    errors = validate([c['correction'] for c in cases], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    assert not errors, errors[:10]
    output = REPORT / 'proposed-r9-protected-existing-roster-episodes.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_consolidation_actual_gather_and_exhaustive_exact_independent_review', input_bindings=dict(independent_source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), native=R.bindings('epfl')), correction_cases=cases, unresolved_positive_source_identity_holds=holds, counts=dict(guarded_existing_member_repairs=len(cases), source_specific_earlier_episode_observations=46, unresolved_positive_source_observations_held=1), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
