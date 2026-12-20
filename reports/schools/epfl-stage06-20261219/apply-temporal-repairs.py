"""Restartably record only an exact independently approved temporal proposal."""
import copy
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import evidence_store as E
from schema_check import validate

REPORT = Path(os.environ['EPFL_REPAIR_REPORT_ROOT']).resolve()
BASE = P.SCRATCH / 'epfl-stage06-20261219'
ROOT = Path(os.environ['EPFL_REPAIR_EXPORT_ROOT']).resolve()
PROPOSAL = REPORT / 'proposed-legacy-temporal-repairs.v2.json'
REVIEW = REPORT / 'independent-exact-temporal-repair-review.v2.json'
CHECKPOINT = BASE / 'temporal-store-application-checkpoint.json'
RECEIPT = BASE / 'temporal-store-application-receipt.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temp.replace(path)


def main():
    assert ROOT == Path(os.environ['SNAPSHOT_REPO']).resolve()
    proposal = json.loads(PROPOSAL.read_text())
    review = json.loads(REVIEW.read_text())
    proposal_sha, review_sha = sha(PROPOSAL), sha(REVIEW)
    assert review['decision'] == 'approve_exact_temporal_repairs'
    assert review['proposal_sha256'] == proposal_sha
    assert review['reviewer'] != proposal['author']
    assert not review['held_case_ids'] and not proposal['pending_cases']
    assert set(review['approved_case_ids']) == {c['case_id'] for c in proposal['cases']}
    assert len(review['approved_case_ids']) == len(proposal['cases'])
    schema = json.loads((ROOT / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in proposal['cases']], schema)
    probe = BASE / 'all-member-preimages-final-repair-inputs-r2.json'
    assert sha(probe) == proposal['preimage_probe_sha256']
    identity_input = E.shared_dir(ROOT) / 'student-identity-review.json'
    identity_receipt = json.loads((BASE / 'managed-inputs-final-repair-inputs-r2.json').read_text())
    assert sha(identity_input) == identity_receipt['identity_sha256']
    assert sha(E.school_dir('epfl',ROOT)/'few-students-evidence.json') == identity_receipt['few_students_sha256']
    shared = E.shared_dir(ROOT) / 'student-corrections.json'
    before = json.loads(shared.read_text())
    other_schools = [r for r in before if r.get('school') != 'epfl']
    targets = {(c['correction']['pi'], c['correction']['student']) for c in proposal['cases']}
    assert len(targets) == len(proposal['cases'])
    records = E.find('epfl', 'student-corrections.json')
    already = {}
    for eid, _, _, _, _, record in records:
        target = record.get('pi'), record.get('student')
        if target not in targets:
            continue
        assert record.get('proposal_sha256') == proposal_sha, target
        assert record['case_id'] not in already
        already[record['case_id']] = (eid, record)
    changes = [n for n, (old, new) in E.shared_texts('epfl', root=ROOT).items()
               if old is not None and old != new]
    assert set(changes).issubset({'student-corrections.json'})
    if CHECKPOINT.exists():
        checkpoint = json.loads(CHECKPOINT.read_text())
        assert checkpoint['proposal_sha256'] == proposal_sha
        assert checkpoint['independent_review_sha256'] == review_sha
        assert checkpoint['other_school_rows_sha256'] == hashlib.sha256(E.compact(other_schools).encode()).hexdigest()
    else:
        assert not already
        checkpoint = dict(school='epfl', proposal_sha256=proposal_sha,
                          independent_review_sha256=review_sha,
                          before_store_backup_sha256=E.backup(['epfl'])['epfl'],
                          other_school_rows_sha256=hashlib.sha256(E.compact(other_schools).encode()).hexdigest(),
                          records=[])
        save(CHECKPOINT, checkpoint)
    ids = []
    for index, case in enumerate(proposal['cases']):
        decision = copy.deepcopy(case['correction'])
        assert decision['school'] == 'epfl' and decision['expected_member_sha256']
        decision.update(case_id=case['case_id'], proposal_sha256=proposal_sha,
                        independent_review_sha256=review_sha,
                        reviewed_by=review['reviewer'], reviewed_on=review['reviewed_on'])
        if case['case_id'] in already:
            eid, old = already[case['case_id']]
            assert old == decision, case['case_id']
        else:
            eid = E.record('epfl', 'student-corrections.json', decision,
                           source=str(ROOT / 'reports/schools/epfl-stage06-20261219' / REVIEW.name), decided_by=proposal['author'],
                           reviewed_by=review['reviewer'], shared=True,
                           note='Exact full-member guarded temporal postimage independently approved; source conflicts and scope holds retained. No audit verdict or native promotion.')
        ids.append(dict(case_id=case['case_id'], evidence_id=eid))
        checkpoint['records'] = ids
        save(CHECKPOINT, checkpoint)
        if (index + 1) % 50 == 0:
            print(json.dumps(dict(recorded=index + 1, total=len(proposal['cases']))), flush=True)
    changes = [n for n, (old, new) in E.shared_texts('epfl', root=ROOT).items()
               if old is not None and old != new]
    assert set(changes).issubset({'student-corrections.json'})
    exported = E.sync_shared('epfl', root=ROOT)
    after = json.loads(shared.read_text())
    assert [r for r in after if r.get('school') != 'epfl'] == other_schools
    actual = [r for r in after if r.get('proposal_sha256') == proposal_sha]
    assert len(actual) == len(proposal['cases'])
    assert not validate(after, schema)
    checkpoint.update(records=ids, shared_exports=exported,
                      after_store_backup_sha256=E.backup(['epfl'])['epfl'],
                      other_school_rows_unchanged=True, shared_export_sha256=sha(shared),
                      native_rebuilt_or_promoted=False, scientific_decisions_recorded=len(ids))
    save(RECEIPT, checkpoint)
    print(json.dumps(dict(receipt=str(RECEIPT), recorded=len(ids), exports=exported)), flush=True)


if __name__ == '__main__':
    main()
