"""Translate complete V2 source research into additional exact membership proposals."""
import collections
import hashlib
import json
import re
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = REPORT / 'proposed-v2-additional-current-memberships.json'
    assert not out.exists(), 'Preserve frozen proposals'
    review_path = REPORT / 'independent-current-person-card-source-facts.v2.json'
    assert sha(review_path) == 'd889732fd5eae04e903c1d7e69cae814be72a2ea2c116883a5a3e18b25a4c38b'
    reviewed = json.loads(review_path.read_text())
    pages = reviewed['all176_source_versions_and3231_raw_cards']
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    pending = collections.defaultdict(list)
    manifest_path = REPORT / 'r8-new-membership-batch-manifest.v2.json'
    for artifact in json.loads(manifest_path.read_text())['artifacts']:
        path = REPORT / artifact['file']
        assert sha(path) == artifact['sha256']
        proposal = json.loads(path.read_text())
        for case in proposal['cases']:
            pi = case.get('pi') or proposal['pi']
            rows = [row['student'] for row in case['memberships']] if 'memberships' in case else [case['student']]
            pending[pi].extend(rows)
    proposed = collections.defaultdict(list)
    prior_covered, holds = [], []
    versions = {}

    def make(pi, name, role, year, source, quote, owner_quote, **extra):
        key = source['source_url'], source['sha256']
        if key not in versions:
            versions[key] = H['original'](*key)
        version = versions[key]
        assert version and version['year'] == year
        text = R.page_text(version['raw'])
        assert R.norm_text(quote) in text and R.norm_text(owner_quote) in text
        return dict(name=name, role=role, years=[year], relationship='membership', lab_scoped_identity=True,
                    url=key[0], sha256=key[1], quote=quote, captured=source['fetched_at'], capture_url=source['url'],
                    additional_sources=[dict(url=key[0], sha256=key[1], quote=owner_quote)],
                    years_basis='actual_owned_current_roster_capture_point',
                    note='Source-bound owned-lab membership only. Actual capture/archive observation year; no programme start, continued interval, degree conferral or personal-adviser claim.', **extra)

    for finding in reviewed['new_and_changed_layout_student_role_date_gap_candidates']:
        if finding['existing_candidates']:
            continue
        pi, name = finding['pi'], finding['name']
        existing = [r['name'] for r in native[pi] if R.name_match(name, r['name'])]
        if existing:
            holds.append(dict(pi=pi, source_name=name, existing_candidates=existing,
                              reason='Compatible existing native identity; no duplicate admission.'))
            continue
        prior = [r['name'] for r in pending[pi] if R.name_match(name, r['name'])]
        if prior:
            prior_covered.append(dict(pi=pi, name=name, source=finding['source'],
                                      covered_by='Unchanged earlier171-case omission proposal; do not admit twice.'))
            continue
        page = pages[finding['page_index']]
        assert page['source']['sha256'] == finding['source']['sha256']
        assert page['source_owner'] == pi
        assert page['ownership_disposition'] in (
            'own_single_current_PI_lab', 'owned_lab_membership_only_after_PI_window_and_currentness_guards')
        card = page['cards'][finding['card_index']]
        assert card['name'] == name and card['quote'] == finding['quote']
        assert card['student_status_from_this_card'] is True
        owner_cards = [c for c in page['cards'] if R.name_match(pi, c['name'])
                       and re.search(r'professor|director', c['literal_job_title'], re.I)]
        assert owner_cards, (pi, name)
        role = {'student': 'student', 'phd': 'phd', 'visiting': 'visiting', 'intern': 'intern'}[finding['literal_role_class']]
        student = make(pi, name, role, finding['source']['year'], finding['source'], finding['quote'],
                       owner_cards[0]['quote'], source_role_literal=card['literal_job_title'],
                       person_profile_uri=card['person_href'])
        if not any(row['student'] == student for row in proposed[pi, name]):
            proposed[pi, name].append(dict(student=student, source_page_index=finding['page_index'],
                                          source_card_index=finding['card_index']))

    manual = reviewed['SACS_complete_MSc_project_block_followup']['four_missing_source_positive_student_leads']
    manual += reviewed['additional_archived_SACS_project_source_facts']['complete_project_block']
    assert len(manual) == 11
    for finding in manual:
        pi, name = finding['pi'], finding['name']
        assert not [r for r in native[pi] + pending[pi] if R.name_match(name, r['name'])]
        year = finding.get('observation_year') or finding['years'][0]
        source = finding['source']
        key = source['source_url'], source['sha256']
        version = H['original'](*key)
        assert version
        owner_quotes = ['Faculty Prof. Anne-Marie Kermarrec', 'Anne-Marie Kermarrec Full Professor']
        owner_quote = next(q for q in owner_quotes if R.norm_text(q) in R.page_text(version['raw']))
        student = make(pi, name, finding['literal_source_role'], year, source, finding['quote'], owner_quote,
                       role_heading=finding['source_section'], heading_quote=finding['source_section'],
                       source_role_literal=finding['quote'].split('(', 1)[-1].rstrip(')'))
        proposed[pi, name].append(dict(student=student, source_manual_project=True))
    cases = [dict(case_id=f'{pi}|{name}|v2-additional-membership', pi=pi, source_name=name, memberships=rows)
             for (pi, name), rows in sorted(proposed.items())]
    grouped = collections.defaultdict(list)
    for case in cases:
        grouped[case['pi']].extend(row['student'] for row in case['memberships'])
    assert not validate([dict(pi=pi, students=rows) for pi, rows in grouped.items()],
                        json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    assert len(cases) == 49 and not holds
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_final_consolidation_and_exact_independent_approval',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  independent_source_facts=dict(file=review_path.name, sha256=sha(review_path)),
                  protected_prior_omission_manifest_sha256=sha(manifest_path),
                  cases=cases, prior_covered_observations=prior_covered, holds=holds,
                  qualification='All45 missing-name pairs in the additional/changed-layout source research are accounted for:7 people already proposed in unchanged v1-source memberships and38 additional people. The complete11-person manual SACS project cohort adds11 further names. No scientific mutation, final exact approval, shared-page attribution or audit verdict transfer.')
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), sha256=sha(out), new_members=len(cases))))


if __name__ == '__main__':
    main()
