"""Propose source-specific roles for the rest of the same mixed staff cohorts."""
import hashlib
import json

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    probe = json.loads((BASE / 'all-member-preimages-final-repair-inputs.json').read_text())
    members = {(r['pi'], r['pre_correction_member']['name']): r for r in probe['members']}
    catalogue = json.loads((BASE / 'additional-current-role-source-catalogue.json').read_text())
    facts = []; removals = []; annotations = []
    for pi, name, role, quote in [('Friedrich Eisenbrand', 'Rom Pinchasi', 'visitor', 'Rom Pinchasi – Visiting professor'),
                                   ('Friedrich Eisenbrand', 'Matteo Russo', 'postdoc', 'Matteo Russo – PostDoc'),
                                   ('Frédéric Kaplan', 'Caterina Serra', 'visitor', 'Caterina Serra Invited guest')]:
        row = members[pi, name]; original = row['pre_correction_member']['relations']
        assert len(original) == 1 and original[0]['role'] == 'research_staff'
        removals.append(dict(pi=pi, student=row['student'], relation_sha256=digest(original[0])))
        current = original[0]['sources'][0]
        versions = [dict(url=current['url'], sha256=current['sha256'], year=2026)]
        if name == 'Rom Pinchasi':
            versions += [v for v in catalogue if v['pi'] == pi and v['year'] in {2023, 2025}]
            assert {v['year'] for v in versions} == {2023, 2025, 2026}
        evidence = []
        for version in versions:
            raw = (BASE / 'legacy-source-bytes' / version['sha256']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == version['sha256']
            assert R.norm_text(quote) in R.page_text(raw)
            proof = dict(url=version['url'], sha256=version['sha256'], quote=quote)
            evidence.append(proof)
            facts.append(dict(pi=pi, student=row['student'], relation=dict(type='researched_membership',
                              role=role, years=[version['year']], years_basis='source_specific_current_person_role',
                              programme_span_not_asserted=True, sources=[proof])))
        annotations.append(dict(pi=pi, student=row['student'],
                                reason_append='Replace the broad mixed-staff role with this person’s explicit role and actual source observation years. A visiting professor or invited guest is not a visiting student. No unobserved continuous role span is inferred.',
                                evidence=evidence))
    path = BASE / 'additional-current-role-supplement.json'
    path.write_text(json.dumps(dict(status='proposed_exact_postimages_require_independent_review', facts=facts,
                                   holds=[], replace_pages=[], annotations=annotations, remove_relation_hashes=removals),
                               indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(path), targets=len(removals), source_bound_points=len(facts))))


if __name__ == '__main__':
    main()
