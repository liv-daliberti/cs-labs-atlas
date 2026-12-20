"""Compile the complete newly captured BioRob academic-cohort project roster."""
import hashlib
import json
import re
import runpy
import sqlite3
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
    pi = 'Auke Ijspeert'
    cache = Path(R.captures_path('epfl'))
    if cache.resolve() not in {p.resolve() for p, _, _ in H['connections']}:
        conn = sqlite3.connect(cache.resolve().as_uri() + '?mode=ro', uri=True)
        H['connections'].append((cache, conn, {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}))
    capture_path = BASE / 'biorob-past-project-capture.r9.json'
    receipt = json.loads(capture_path.read_text())
    captured = receipt['results'][0]['result']
    assert captured['status'] == 200 and captured['sha256'] == '586fc2209fd3a9737b144bfe0dcdf3facc6ba22417738e8f2311dee767bd00a5'
    source = H['original'](captured['url'], captured['sha256'])
    parent = H['original'](receipt['parent_url'], receipt['parent_sha256'])
    assert source and parent
    texts = {(v['url'], v['sha256']): R.page_text(v['raw']) for v in (source, parent)}

    def proof(version, quote):
        assert R.norm_text(quote) in texts[version['url'], version['sha256']], quote
        return dict(url=version['url'], sha256=version['sha256'], quote=quote)

    owner = [proof(parent, 'Prof. Auke Ijspeert'), proof(parent, 'Biorobotics Laboratory (BioRob)'), proof(parent, 'The complete list of past student projects and internships can be found here .')]
    lines = source['text'].splitlines()
    a = lines.index('2025-2026')
    z = lines.index('About', a + 1)
    cohort = None
    years = None
    all_entries = []
    for line in lines[a:z]:
        if re.fullmatch(r'20\d\d-20\d\d', line):
            cohort = line
            years = [int(y) for y in line.split('-')]
            assert years[1] == years[0] + 1
            continue
        assert cohort and ':' in line, (cohort, line)
        names_literal, _ = line.split(':', 1)
        kind = re.search(r'\((Master \(diploma\) project|Semester project|Bachelor semester project|Internship|unknown project type)\)\.?\s*$', line)
        project_type = kind[1] if kind else 'unclassified literal project entry'
        role = {'Master (diploma) project': 'masters', 'Bachelor semester project': 'undergraduate', 'Internship': 'intern'}.get(project_type, 'project_student')
        # An explicit author separator yields two positive student names;
        # parentheses/nicknames stay literal and require separate identity work.
        names = [n.strip() for n in re.split(r', | & ', names_literal)]
        for name in names:
            assert len(R.name_tokens(name)) >= 2, name
            all_entries.append(dict(name=name, names_literal=names_literal, role=role, source_project_type=project_type, source_cohort=cohort, academic_year_endpoints=years, source_person_and_project_quote=line, proofs=[proof(source, line), proof(source, cohort), proof(source, 'Past student projects')]))
    native = R._students('epfl')[pi]
    raw = [r['pre_correction_member'] for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members'] if r['pi'] == pi]
    groups, protected, held = {}, [], []
    for entry in all_entries:
        name, interval = entry['name'], entry['academic_year_endpoints']
        if max(interval) < 2016:
            held.append(dict(source_entry=entry, reason='Literal before-window academic cohort retained; no2016–26 episode inferred.'))
        elif R.is_recorded(name, native) or R.is_recorded(name, raw):
            protected.append(entry)
        else:
            nearby = [dict(person=r.get('person'), name=r['name']) for r in native + raw if S.surname_typo(name, r['name'])]
            if nearby or name in {'Yi Zhou (Celinna) Ju', 'Rodrigo Martins Silviera'}:
                held.append(dict(source_entry=entry, compatible_candidates=nearby, reason='Possible existing alias/typo protected without a positive original identity bridge. No duplicate admission or guessed merge.'))
            else:
                groups.setdefault(name, []).append(entry)
    cases = []
    for name, observations in groups.items():
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        memberships = []
        for obs in observations:
            student = dict(name=name, role=obs['role'], years=obs['academic_year_endpoints'], relationship='membership', lab_scoped_identity=True, **obs['proofs'][0], additional_sources=obs['proofs'][1:] + owner, source_role_literal=obs['source_project_type'], source_academic_year=obs['source_cohort'], years_basis='literal_source_academic_year_project_cohort', programme_span_not_asserted=True, degree_conferral_not_asserted=True, exact_calendar_semester_not_asserted=True, note='Positive student/project membership in this owned BioRob group, without personal PI-advising or degree-home inference. Both literal academic-year endpoints retained, including AY2015–16 overlap with2016 at year precision. This does not assert a personal programme interval, presence throughout both years, a unique calendar semester or degree conferral. An unknown project type remains generic project student.')
            memberships.append(dict(student=student))
        cases.append(dict(case_id=f'{pi}|{sid}|R9-complete-BioRob-projects', pi=pi, name=name, expected_new_student_id=sid, memberships=memberships, source_facts=observations))
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=pi, students=[m['student'] for c in cases for m in c['memberships']])], schema)
    output = REPORT / 'proposed-r9-complete-biorob-project-memberships.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_complete_original_source_identity_scope_and_exact_independent_review', native_bindings=R.bindings('epfl'), capture_binding=dict(path=str(capture_path), sha256=sha(capture_path)), source=H['summary'](source), parent=H['summary'](parent), complete_raw_source_observations=all_entries, new_membership_cases=cases, protected_existing_source_observations=protected, source_holds=held, counts=dict(raw_person_project_observations=len(all_entries), eligible_window_source_observations=sum(max(e['academic_year_endpoints']) >= 2016 for e in all_entries), proposed_new_people=len(cases), proposed_observations=sum(len(c['memberships']) for c in cases), protected_existing_observations=len(protected), held_observations=len(held)), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
