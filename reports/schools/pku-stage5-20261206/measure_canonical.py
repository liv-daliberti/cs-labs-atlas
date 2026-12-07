"""Measure only the promoted PKU row, guarding all canonical scientific inputs."""
import json
import os
from pathlib import Path
import runpy

import atlas_paths as P
import school_closeout as C
import stage_gate as G

root = P.SCRATCH / 'first40-stage05-20261203' / os.environ.get('ATLAS_PKU_TABLE_RUN', 'table-pku-final-1207')
recipe = Path(os.environ['CS_ATLAS_TOOLS']).parent / 'reports/schools/easy-wins-20261126/refresh.py'
baseline = json.loads((recipe.parent / 'baseline.json').read_text())
index = baseline['school_order'].index('pku')
out = root / 'shards/pku'
out.mkdir(parents=True, exist_ok=True)
os.environ.update(ATLAS_PROGRESS_OUT_DIR=str(out), ATLAS_PROGRESS_SHARD_COUNT='40',
                  ATLAS_PROGRESS_SHARD_INDEX=str(index))
G.ACCURACY_DIR = P.CODE / 'accuracy'
specs = C.input_specs('pku')
for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'copies.json', 'dblp-ids.json']:
    specs[str(P.data(name, 'pku'))] = dict(content=True)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}


before = state()
runpy.run_path(str(recipe), run_name='__main__')
after = state()
changed = [p for p in before if before[p] != after[p]]
snapshot_path = out / 'snapshot.json'
snapshot = json.loads(snapshot_path.read_text())
row = snapshot['rows'][0]
assert row['school'] == 'pku'
row.update(measurement_code_commit=snapshot['main_commit'], gates_code_commit=snapshot['main_commit'],
           gates_measured_at_utc=row['measured_at_utc'], gate_accuracy_data_root=str(G.ACCURACY_DIR))
snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n')
(out / 'input-guard.json').write_text(json.dumps(dict(school='pku', source_commit=snapshot['main_commit'],
    changed=changed, result='pass' if not changed else 'changed_retry_required', before=before), ensure_ascii=False, indent=2) + '\n')
assert not changed and all(row['gates'][str(i)]['gate'] == 'pass' for i in range(6))
print('PKU_STABLE_TABLE_MEASUREMENT', row['pis'], row['unique_papers'], row['copies']['local'], flush=True)
