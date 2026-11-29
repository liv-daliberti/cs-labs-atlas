"""Apply the complete two-row joint-home correction, retaining failed audit history."""
import copy
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import atlas_paths as P

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
proposal_path = base / 'new-web-review/ready-secondary-home-class-proposals.json'
proposal = json.loads(proposal_path.read_text())
loader = importlib.util.spec_from_file_location('source_reader', Path(__file__).parent.parent / 'purdue-vt-stage3-20261129/apply-site-repairs.py')
S = importlib.util.module_from_spec(loader)
loader.loader.exec_module(S)
for case in proposal['cases']:
    patch = case['root_co_patch']
    assert patch['primary_stated'] is False and patch['home_selection_basis'] == 'first_listed_site'
    assert patch['home_department'] == patch['home_department_evidence'][0]['ordered_departments'][0]
    for proof in patch['home_department_evidence']:
        source = S.source('cambridge', proof['sha256'])
        assert ' '.join(proof['quote'].split()) in source['text']
path = P.reviewed_path('census-overrides-school.json', 'cambridge', code=Path.cwd())
doc = json.loads(path.read_text())
for case in proposal['cases']:
    name = case['pi']
    row = doc.setdefault(name, {})
    row['before_secondary_home_class_repair'] = copy.deepcopy(row)
    row.update(case['root_co_patch'])
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
shutil.copyfile(path, P.data('census-overrides-school.json', 'cambridge'))
receipt = base / 'secondary-home-repairs-applied.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(cases=[c['pi'] for c in proposal['cases']],
    target_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    source_proposal_sha256=hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
    failed_audit_preserved=str(base / 'new-web-review/candidate03-homes-verdicts.json')),
    indent=2, ensure_ascii=False) + '\n')
print(receipt)
