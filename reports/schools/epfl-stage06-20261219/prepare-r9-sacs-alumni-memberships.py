"""Prepare complete dated SaCS alumni/project roster, preserving exact cohorts."""
import hashlib
import json
import re
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    pi = 'Anne-Marie Kermarrec'
    source = H['original']('https://www.epfl.ch/labs/sacs/alumni/', '7b22ae8a6c38da0d2b29d5422297bd366b1ec0f289aee704a320954716b5f202')
    owner = H['original']('https://people.epfl.ch/anne-marie.kermarrec', 'c6405d45c2ebe83db7936bb3488ff73a715082d456e852ec95902d1c1b2b93a6')
    assert source and owner
    texts = {(v['url'], v['sha256']): R.page_text(v['raw']) for v in (source, owner)}

    def proof(version, quote):
        assert R.norm_text(quote) in texts[version['url'], version['sha256']], quote
        return dict(url=version['url'], sha256=version['sha256'], quote=quote)

    owner_proof = proof(owner, 'EPFL IC IINFCOM SACS')
    owner_name = proof(owner, pi)
    lines = source['text'].splitlines()
    a = lines.index('Post-docs')
    z = lines.index('About', a + 1)
    mapping = {'Post-docs': 'postdoc', 'PhD Students': 'phd', 'Visiting PhD Students': 'visiting', 'Master thesis': 'masters', 'Interns': 'intern', 'Master Semester Projects': 'masters', 'Bachelor Semester Projects': 'undergraduate'}
    entries = []
    role = heading = cohort = None
    cohort_years = None
    for line in lines[a:z]:
        if line in mapping:
            role, heading, cohort, cohort_years = mapping[line], line, None, None
            continue
        if re.fullmatch(r'(?:Spring(?:/Summer)?|Fall|Summer@EPFL|Excellence Research Internship Program) 20\d\d', line):
            cohort = line
            cohort_years = [int(re.search(r'20\d\d', line)[0])]
            continue
        name = re.split(r'\s*\(', line, 1)[0].strip()
        own_years = [int(y) for y in re.findall(r'\b20\d\d\b', line)]
        years = own_years or cohort_years
        assert role and years and len(R.name_tokens(name)) >= 2, (line, heading, cohort)
        assert all(2016 <= y <= 2026 for y in years)
        selected_role = 'masters' if name == 'Aikaterini Vitsaxaki' else role
        sources = [proof(source, line), proof(source, heading)]
        if cohort:
            sources.append(proof(source, cohort))
        entries.append(dict(name=name, role=selected_role, years=years, person_quote=line, role_heading=heading, cohort_literal=cohort, proofs=sources, years_basis='source_printed_person_local_role_period' if own_years else 'source_printed_semester_or_internship_cohort_year', qualification='Source-stated group role/cohort, not capture-year former status, conferral or inferred personal programme span. Other institutions in a visiting card retain home context and do not negate explicit SaCS hosting.'))
    native = R._students('epfl')[pi]
    raw = [r['pre_correction_member'] for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members'] if r['pi'] == pi]
    groups = {}
    protected, held = [], []
    for e in entries:
        name = e['name']
        if R.is_recorded(name, native) or R.is_recorded(name, raw):
            protected.append(e)
        elif name in {'Yassine Boukhari', 'Mohamed Yassine Boukhari'}:
            held.append(dict(source_entry=e, reason='Possible same-lab shortened given-name identity; no original shared profile/URI bridge on this unlinked list. No guessed merge or duplicate admission.'))
        else:
            groups.setdefault(name, []).append(e)
    cases = []
    for name, observations in groups.items():
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        memberships = []
        for e in observations:
            student = dict(name=name, role=e['role'], years=e['years'], relationship='membership', lab_scoped_identity=True, **e['proofs'][0], additional_sources=e['proofs'][1:] + [owner_proof, owner_name], source_role_literal=e['role_heading'], source_cohort_literal=e['cohort_literal'], years_basis=e['years_basis'], programme_span_not_asserted=True, degree_conferral_not_asserted=True, note=e['qualification'])
            memberships.append(dict(student=student))
        cases.append(dict(case_id=f'{pi}|{sid}|R9-complete-SaCS-alumni', pi=pi, name=name, expected_new_student_id=sid, memberships=memberships, source_facts=observations))
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=pi, students=[m['student'] for c in cases for m in c['memberships']])], schema)
    output = REPORT / 'proposed-r9-complete-sacs-alumni-memberships.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_complete_original_source_identity_scope_and_exact_independent_review', native_bindings=R.bindings('epfl'), complete_raw_source_observations=entries, source=H['summary'](source), owner_source=H['summary'](owner), new_membership_cases=cases, protected_existing_source_observations=protected, source_holds=held, counts=dict(raw_observations=len(entries), proposed_new_people=len(cases), proposed_observations=sum(len(c['memberships']) for c in cases), protected_existing_observations=len(protected), held_observations=len(held)), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
