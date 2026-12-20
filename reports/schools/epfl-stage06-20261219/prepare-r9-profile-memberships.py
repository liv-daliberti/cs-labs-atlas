"""Prepare the complete source-positive owned-profile omission class, unapplied."""
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = REPORT / 'r9-owned-current-profile-source-facts.json'
    assert sha(source) == '397c55ca7dc68c11bc1aae9e55e077ad639d5fb123cd62b500358693bbbf549a'
    facts = json.loads(source.read_text())
    assert facts['native_bindings'] == R.bindings('epfl')
    output = REPORT / 'proposed-r9-owned-profile-memberships.v1.json'
    assert not output.exists(), 'Preserve frozen proposals'
    native = R._students('epfl')
    cases = []
    for fact in facts['cases']:
        pi, name = fact['pi'], fact['name']
        assert not R.is_recorded(name, native.get(pi, [])), (pi, name)
        memberships = []
        seen = set()
        for obs in fact['observations']:
            year = obs['observation_year']
            if year in seen:
                continue
            seen.add(year)
            assert year in (2025, 2026)
            version = obs['source']
            proof = obs['complete_current_block_proof']
            student = dict(name=name, role='phd', years=[year], relationship='membership', lab_scoped_identity=True, url=version['source_url'], sha256=version['sha256'], quote=proof['quote'], captured=version['fetched_at'], capture_url=version['url'], source_role_literal=obs['source_heading'], person_profile_uris=obs['person_hrefs'], years_basis='owned_institutional_current_doctoral_roster_original_observation', programme_span_not_asserted=True, degree_conferral_not_asserted=True, note='Complete owned institutional doctoral block read. This is a lab-scoped membership point only, not programme start/end, completed degree or personal advising. Existing same-PI identities must remain protected; source authority is not an automatic global identity merge.')
            memberships.append(dict(student=student))
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        assert all(r['person'] != sid for r in native.get(pi, []))
        cases.append(dict(case_id=f'{pi}|{sid}|R9-profile-current', pi=pi, name=name, expected_new_student_id=sid, memberships=memberships, source_facts=fact))
    assert len(cases) == 48
    groups = {}
    for case in cases:
        groups.setdefault(case['pi'], []).extend(m['student'] for m in case['memberships'])
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=pi, students=members) for pi, members in groups.items()], schema)
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_source_identity_ownership_and_exact_independent_review', input_bindings=dict(source_facts=dict(path=str(source), sha256=sha(source)), native_students=dict(path=str(P.data('students.json', 'epfl')), sha256=sha(P.data('students.json', 'epfl')))), new_membership_cases=cases, counts=dict(people=len(cases), PIs=len(groups), observations=sum(len(c['memberships']) for c in cases)), qualification='Unapplied part. Whole-group evidence-store operations, all compatible-name/source-URI checks, guard refreshes and real full-gather replay are still required in the consolidated batch; do not append duplicate PI evidence groups.', scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
