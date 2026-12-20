"""Freeze exact custom-roster omissions for independent source and mutation review."""
import collections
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
OWNER_QUOTES = {
    'Haitham Al Hassanieh': 'Haitham Hassanieh is an associate professor in the School of Computer and Communication Sciences at EPFL.',
    'Jean-Philippe Thiran': 'EPFL - Jean-Philippe Thiran',
    'Olaf Blanke': 'Prof. Olaf Blanke Laboratory director, Full Professor at the Neuro-X institute',
    'Stefana Parascho': 'Stefana Parascho Laboratory Director',
    'Thomas Bourgeat': 'Thomas Bourgeat Lab director',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-r8-custom-roster-memberships.json'
    assert not output.exists(), 'Preserve frozen proposals'
    worksheet_path = BASE / 'final-recall-r8.root-filled.json'
    assert sha(worksheet_path) == 'db9587d3f9efd0926888b10926f408006e803f799f013244d36175bccd66cefa'
    samples = {row['pi']: row for row in json.loads(worksheet_path.read_text())['sample']}
    omission_path = BASE / 'recall-r8-omission-source-facts.json'
    omissions = json.loads(omission_path.read_text())['entries']
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    few_path = E.school_dir('epfl', P.CODE) / 'few-students-evidence.json'
    existing = collections.defaultdict(list)
    for lab in json.loads(few_path.read_text()):
        existing[lab['pi']].extend(lab['students'])
    cases, cohorts, holds = [], [], []
    for omission in omissions:
        pi = omission['pi']
        if pi not in OWNER_QUOTES:
            continue
        sample = samples[pi]
        page = sample['page']
        version = H['original'](page['url'], page['sha256'])
        assert version
        text = R.page_text(version['raw'])
        owner_quote = OWNER_QUOTES[pi]
        assert R.norm_text(owner_quote) in text, pi
        cohorts.append(dict(pi=pi, source=H['summary'](version),
                            complete_listed_entries=sample['listed'],
                            source_qualifications=sample.get('notes', ''),
                            native_members_conserved=len(native[pi])))
        for missing in omission['source_candidates_missing_native']:
            name = missing['name']
            matches = [row['name'] for row in native[pi] + existing[pi]
                       if R.name_match(name, row['name'])]
            if matches:
                holds.append(dict(pi=pi, name=name, existing_candidates=matches,
                                  reason='Do not duplicate a compatible existing member.'))
                continue
            assert missing in sample['listed']
            quote = missing['source_quote']
            assert R.norm_text(quote) in text, (pi, name, quote)
            years = missing['years']
            assert years and all(2016 <= year <= 2026 for year in years)
            if missing['section'] == 'current':
                assert years == [version['year']]
            role = missing['role']
            if pi == 'Jean-Philippe Thiran':
                assert name == 'Anna Auria' and years == [2017]
                role = 'phd_alumnus'
            student = dict(name=name, role=role, years=years,
                           relationship='membership', lab_scoped_identity=True,
                           url=page['url'], sha256=page['sha256'], quote=quote,
                           captured=version['fetched_at'],
                           additional_sources=[dict(url=page['url'], sha256=page['sha256'], quote=owner_quote)],
                           source_role_literal=missing.get('source_role') or missing.get('source_section'),
                           source_section=missing['section'],
                           years_basis=('explicit_person_local_owned_lab_project_or_visit_year'
                                        if missing['section'] == 'alumni' else 'exact_owned_current_roster_capture_observation_only'),
                           note=('Owned lab membership only. Current entries use one actual capture-year point; '
                                 'former entries use printed person-local project, internship or past-student dates. '
                                 'No continuous programme span, completed EPFL degree, individual advising or subsequent foreign degree inferred. '
                                 + missing.get('source_qualification', '')))
            cases.append(dict(case_id=f'{pi}|{name}|new-custom-roster-membership', pi=pi, student=student))
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    grouped = collections.defaultdict(list)
    for case in cases:
        grouped[case['pi']].append(case['student'])
    assert not validate([dict(pi=pi, students=rows) for pi, rows in grouped.items()], schema)
    assert len(cases) == 36 and not holds
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_independent_source_and_exact_mutation_review',
                  scientific_inputs_changed=False, native_job=33026033,
                  students_sha256=sha(native_path), few_students_input_sha256=sha(few_path),
                  failed_recall_root_worksheet_sha256=sha(worksheet_path),
                  omission_ledger_sha256=sha(omission_path), cases=cases, source_cohorts=cohorts, holds=holds,
                  qualification='The failed frozen recall worksheet is unsigned source research, not independent approval or signoff. All complete affected custom-roster blocks are retained here. This exact admission proposal still needs independent original-source review, exhaustive case-ID approval bound to its SHA, and the required fresh20 check. It cannot carry any R8 audit verdict to a later native population.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), cases=len(cases))))


if __name__ == '__main__':
    main()
