"""Propose missing owned SYSTEMF memberships without changing scientific inputs."""
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-systemf-exact-memberships.json'
    assert not output.exists(), 'Preserve frozen proposals'
    source_review = REPORT / 'independent-systemf-complete-roster-source-facts.json'
    reviewed = json.loads(source_review.read_text())
    assert reviewed['reviewer'] != 'codex-epfl-stage06-20261219'
    pi = reviewed['pi']
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())[pi]
    few_path = E.school_dir('epfl', P.CODE) / 'few-students-evidence.json'
    existing = [student for lab in json.loads(few_path.read_text()) if lab['pi'] == pi
                for student in lab['students']]
    source = reviewed['source']
    version = H['original'](source['source_url'], source['sha256'])
    assert version
    selected = (reviewed['missing_definite_student_card_indices']
                + reviewed['unresolved_hosted_member_card_indices'])
    assert len(selected) == len(set(selected)) == 58
    cases = []
    for index in selected:
        card = reviewed['cards'][index]
        assert card['card_index'] == index and not card['existing_native']
        name = card['name_literal']
        assert not [row for row in native + existing if R.name_match(name, row['name'])], name
        assert R.norm_text(card['quote']) in R.page_text(version['raw'])
        years = card['source_safe_years_in_window']
        assert years and all(2023 <= year <= 2026 for year in years)
        unresolved = card['student_eligible_from_this_source'] is None
        assert card['student_eligible_from_this_source'] is True or unresolved
        student = dict(name=name, role=card['source_safe_role'], years=years,
                       relationship='membership', lab_scoped_identity=True,
                       url=source['source_url'], sha256=source['sha256'], quote=card['quote'],
                       additional_sources=[dict(url=source['source_url'], sha256=source['sha256'],
                                                quote=reviewed['ownership']['owner_card'])],
                       source_role_literal=card['role_literal'],
                       source_period_literal=card['period_literal'],
                       source_former=card['former'],
                       years_basis='explicit_person_local_lab_period_clipped_to_source_capture',
                       note=('Owned single-PI lab membership only. Printed person-local dates, '
                             'with no 2027 point, completed degree or individual advising inferred. '
                             + ' '.join(card['notes'])))
        if unresolved:
            student.update(student_status_unresolved=True,
                           reason_code='hosted_predoctoral_degree_and_student_status_unproven')
        cases.append(dict(case_id=f'{pi}|SYSTEMF-card-{index}|new-membership',
                          source_card_index=index, student=student))
    errors = validate([dict(pi=pi, students=[case['student'] for case in cases])],
                      json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    assert not errors, errors
    result = dict(school='epfl', pi=pi, author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exact_independent_approval',
                  scientific_inputs_changed=False,
                  native_job=33026033, students_sha256=digest(native_path),
                  few_students_input_sha256=digest(few_path),
                  source_facts_review=dict(file=source_review.name, sha256=digest(source_review)),
                  cases=cases,
                  counts=dict(new_definite_students=57, hosted_student_status_unresolved=1),
                  protected_existing_card_indices=[card['card_index'] for card in reviewed['cards']
                                                   if card['existing_native']],
                  holds=[card for card in reviewed['cards'] if card['source_safe_role'] is None],
                  qualification='Source-facts review is reused only as research evidence. This exact proposal still requires independent approval bound to its SHA and exhaustive case IDs. Existing members, expanded-name candidates, source-scope holds and all prior failed audit results remain unchanged.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=digest(output), cases=len(cases))))


if __name__ == '__main__':
    main()
