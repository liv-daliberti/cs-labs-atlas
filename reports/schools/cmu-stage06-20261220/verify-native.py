"""Inventory exact CMU native conservation after the single approved build.

Unexpected differences are findings, not automatic approvals. The independently
reviewed raw gather supplies target postimages; final-stage differences stay
visible for source review.
"""
import argparse
import copy
import datetime
import hashlib
import json
from pathlib import Path

import atlas_paths as P
from pihier.links import student_role_ok


def read(path):
    return json.loads(path.read_text())


def index(rows):
    return {(pi, row['person']): row for pi, members in rows.items() for row in members}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--proposal', type=Path, required=True)
    parser.add_argument('--preview', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve()) and not args.out.exists()
    proposal, preview = read(args.proposal), read(args.preview)
    assert preview['proposal_sha256'] == sha(args.proposal)
    prior = index(read(args.run_dir / 'native-before/students.json'))
    current = index(read(P.data('students.json', 'cmu')))
    targets = {(row['pi'], member['person']) for row in proposal['native_overlaps'] for member in row['before_members']}
    expected = {(row['pi'], row['person']): row['member'] for row in preview['native_overlap_postimages']}
    assert set(expected) == targets and len(targets) == 48
    outside, target_differences, missing_proposals, retention_checks = [], [], [], []
    allowed_role_labels = {('Mayank Goel', 'Prerna Chikersal'), ('Anind K. Dey', 'Prerna Chikersal'),
                           ('Jaime G. Carbonell', 'Jesse Dunietz'), ('Lori Levin', 'Jesse Dunietz')}
    # Keep the exact actual PI keys in the original gather receipt authoritative.
    known_role_diffs = {(row['pi'], row['person']): row
                        for row in preview['outside_targets_different_at_gather']}
    issues = []
    for key, before in prior.items():
        after = current.get(key)
        if key in targets:
            if after != expected[key]:
                target_differences.append(dict(pi=key[0], person=key[1], before=before,
                                               approved_gather=expected[key], final=after))
            continue
        if after == before:
            continue
        known = known_role_diffs.get(key)
        role_only = bool(known and after is not None
                         and {k: v for k, v in after.items() if k != 'roles'} == {k: v for k, v in before.items() if k != 'roles'}
                         and after == known['current_gather'])
        entry = dict(pi=key[0], person=key[1], before=before, final=after,
                     prior_reviewed_gather_role_only=role_only,
                     label_pair_expected=(key[0], before['name']) in allowed_role_labels)
        outside.append(entry)
        if not role_only:
            issues.append(dict(issue='unexpected non-target native difference', pi=key[0], person=key[1]))
    for row in preview['retained_proposal_checks']:
        key = (row['pi'], row['member']['person'])
        if current.get(key) != row['member']:
            missing_proposals.append(dict(proposal_index=row['proposal_index'], pi=key[0],
                                          approved_gather=row['member'], final=current.get(key)))
    for row in preview['qualified_native_retention_checks']:
        pi = proposal['cases'][row['proposal_index']]['before']['pi']
        key = (pi, row['actual'][0]['person'])
        after = current.get(key)
        valid = after == row['actual'][0] and not student_role_ok(after)
        retention_checks.append(dict(proposal_index=row['proposal_index'], pi=pi, person=key[1], valid=valid))
        if not valid:
            issues.append(dict(issue='generic-member identity/eligibility changed', pi=pi, person=key[1]))
    before_pis = read(args.run_dir / 'native-before/pis.json')
    after_pis = read(P.data('pis.json', 'cmu'))
    identity_keys = ('pi', 'personIds', 'names', 'rank', 'title', 'periods')
    old_identity = [{k: row.get(k) for k in identity_keys} for row in before_pis]
    new_identity = [{k: row.get(k) for k in identity_keys} for row in after_pis]
    evaluation_dates = []
    normalized_new = copy.deepcopy(new_identity)
    for old, new in zip(old_identity, normalized_new):
        if old['pi'] != new['pi'] or len(old.get('periods') or []) != len(new.get('periods') or []):
            continue
        for prior_period, current_period in zip(old.get('periods') or [], new.get('periods') or []):
            without_date = lambda row: {k: v for k, v in row.items() if k != 'asof'}
            if (str(prior_period.get('id', '')).startswith('listing_bridge_')
                    and without_date(prior_period) == without_date(current_period)
                    and prior_period.get('asof') != current_period.get('asof')
                    and current_period.get('asof') == datetime.date.today().isoformat()):
                evaluation_dates.append(dict(pi=old['pi'], period=prior_period['id'],
                                             before=prior_period.get('asof'), after=current_period['asof'],
                                             source_dates_bounds_evidence_unchanged=True))
                current_period['asof'] = prior_period.get('asof')
    if old_identity != normalized_new:
        issues.append(dict(issue='PI identity/rank/period roster changed'))
    report = dict(school='cmu', producer_commit=read(args.run_dir / 'inputs.json')['code_commit'],
                  proposal_sha256=sha(args.proposal), preview_sha256=sha(args.preview),
                  baseline_members=len(prior), final_members=len(current), baseline_pis=len(before_pis), final_pis=len(after_pis),
                  pi_identities_ranks_source_periods_unchanged=old_identity == normalized_new,
                  derived_period_evaluation_date_changes=evaluation_dates,
                  native_overlap_members=len(targets), outside_differences=outside,
                  targeted_final_stage_differences=target_differences,
                  retained_proposal_final_stage_differences=missing_proposals,
                  generic_member_retention_checks=retention_checks,
                  new_members=[dict(pi=pi, member=row) for (pi, person), row in current.items() if (pi, person) not in prior],
                  removed_members=[dict(pi=pi, member=row) for (pi, person), row in prior.items() if (pi, person) not in current],
                  issues=issues,
                  qualification='Target/final-stage differences must be read before closeout; this inventory does not authorize unknown scientific changes.')
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({key: report[key] for key in ('baseline_members', 'final_members', 'baseline_pis', 'final_pis')}))
    print(json.dumps(dict(issues=len(issues), targeted_final_stage_differences=len(target_differences),
                          retained_proposal_final_stage_differences=len(missing_proposals), outside_differences=len(outside))))
    assert not issues, 'Inspect unexpected native differences'


if __name__ == '__main__':
    main()
