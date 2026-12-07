"""Publish one stable PKU measurement while preserving all other observations."""
import copy
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess

import atlas_paths as P
import paper_code as PC

repo = Path(__file__).resolve().parents[3]
table = repo / 'reports/schools/easy-wins-20261126'
status_dir = repo / 'reports/schools/first40-stage05-20261203'
q = P.SCRATCH / 'first40-stage05-20261203'
table_run = q / os.environ.get('ATLAS_PKU_TABLE_RUN', 'table-pku-final-1207')
out = table_run / 'render-staging'
out.mkdir(parents=True, exist_ok=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


protected_names = ('snapshot.json', 'snapshot-ranked.json', 'onboarding-snapshot.json')
protected = {name: sha(table / name) for name in protected_names}
old = json.loads((table / 'snapshot.json').read_text())
ranked = json.loads((table / 'snapshot-ranked.json').read_text())
original_rows = {r['school']: copy.deepcopy(r) for r in old['rows']}
assert len(original_rows) == 40
fresh_dir = table_run / 'shards/pku'
fresh = json.loads((fresh_dir / 'snapshot.json').read_text())
guard = json.loads((fresh_dir / 'input-guard.json').read_text())
assert guard['result'] == 'pass' and not guard['changed']
assert len(fresh['rows']) == 1 and fresh['rows'][0]['school'] == 'pku'
row = fresh['rows'][0]
assert row['pis'] == 179 and row['pi_paper_rows'] == 6111
assert all(row['gates'][str(i)]['gate'] == 'pass' for i in range(6))
for name, signature in row['source_signatures'].items():
    path = Path(row['sources'][name])
    actual = [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None
    assert actual == signature, ('PKU changed after measurement', name)
old['rows'] = [copy.deepcopy(row) if r['school'] == 'pku' else r for r in old['rows']]
old.update(main_commit=fresh['main_commit'], generated_at_eastern=fresh['generated_at_eastern'],
           generated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
           refresh_scope=dict(remeasured_schools=['pku'], note='Other scientific and code observations retain their individual prior times.'))
measurement = dict(school='pku', source_commit=fresh['main_commit'], started_at_utc=fresh['started_at_utc'],
                   measured_at_utc=row['measured_at_utc'], snapshot=str(fresh_dir / 'snapshot.json'),
                   snapshot_sha256=sha(fresh_dir / 'snapshot.json'), guard=str(fresh_dir / 'input-guard.json'),
                   guard_sha256=sha(fresh_dir / 'input-guard.json'))
assert sum(r['school'] == 'pku' for r in old['measurement_runs']) == 1
old['measurement_runs'] = [measurement if r['school'] == 'pku' else r for r in old['measurement_runs']]
dump(out / 'snapshot.json', old)
shutil.copy2(table / 'onboarding-snapshot.json', out / 'onboarding-snapshot.json')
prior_code = {r['school']: copy.deepcopy(r['paper_code']) for r in ranked['rows']}
for r in (ranked.get('onboarding') or {}).get('rows', []):
    if 'paper_code' in r:
        prior_code.setdefault(r['school'], copy.deepcopy(r['paper_code']))
actual_progress = PC.progress
PC.progress = lambda school: actual_progress(school) if school == 'pku' else copy.deepcopy(prior_code[school])
os.environ['ATLAS_PROGRESS_OUT_DIR'] = str(out)
runpy.run_path(str(table / 'render.py'), run_name='__main__')
rendered = json.loads((out / 'snapshot.json').read_text())
assert all(r == original_rows[r['school']] for r in rendered['rows'] if r['school'] != 'pku')
assert sha(out / 'onboarding-snapshot.json') == protected['onboarding-snapshot.json']
new_ranked = json.loads((out / 'snapshot-ranked.json').read_text())
assert all(r['paper_code'] == prior_code[r['school']] for r in new_ranked['rows'] if r['school'] != 'pku')
source = q / 'canonical-table-pku-final-1207'
source.mkdir(exist_ok=True)
baseline = json.loads((table / 'baseline.json').read_text())
prior_status = json.loads((status_dir / 'status.json').read_text())
prior_gate_source = Path(prior_status['source_directory'])
for school in baseline['school_order']:
    target = source / school
    target.mkdir(exist_ok=True)
    previous_gate = prior_gate_source / school / 'gates.json'
    if previous_gate.resolve() != (target / 'gates.json').resolve():
        shutil.copy2(previous_gate, target / 'gates.json')
canonical_path = q / os.environ.get('ATLAS_PKU_CANONICAL_RUN', 'promotion-pku-final-1207') / 'canonical-gates.json'
canonical = json.loads(canonical_path.read_text())
assert canonical['canonical_inputs_stable'] and canonical['all_0_to_5_pass']
dump(source / 'pku/gates.json', canonical)
status_out = out / 'first40'
subprocess.run([os.environ.get('CS_ATLAS_PY', 'python'), str(status_dir / 'status.py'), '--source', str(source),
                '--baseline', str(table / 'baseline.json'), '--output', str(status_out), '--proposals-source', str(q)], check=True)
status = json.loads((status_out / 'status.json').read_text())
assert status['through_stage_5'] == 32 and status['all_through_stage_4']
labels = {r['school']: r['label'] for r in rendered['rows']}
opened = sorted((len(r['open_findings']), r['school']) for r in status['rows'] if not r['all_0_to_5_pass'])
previous = (status_dir / 'README.md').read_text()
lines = ['# Original forty schools through stage five', '',
         '**December 7 canonical checkpoint: 32/40 pass every gate 0–5. All 40 pass gates 0–4.**', '',
         'PKU is newly delivered from native run 32759697 and fresh stable canonical checks. All 179 PIs, 1,103 memberships and all original positive facts are preserved. Paper relationships increase 5,883→6,111. Three independently reviewed bounded paper-coverage explanations remain nonfiltering. Exact source and audit history is in [PKU delivery](../pku-stage5-20261206/report.md).', '',
         '## Remaining eight schools', '', '| School | Stage-five findings |', '| --- | ---: |']
lines += [f'| {labels[school]} | {count:,} |' for count, school in opened]
lines += ['', 'These recorded counts retain each school’s own observation time. Private research and builds receive no completion credit.', '',
          '## Retained earlier checkpoint', '', '\n'.join('#' + line if line.startswith('#') else line for line in previous.splitlines())]
(status_out / 'README.md').write_text('\n'.join(lines) + '\n')
with (status_out / 'open-cases-20261206.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['school', 'stage', 'pi', 'kind', 'finding', 'measured_at_utc'])
    writer.writeheader()
    for r in status['rows']:
        for finding in r['open_findings']:
            text = finding['finding']
            kind = 'missing_anchor' if ': no DBLP id' in text else 'zero_yield' if ': anchors yield 0 papers' in text else 'identity_audit' if 'identity audit' in text else 'other'
            pi = text.split(': no DBLP id')[0] if kind == 'missing_anchor' else text.split(': anchors yield 0 papers')[0] if kind == 'zero_yield' else ''
            writer.writerow(dict(school=r['school'], stage=finding['stage'], pi=pi, kind=kind, finding=text, measured_at_utc=r['measured_at_utc']))
readme = re.sub(r'^\*\*Stages 0–5:.*$', '**Stages 0–5: 32/40 original schools pass every gate.** All 40 pass gates 0–4. PKU is newly delivered; exact outstanding cases are in [NEXT-WINS.md](NEXT-WINS.md).', (table / 'README.md').read_text(), count=1, flags=re.M)
(out / 'README.md').write_text(readme + '\nThe PKU-only refresh is bound in `PKU-STAGE5-REFRESH-EVIDENCE-20261207.json`; other scientific and code observations retain their prior times.\n')
next_lines = ['# Remaining stage-five schools', '', '32/40 original schools pass every gate through stage 5. All 40 pass gates 0–4.', '', '| School | Stage-five findings |', '| --- | ---: |']
next_lines += [f'| {labels[school]} | {count:,} |' for count, school in opened]
next_lines += ['', 'Only PKU was newly measured. These counts preserve the other schools’ recorded canonical observation times. Findings can repeat a PI. Private trials receive no completion credit.']
(out / 'NEXT-WINS.md').write_text('\n'.join(next_lines) + '\n')
dump(out / 'PKU-STAGE5-REFRESH-EVIDENCE-20261207.json', dict(canonical_through_stage_5=32, measurement=measurement,
     protected_source_hashes=protected, other39_scientific_observations_exactly_preserved=True,
     onboarding_snapshot_exactly_preserved=True, other_paper_code_observations_exactly_preserved=True,
     canonical_gates_sha256=sha(canonical_path), delivery_sha256=sha(q / 'promotion-pku-final-1207/applied.json')))
assert all(sha(table / name) == digest for name, digest in protected.items()), 'Concurrent report edit'
for name in ['snapshot.json', 'snapshot-ranked.json', 'table.csv', 'table.txt', 'table.md', 'validation.json', 'README.md', 'NEXT-WINS.md', 'PKU-STAGE5-REFRESH-EVIDENCE-20261207.json']:
    shutil.copy2(out / name, table / name)
for name in ['status.json', 'status.csv', 'README.md', 'open-cases-20261206.csv']:
    shutil.copy2(status_out / name, status_dir / name)
print('PKU_ONLY_TABLE_REFRESH_32_OF_40', flush=True)
