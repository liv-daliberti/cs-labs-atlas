"""Check the exact applied UCSD package and fresh stable canonical gates."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess

import atlas_paths as P
import school_closeout as C
import stage_gate as G

key = 'ucsd'
folder = Path(__file__).parent
plan_path = folder / 'final-frozen-promotion-plan.json'
plan = json.loads(plan_path.read_text())
out = P.SCRATCH / 'first40-stage05-20261203/promotion-ucsd-final-1207'
applied = json.loads((out / 'applied.json').read_text())
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert applied['applied'] and applied['checks']['source_plan_sha256'] == sha(plan_path)
assert applied['rows'] == plan['rows']
for row in plan['rows']:
    assert row['target'] == str(P.data(row['name'], key))
    assert sha(row['target']) == row['after']
specs = C.input_specs(key)
for row in plan['rows']:
    specs[row['target']] = dict(content=True)
G.ACCURACY_DIR = P.CODE / 'accuracy'
def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
before = state()
gates = {str(i): G.evaluate(key, str(i)) for i in range(6)}
after = state()
changed = [p for p in before if before[p] != after[p]]
result = dict(school=key, measured_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), gates=gates,
              all_0_to_5_pass=all(g['gate'] == 'pass' for g in gates.values()),
              canonical_inputs_stable=not changed, changed_inputs=changed,
              code_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
              native_producer=plan['source_and_audit_commit'], native_job=plan['native_job'],
              actual_delivery_sha256=sha(out / 'applied.json'), exact_applied_outputs=plan['rows'], canonical_inputs=before)
path = out / 'canonical-gates.json'
assert not path.exists()
path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
assert not changed and result['all_0_to_5_pass'], result
for row in plan['rows']:
    assert sha(row['target']) == row['after']
print(path, 'PASS_ALL_0_TO_5_STABLE_EXACT_OUTPUTS')
