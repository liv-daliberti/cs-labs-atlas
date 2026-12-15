"""Verify Brown PI, student, paper and reviewed-evidence conservation."""
import gzip
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import stage_gate

out = Path(os.environ['BROWN_REPORT'])


def read(path):
    return json.loads(path.read_text())


def papers(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


pis = read(P.data('pis.json', 'brown'))
before_pis = read(out / 'before-pis.json')
assert {p['pi']: p['personIds'] for p in pis} == {p['pi']: p['personIds'] for p in before_pis}
assert read(P.data('students.json', 'brown')) == read(out / 'before-students.json')
assert papers(P.data('student_papers.jsonl.gz', 'brown')) == papers(out / 'before-student_papers.jsonl.gz')
before = papers(out / 'before-lab_papers.jsonl.gz')
after = papers(P.data('lab_papers.jsonl.gz', 'brown'))
rows = {(p['pi'], p['oa']): p for p in after}
for old in before:
    current = rows[(old['pi'], old['oa'])]
    assert all(current.get(key) == old.get(key) for key in ['title', 'year', 'date', 'doi']), 'Original scientific record changed'
for name in ['census-overrides-school.json', 'identity-bindings-school.json', 'cs-related-review.json']:
    old, current = read(out / 'before-inputs' / name), read(P.data(name, 'brown'))
    if name == 'cs-related-review.json':
        assert old == current
    else:
        for person, entry in old.items():
            assert all(current[person].get(key) == value for key, value in entry.items()), (person, 'Original reviewed decision changed')
gates = {str(stage): stage_gate.evaluate('brown', stage) for stage in range(6)}
assert all(gates[str(stage)]['gate'] == 'pass' for stage in range(5))
receipt = P.data('report.json', 'brown').parent / '.incremental-build.json'
assert receipt.is_file(), 'Require a completed native build with unchanged inputs'
result = dict(pis_preserved=len(pis), original_links_preserved=len(before), original_scientific_fields_unchanged=True,
              students_unchanged=True, original_reviewed_values_preserved=True, gates=gates,
              links=len(after), unique_works=len({p['oa'] for p in after}),
              native_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest())
(out / os.environ.get('BROWN_VERIFICATION_NAME', 'private-verification.json')).write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
print('Verified:', len(pis), 'PIs;', len(after), 'links;', len(before), 'original scientific records unchanged; stages 0–4 pass.', flush=True)
