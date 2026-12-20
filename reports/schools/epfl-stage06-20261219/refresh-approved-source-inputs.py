"""Refresh private managed inputs only after exact store application succeeds."""
import argparse
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--application-receipt', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    candidate = Path(args.candidate).resolve()
    assert Path(P.CODE).resolve() == candidate, 'Run with CS_ATLAS_CODE and school-data slots set to the private candidate'
    receipt_path, output = Path(args.application_receipt), Path(args.output)
    assert candidate.is_relative_to(P.SCRATCH.resolve()) and candidate != root
    assert output.resolve().is_relative_to(P.SCRATCH.resolve()) and not output.exists()
    receipt = json.loads(receipt_path.read_text())
    assert receipt['other_school_rows_unchanged'] and not receipt['native_rebuilt_or_promoted']
    assert not E.check_view('epfl', root=root)
    school_dir, shared_dir = E.school_dir('epfl', candidate), E.shared_dir(candidate)
    assert school_dir.resolve().is_relative_to(candidate)
    assert shared_dir.resolve().is_relative_to(candidate)
    # The scientific store is authoritative. All per-school JSON files are
    # regenerated views; only the three approved layers may change here.
    names = ['student-corrections.json', 'student-identity-review.json']
    before_native = {name: sha(P.data(name, 'epfl', root=candidate))
                     for name in ['pis.json', 'students.json', 'report.json', 'collection.json.gz', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz']}
    other_before = {name: [r for r in json.loads((shared_dir / name).read_text()) if r.get('school') != 'epfl'] for name in names}
    school_exports = E.sync('epfl', root=candidate)
    shared_exports = E.sync_shared('epfl', root=candidate)
    assert set(school_exports).issubset({'few-students-evidence.json'})
    assert set(shared_exports).issubset(set(names))
    assert not E.check_view('epfl', root=candidate)
    assert sha(school_dir / 'few-students-evidence.json') == receipt['few_students_sha256']
    for name in names:
        current = json.loads((shared_dir / name).read_text())
        assert [r for r in current if r.get('school') != 'epfl'] == other_before[name]
        exported = json.loads((E.shared_dir(root) / name).read_text())
        assert [r for r in current if r.get('school') == 'epfl'] == [r for r in exported if r.get('school') == 'epfl']
    assert all(sha(P.data(name, 'epfl', root=candidate)) == value for name, value in before_native.items())
    result = dict(school='epfl', application_receipt=dict(path=str(receipt_path), sha256=sha(receipt_path)),
                  proposal_sha256=receipt['proposal_sha256'], independent_review_sha256=receipt['independent_review_sha256'],
                  candidate=str(candidate), school_exports=school_exports, shared_exports=shared_exports,
                  private_other_school_shared_rows_unchanged=True, native_and_collection_unchanged=before_native,
                  private_managed_view_valid=True, native_rebuilt_or_promoted=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
