"""Prepare exact missing-member proposals from independently read owned cards."""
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-v1-person-card-memberships.v2.json'
    assert not output.exists(), 'Preserve frozen exact proposals'
    review_path = REPORT / 'independent-current-person-card-source-facts.json'
    reviewed = json.loads(review_path.read_text())
    pages = {page['inventory_page_index']: page for page in reviewed['pages']}
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    few_path = E.school_dir('epfl', P.CODE) / 'few-students-evidence.json'
    existing = collections.defaultdict(list)
    for lab in json.loads(few_path.read_text()):
        existing[lab['pi']].extend(lab['students'])
    candidates = collections.defaultdict(list)
    for candidate in reviewed['candidate_index']:
        if candidate['disposition'].startswith('missing_from_same_PI'):
            candidates[candidate['pi'], candidate['name']].append(candidate)
    cases, holds = [], []
    bodies = {}
    for (pi, name), findings in sorted(candidates.items()):
        matches = [row['name'] for row in native.get(pi, []) + existing[pi]
                   if R.name_match(name, row['name'])]
        if matches:
            holds.append(dict(pi=pi, source_name=name, existing_candidates=matches,
                              reason='Compatible existing name requires reconciliation; no duplicate admission.'))
            continue
        memberships, seen = [], set()
        for finding in findings:
            page = pages[finding['page_index']]
            card = next(row for row in page['cards'] if row['card_index'] == finding['card_index'])
            assert page['source_owner'] == pi
            assert page['ownership_disposition'] == 'own_single_current_PI_lab'
            if card['currentness_disposition'] != 'current_roster_observation_candidate':
                holds.append(dict(pi=pi, source_name=name, finding=finding,
                                  reason='Currentness requires separate source adjudication.'))
                continue
            year = card['source_safe_membership_observation_year']
            role_class = card['literal_role_class']
            role = {'student': 'student', 'phd': 'phd', 'visiting': 'visiting', 'intern': 'intern'}[role_class]
            assert card['student_status_from_this_card'] is True
            assert year in (2025, 2026)
            if (role, year) in seen:
                continue
            seen.add((role, year))
            source = page['source']
            key = source['source_url'], source['sha256']
            if key not in bodies:
                bodies[key] = H['original'](*key)
            version = bodies[key]
            assert version and version['year'] == year
            text = R.page_text(version['raw'])
            assert R.norm_text(card['quote']) in text
            owner_cards = [row for row in page['cards']
                           if row['literal_role_class'] == 'faculty_or_director' and R.name_match(pi, row['name'])]
            if not owner_cards and pi == 'Mahsa Shoaran':
                # This owned page renders its director in a custom block,
                # while the seven student cards use the standard template.
                assert page['family'] == 'inl'
                owner_quote = 'Head of Laboratory Mahsa Shoaran Position Associate Professor'
            elif not owner_cards and pi == 'Olaf Blanke':
                assert page['family'] == 'lnco'
                owner_quote = 'Prof. Olaf Blanke Laboratory director, Full Professor at the Neuro-X institute'
            else:
                assert len(owner_cards) == 1, (pi, source['source_url'])
                owner_quote = owner_cards[0]['quote']
            assert R.norm_text(owner_quote) in text
            student = dict(name=name, role=role, years=[year],
                           relationship='membership', lab_scoped_identity=True,
                           url=source['source_url'], sha256=source['sha256'], quote=card['quote'],
                           person_profile_uri=card['person_href'],
                           captured=source['fetched_at'], capture_url=source['url'],
                           additional_sources=[dict(url=source['source_url'], sha256=source['sha256'], quote=owner_quote)],
                           source_role_literal=card['literal_job_title'],
                           years_basis='exact_owned_current_roster_capture_observation_only',
                           note=('Owned single-PI lab membership observed only in the actual original capture year. '
                                 'No programme start, continuous interval, completed degree or personal advising asserted. '
                                 + ' '.join(card['qualifications'])))
            # One generic administrative student card is explicitly scoped by
            # a pure PhD-students section in the independently read source.
            if role == 'phd' and card['literal_job_title'] == 'Student/Auxiliary':
                assert pi == 'Florent Krzakala' and name == 'Eymeric Dorian Despujols'
                assert card['source_local_same_URI_anchors'][0]['heading'] == 'PhD students'
                assert R.norm_text('PhD students') in text
                student.update(role_heading='PhD students', heading_quote='PhD students')
            memberships.append(dict(student=student, source_review_page_index=finding['page_index'],
                                    source_review_card_index=finding['card_index']))
        if memberships:
            cases.append(dict(case_id=f'{pi}|{name}|new-person-card-membership', pi=pi,
                              source_name=name, memberships=memberships))
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    grouped = collections.defaultdict(list)
    for case in cases:
        grouped[case['pi']].extend(row['student'] for row in case['memberships'])
    assert not validate([dict(pi=pi, students=rows) for pi, rows in grouped.items()], schema)
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exact_independent_approval', scientific_inputs_changed=False,
                  native_job=33026033, students_sha256=sha(native_path), few_students_input_sha256=sha(few_path),
                  source_facts_review=dict(file=review_path.name, sha256=sha(review_path)),
                  cases=cases, holds=holds,
                  counts=dict(new_members=len(cases), source_observations=sum(len(c['memberships']) for c in cases)),
                  qualification='All candidate missing-name pairs from the v1 independent current-card research are accounted for. Existing role/date gaps are separate work, not silently approved. Shared/multi-PI sources are excluded by the source review. Additional v2 template families remain separate pending research. Source facts do not approve these exact mutations; approval must bind this proposal SHA and exhaustive case IDs.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), counts=result['counts'], holds=len(holds))))


if __name__ == '__main__':
    main()
