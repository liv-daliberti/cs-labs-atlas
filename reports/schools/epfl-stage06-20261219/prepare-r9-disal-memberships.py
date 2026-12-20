"""Compile source-only DISAL student observations; never import recall verdicts."""
import hashlib
import json
import os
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
private_capture = Path(R.captures_path('epfl'))
if private_capture.resolve() not in {p.resolve() for p, _, _ in H['connections']}:
    conn = sqlite3.connect(private_capture.resolve().as_uri() + '?mode=ro', uri=True)
    H['connections'].append((private_capture, conn, {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


PAGE_TEXT = {}


def proof(source, quote):
    key = source['url'], source['sha256']
    if key not in PAGE_TEXT:
        v = H['original'](*key)
        assert v, source
        PAGE_TEXT[key] = R.page_text(v['raw'])
    assert R.norm_text(quote) in PAGE_TEXT[key], (source, quote)
    return dict(url=source['url'], sha256=source['sha256'], quote=quote)


def main():
    shadow_path = BASE / 'final-recall-r9.independent-diagnostic-shadow.v3.json'
    assert sha(shadow_path) == 'e3f585123d01a404bce23a661fa0483c1937ebc23cddbc19cc165c323b6fe0b9'
    report_path = REPORT / 'independent-recall-r9-diagnostic-review.json'
    assert sha(report_path) == 'd97af0cc42c68db2c758b8293fb67d421f9f512fd4c262004c93317b572f0b86'
    shadow = json.loads(shadow_path.read_text())
    assert shadow['binds'] == R.bindings('epfl')
    row = next(r for r in shadow['sample'] if r['pi'] == 'Alcherio Martinoli')
    native = R._students('epfl')['Alcherio Martinoli']
    raw = [r['pre_correction_member'] for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members'] if r['pi'] == 'Alcherio Martinoli']
    proposed_profile = json.loads((REPORT / 'proposed-r9-owned-profile-memberships.v1.json').read_text())
    pending = [dict(name=c['name']) for c in proposed_profile['new_membership_cases'] if c['pi'] == 'Alcherio Martinoli']
    alias_holds = {'Lucas Waelti', 'Ainhoa Vlianova', 'Fabian Schultz', 'Fabian Schulz', 'Hugo Miranda Querios', 'Hugo Miranda Queiros'}
    cases = []
    held = []
    protected = []
    source_observations = 0
    for entry in row['listed']:
        name = entry['name']
        observations = entry.get('reviewed_additional_source_observations', [])
        source_observations += len(observations)
        if R.is_recorded(name, native):
            protected.append(dict(name=name, source_observations=observations, qualification='Existing compatible same-PI native record; no duplicate or new source-name alias is admitted by this part. Additional historical roles require explicit identity/context review.'))
            continue
        if R.is_recorded(name, raw) or R.is_recorded(name, pending) or name in alias_holds or len(R.name_tokens(name)) < 2:
            held.append(dict(name=name, source_entry=entry, reason='Compatible existing/held/proposed record or unresolved literal name variant; no duplicate admission or guessed identity bridge.'))
            continue
        memberships = []
        seen = set()
        if entry['section'] == 'current' and entry.get('role') in ('masters', 'phd', 'undergraduate', 'visiting', 'intern', 'student'):
            src = row['page']
            role = entry['role']
            heading = 'Master and Bachelor Students' if role == 'masters' else 'PhD Students'
            q = entry.get('source_quote') or name
            student = dict(name=name, role=role, years=entry['years'], relationship='membership', lab_scoped_identity=True, **proof(src, q), additional_sources=[proof(src, heading), proof(src, 'Faculty Alcherio Martinoli')], source_role_literal=heading, years_basis='actual_owned_current_team_original_observation', programme_span_not_asserted=True, degree_conferral_not_asserted=True)
            memberships.append(dict(student=student))
            seen.add((role, tuple(entry['years']), src['url'], src['sha256']))
        for obs in observations:
            years = obs['years']
            if not years or max(years) < 2016 or min(years) > 2026:
                continue
            if obs.get('exclude') or obs.get('student_status_unresolved') or obs['role'] not in ('masters', 'undergrad', 'undergraduate', 'visiting', 'phd', 'student', 'intern'):
                held.append(dict(name=name, source_observation=obs, reason='No automatic student admission from a nonstudent or unresolved visitor title.'))
                continue
            assert max(years) <= 2026
            role = 'undergraduate' if obs['role'] == 'undergrad' else obs['role']
            src = obs['source']
            key = role, tuple(years), src['url'], src['sha256']
            if key in seen:
                continue
            seen.add(key)
            additional = [proof(src, obs['source_heading']), proof(src, obs['source_academic_year']), proof(row['page'], 'Faculty Alcherio Martinoli')]
            student = dict(name=name, role=role, years=years, relationship='membership', lab_scoped_identity=True, **proof(src, src['quote']), additional_sources=additional, source_role_literal=obs['source_heading'], source_academic_year=obs['source_academic_year'], years_basis='literal_source_academic_year_cohort_period', programme_span_not_asserted=True, degree_conferral_not_asserted=True, exact_calendar_semester_not_asserted=True, note='Source-stated academic-year cohort membership, not a personal programme interval, unique calendar-year semester or degree grant. AY2015–16 overlaps the2016window at year precision; preserve both literal endpoints rather than pin2016. External university/company context does not erase positive EPFL group hosting or imply an EPFL degree. No visiting or adviser subtype is inferred beyond the original row/heading.')
            memberships.append(dict(student=student))
        if not memberships:
            held.append(dict(name=name, source_entry=entry, reason='Only before-window, unqualified or nonstudent observations; retained as research, not absence.'))
            continue
        sid = S.external_member_id('epfl', 'Alcherio Martinoli', name, lab_scoped=True)
        cases.append(dict(case_id=f'Alcherio Martinoli|{sid}|R9-complete-DISAL', pi='Alcherio Martinoli', name=name, expected_new_student_id=sid, memberships=memberships, source_entry=entry))
    assert source_observations == 235
    assert len({c['expected_new_student_id'] for c in cases}) == len(cases)
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi='Alcherio Martinoli', students=[m['student'] for c in cases for m in c['memberships']])], schema)
    output = Path(os.environ.get('EPFL_PROPOSAL_OUT', REPORT / 'proposed-r9-complete-disal-memberships.v1.json'))
    assert not output.exists()
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_scientific_identity_scope_and_exact_review', input_bindings=dict(independent_source_diagnostic=dict(path=str(report_path), sha256=sha(report_path)), source_worksheet=dict(path=str(shadow_path), sha256=sha(shadow_path)), native_students=dict(path=str(P.data('students.json', 'epfl')), sha256=sha(P.data('students.json', 'epfl')))), new_membership_cases=cases, protected_existing=protected, source_holds=held, counts=dict(source_observations=235, proposed_new_people=len(cases), proposed_observations=sum(len(c['memberships']) for c in cases), source_holds=len(held)), qualification='No sample verdict/signoff transfers. Only raw source facts were used. Whole-PI evidence-store operation and actual full-gather guard/conservation replay remain required before any application.', scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=result['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
