"""Merge one sealed UCSD observation, preserving every other observation."""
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

import paper_code as PC

w = Path.cwd()
q = Path('/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203')
d = w / 'reports/schools/easy-wins-20261126'
r = w / 'reports/schools/first40-stage05-20261203'
out = q / 'table-ucsd-final-1207/render-staging'
out.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
dump = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n')
protected = {name: sha(d / name) for name in ('snapshot.json', 'snapshot-ranked.json', 'onboarding-snapshot.json')}
old = json.loads((d / 'snapshot.json').read_text())
old_ranked = json.loads((d / 'snapshot-ranked.json').read_text())
before_rows = {row['school']: copy.deepcopy(row) for row in old['rows']}
assert len(before_rows) == 40
fresh_dir = q / 'table-ucsd-final-1207/shards/ucsd'
fresh = json.loads((fresh_dir / 'snapshot.json').read_text())
guard = json.loads((fresh_dir / 'input-guard.json').read_text())
assert guard['result'] == 'pass' and not guard['changed']
assert len(fresh['rows']) == 1 and fresh['rows'][0]['school'] == 'ucsd'
ucsd = fresh['rows'][0]
assert ucsd['pis'] == 252 and ucsd['unique_papers'] > 0
assert all(ucsd['gates'][str(stage)]['gate'] == 'pass' for stage in range(6))
for name, signature in ucsd['source_signatures'].items():
    p = Path(ucsd['sources'][name])
    now = [p.stat().st_mtime_ns, p.stat().st_size] if p.is_file() else None
    assert now == signature, ('UCSD changed after measurement', name)
old['rows'] = [copy.deepcopy(ucsd) if row['school'] == 'ucsd' else row for row in old['rows']]
old.update(main_commit=fresh['main_commit'], generated_at_eastern=fresh['generated_at_eastern'],
           generated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
           refresh_scope={'remeasured_schools': ['ucsd'],
                          'note': 'Other scientific and code-discovery observations retain their own recorded measurement times and source snapshots.'})
run = dict(school='ucsd', source_commit=fresh['main_commit'], started_at_utc=fresh['started_at_utc'],
           measured_at_utc=ucsd['measured_at_utc'], snapshot=str(fresh_dir / 'snapshot.json'),
           snapshot_sha256=sha(fresh_dir / 'snapshot.json'), guard=str(fresh_dir / 'input-guard.json'),
           guard_sha256=sha(fresh_dir / 'input-guard.json'))
assert sum(item['school'] == 'ucsd' for item in old['measurement_runs']) == 1
old['measurement_runs'] = [run if item['school'] == 'ucsd' else item for item in old['measurement_runs']]
dump(out / 'snapshot.json', old)
relocation_path = q / 'retained-northwestern-measurement-1207/relocation-proof.json'
relocation = json.loads(relocation_path.read_text())
assert sha(d / 'onboarding-snapshot.json') == relocation['published_snapshot_sha256']
onboarding = json.loads((d / 'onboarding-snapshot.json').read_text())
prior_onboarding = copy.deepcopy(onboarding)
northwestern = next(row for row in onboarding['rows'] if row['school'] == 'northwestern')
for move in relocation['moves']:
    native = northwestern['native']
    name = move['name']
    assert native['sources'][name] == move['previous_published_path']
    assert native['source_signatures'][name] == move['original_signature']
    path = Path(move['frozen_snapshot_path'])
    now = [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None
    assert now == move['original_signature']
    assert (sha(path) if path.is_file() else None) == move['source_sha256']
    native['sources'][name] = str(path)
expected_onboarding = copy.deepcopy(prior_onboarding)
expected_native = next(row for row in expected_onboarding['rows'] if row['school'] == 'northwestern')['native']
for move in relocation['moves']:
    expected_native['sources'][move['name']] = move['frozen_snapshot_path']
assert onboarding == expected_onboarding
dump(out / 'onboarding-snapshot.json', onboarding)
prior_code = {row['school']: row['paper_code'] for row in old_ranked['rows']}
for row in (old_ranked.get('onboarding') or {}).get('rows', []):
    if 'paper_code' in row:
        prior_code.setdefault(row['school'], row['paper_code'])
real_progress = PC.progress
def retained_progress(school):
    return real_progress(school) if school == 'ucsd' else copy.deepcopy(prior_code[school])
PC.progress = retained_progress
os.environ['ATLAS_PROGRESS_OUT_DIR'] = str(out)
runpy.run_path(str(d / 'render.py'), run_name='__main__')
rendered = json.loads((out / 'snapshot.json').read_text())
after_rows = {row['school']: row for row in rendered['rows']}
assert all(after_rows[k] == v for k, v in before_rows.items() if k != 'ucsd')
assert json.loads((out / 'onboarding-snapshot.json').read_text()) == expected_onboarding
ranked = json.loads((out / 'snapshot-ranked.json').read_text())
for row in ranked['rows']:
    if row['school'] != 'ucsd':
        assert row['paper_code'] == prior_code[row['school']]
source = q / 'canonical-table-ucsd-final-1207'
source.mkdir(exist_ok=True)
baseline = json.loads((d / 'baseline.json').read_text())
for school in baseline['school_order']:
    target = source / school
    target.mkdir(exist_ok=True)
    shutil.copy2(q / 'canonical-table-nyu-final-1206' / school / 'gates.json', target / 'gates.json')
canonical_path = q / 'promotion-ucsd-final-1207/canonical-gates.json'
canonical = json.loads(canonical_path.read_text())
assert canonical['canonical_inputs_stable'] and canonical['all_0_to_5_pass']
canonical['stable_inputs'] = canonical['canonical_inputs_stable']
dump(source / 'ucsd/gates.json', canonical)
status_out = out / 'first40'
subprocess.run([os.environ.get('CS_ATLAS_PY', 'python'), str(r / 'status.py'), '--source', str(source),
                '--baseline', str(d / 'baseline.json'), '--output', str(status_out),
                '--proposals-source', str(q)], check=True)
status = json.loads((status_out / 'status.json').read_text())
assert status['through_stage_5'] == 31 and status['all_through_stage_4']
labels = {row['school']: row['label'] for row in rendered['rows']}
opened = sorted((len(row['open_findings']), row['school']) for row in status['rows'] if not row['all_0_to_5_pass'])
previous = (r / 'README.md').read_text().split('\n', 1)[1].lstrip()
previous = '\n'.join('#' + line if line.startswith('##') else line for line in previous.splitlines())
readme = ['# Original forty schools through stage five', '',
          '**December 6 canonical checkpoint: 31/40 pass every gate 0–5. All 40 pass gates 0–4.** No gate or threshold was waived. Other schools retain their individual earlier observation times.', '',
          f'UCSD is newly delivered from current-main native replay `32756840`, with independently reviewed source/cache evidence and fresh stable canonical checks. All 252 PIs, 100 student labs and 2,228 exact membership rows remain. PI–paper relationships increase from 10,606 to 12,756; student links increase from 5,051 to 5,441. The only removals are 19 individually reviewed exact PI/OpenAlex genre corrections and two poster student links; six other older claims remain through explicit editions. All previous identity anchors and seven plus two unresolved relationships remain; no unreviewed ORCID is added. The recount measures {ucsd["unique_papers"]:,} unique papers and {ucsd["copies"]["local"]:,} local copies. [Current delivery evidence](../ucsd-stage5-current-20261207/README.md) preserves both native runs and the earlier unapplied plan.', '',
          '## Remaining nine schools', '',
          'Counts are recorded canonical findings, potentially multiple per PI. Private research and builds receive no completion credit. Exact cases and observation times are in `status.json` and `open-cases-20261206.csv`.', '',
          '| School | Stage-five findings |', '| --- | ---: |']
readme += [f'| {labels[school]} | {count:,} |' for count, school in opened]
readme += ['', '## Retained earlier checkpoints', '',
           'The following material preserves earlier checkpoints and their then-current counts and private trials.', '', previous]
(status_out / 'README.md').write_text('\n'.join(readme) + '\n')
with (status_out / 'open-cases-20261206.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['school', 'stage', 'pi', 'kind', 'finding', 'measured_at_utc'])
    writer.writeheader()
    for row in status['rows']:
        for finding in row['open_findings']:
            text = finding['finding']
            kind = 'missing_anchor' if ': no DBLP id' in text else 'zero_yield' if ': anchors yield 0 papers' in text else 'identity_audit' if 'identity audit' in text else 'other'
            pi = text.split(': no DBLP id')[0] if kind == 'missing_anchor' else text.split(': anchors yield 0 papers')[0] if kind == 'zero_yield' else ''
            writer.writerow(dict(school=row['school'], stage=finding['stage'], pi=pi, kind=kind, finding=text, measured_at_utc=row['measured_at_utc']))
easy_readme = re.sub(r'^\*\*Stages 0–5:.*$', '**Stages 0–5: 31/40 original schools pass every gate.** All 40 pass gates 0–4. UCSD is newly delivered; exact outstanding cases are in [NEXT-WINS.md](NEXT-WINS.md).', (d / 'README.md').read_text(), count=1, flags=re.M)
easy_readme += '\nThe UCSD-only refresh is bound in `UCSD-STAGE5-REFRESH-EVIDENCE-20261207.json`. Its December 6 measurement replaces only UCSD; all other scientific and code-discovery observations and the 21-school onboarding source are preserved with their earlier times.\n'
(out / 'README.md').write_text(easy_readme)
next_lines = ['# Next open school batches — December 6, 2026', '',
              '31/40 original schools pass every gate through stage 5. All 40 pass stages 0–4.', '',
              '| School | Stage | Open items |', '| --- | --- | --- |']
next_lines += [f'| {labels[school]} | 5: Publication identities and zero yield | {count:,} |' for count, school in opened]
next_lines += ['', 'These counts retain each school’s recorded canonical observation time; only UCSD was newly remeasured in this update. Findings can repeat a PI. Exact observations remain in [snapshot-ranked.json](snapshot-ranked.json). Private candidates receive no completion credit.']
(out / 'NEXT-WINS.md').write_text('\n'.join(next_lines) + '\n')
receipt = dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), canonical_through_stage_5=31,
               all_40_through_stage_4=True, newly_measured_schools=['ucsd'], measurement=run,
               canonical_gates={'path': str(canonical_path), 'sha256': sha(canonical_path)},
               delivery={'path': str(q / 'promotion-ucsd-final-1207/applied.json'), 'sha256': sha(q / 'promotion-ucsd-final-1207/applied.json')},
               protected_source_hashes=protected, other_39_scientific_observations_exactly_preserved=True,
               other_60_paper_code_observations_exactly_preserved=True,
               onboarding_scientific_observations_exactly_preserved=True, onboarding_source_storage_relocation={'path': str(relocation_path), 'sha256': sha(relocation_path)}, other20_onboarding_rows_exactly_preserved=True, onboarding_rows=21,
               measurement_policy='Only UCSD remeasured; derived rankings recomputed uniformly. Earlier row measurement times, source pins and code-discovery observations retained.',
               helper={'path': str(Path(__file__)), 'sha256': sha(Path(__file__))})
dump(out / 'UCSD-STAGE5-REFRESH-EVIDENCE-20261207.json', receipt)
assert all(sha(d / name) == digest for name, digest in protected.items()), 'concurrent source edit'
for name in ('onboarding-snapshot.json', 'snapshot.json', 'snapshot-ranked.json', 'table.csv', 'table.txt', 'table.md', 'validation.json', 'README.md', 'NEXT-WINS.md', 'UCSD-STAGE5-REFRESH-EVIDENCE-20261207.json'):
    shutil.copy2(out / name, d / name)
for name in ('status.json', 'status.csv', 'README.md', 'open-cases-20261206.csv'):
    shutil.copy2(status_out / name, r / name)
print('Protected UCSD-only refresh prepared: 31/40, other39 and onboarding source preserved.')
