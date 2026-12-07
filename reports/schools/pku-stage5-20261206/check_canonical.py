"""Verify exact PKU delivery, stable canonical gates, and preserved facts."""
import ast
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess

import atlas_paths as P
import overlay_root as O
import school_closeout as C
import stage_gate as G

folder = Path(__file__).parent
plan = json.loads((folder / 'root-final-corrected19-promotion-plan-v2.json').read_text())
applied_folder = P.SCRATCH / 'first40-stage05-20261203/promotion-pku-final-1207'
out = P.SCRATCH / 'first40-stage05-20261203' / os.environ.get('ATLAS_PKU_CANONICAL_RUN', 'promotion-pku-final-1207')
out.mkdir(exist_ok=True)
applied = json.loads((applied_folder / 'applied.json').read_text())
assert applied['applied'] and applied['rows'] == plan['planned_copies']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


for row in plan['planned_copies']:
    assert str(P.data(row['name'], 'pku')) == row['target']
    assert sha(row['target']) == row['sha256']
for relative, digest in plan['frozen_reviewed_file_hashes'].items():
    assert sha(P.CODE / relative) == digest
specs = C.input_specs('pku')
for row in plan['planned_copies']:
    specs[row['target']] = dict(content=True)
G.ACCURACY_DIR = P.CODE / 'accuracy'


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}


before = state()
gates = {str(i): G.evaluate('pku', str(i)) for i in range(6)}
# Reuse only the pure, already reviewed fact readers; never run native.py's
# build/submission code while checking the canonical package.
module = ast.parse((folder / 'native.py').read_text())
definitions = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in ('read', 'encoded', 'facts')]
assert len(definitions) == 3
namespace = {'json': json, 'gzip': __import__('gzip')}
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(folder / 'native.py'), 'exec'), namespace)
facts = namespace['facts']
canonical = facts(P.data('pis.json', 'pku').parent)
original = facts(P.SCRATCH / 'stage5-pku-20261206/admitted')
latest = facts(O.out_part(Path(plan['latest_previous_positive_overlay']), 'pku', 'derived', layout=O.layout_of()))
comparisons = {}
for label, baseline in [('original', original), ('latest_positive', latest)]:
    comparisons[label] = {kind: dict(before=len(baseline[kind]), after=len(canonical[kind]),
                                    missing=sorted(baseline[kind] - canonical[kind]),
                                    added=sorted(canonical[kind] - baseline[kind])) for kind in baseline}
    assert all(not row['missing'] for row in comparisons[label].values()), label
assert len(canonical['pis']) == 179 and len(canonical['student_rows']) == 1103
assert len(canonical['lab_paper_claims']) == 6111 and len(canonical['pi_names']) == 364
assert len(comparisons['original']['pi_period_facts']['added']) == 1
for row in plan['planned_copies']:
    assert sha(row['target']) == row['sha256']
after = state()
changed = [p for p in before if before[p] != after[p]]
result = dict(school='pku', measured_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
              gates=gates, all_0_to_5_pass=all(g['gate'] == 'pass' and not g['items'] for g in gates.values()),
              canonical_inputs_stable=not changed, stable_inputs=not changed, changed_inputs=changed,
              code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
              live_main_commit=subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip(),
              native_producer=plan['native_code_commit'], native_job='32759697',
              delivery_sha256=sha(applied_folder / 'applied.json'), preservation=comparisons, canonical_inputs=before)
destination = out / 'canonical-gates.json'
assert not destination.exists()
destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
assert not changed and result['all_0_to_5_pass']
print('CANONICAL_PKU_0_TO_5_PASS_179_PIS_1103_MEMBERS_6111_CLAIMS', destination, flush=True)
