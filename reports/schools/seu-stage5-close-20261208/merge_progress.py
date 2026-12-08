"""Replace only the freshly measured SEU raw row in the latest progress snapshot."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P

measurement = Path(sys.argv[1])
job = measurement.parent.name.removeprefix('progress-measurement-')
status = subprocess.check_output(['sacct', '-n', '-P', '-j', job, '--format=JobIDRaw,State,ExitCode'], text=True)
assert [line.split('|')[1:3] for line in status.splitlines() if line.split('|')[0] == job] == [['COMPLETED', '0:0']]
measured = json.loads(measurement.read_text())
assert [r['school'] for r in measured['rows']] == ['seu']
row = measured['rows'][0]
assert row['pis'] == 202 and row['pis_with_papers'] == 176 and row['pi_paper_rows'] == 7342
assert not row['inputs_changed_during_read']
assert all(row['gates'][str(i)]['gate'] == 'pass' for i in range(6))
for name, signature in row['source_signatures'].items():
    path = Path(row['sources'][name])
    current = [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None
    assert signature == current, ('SEU measurement stale', name)
recipe = source / 'reports/schools/easy-wins-20261126'
snapshot_path = recipe / 'snapshot.json'
before = json.loads(snapshot_path.read_text())
assert len(before['rows']) == 40
previous = next(r for r in before['rows'] if r['school'] == 'seu')
old_other = {r['school']: r for r in before['rows'] if r['school'] != 'seu'}
website = json.loads((recipe / 'website-publication.json').read_text())
row['published'] = row['school'] in website['schools']
before['rows'] = [row if r['school'] == 'seu' else r for r in before['rows']]
before['generated_at_eastern'] = measured['generated_at_eastern']
before['main_commit'] = measured['main_commit']
before['refresh_scope'] = dict(remeasured_schools=['seu'], other_school_measurements_retained=True,
    measurement_source=str(measurement), prior_snapshot_sha256=hashlib.sha256(snapshot_path.read_bytes()).hexdigest())
destination = P.SCRATCH / 'seu-stage5-close-20261208/progress-merge'
destination.mkdir()
(destination / 'snapshot.json').write_text(json.dumps(before, ensure_ascii=False, indent=2) + '\n')
onboarding_sha = hashlib.sha256((recipe / 'onboarding-snapshot.json').read_bytes()).hexdigest()
shutil.copy2(recipe / 'onboarding-snapshot.json', destination / 'onboarding-snapshot.json')
os.environ['ATLAS_PROGRESS_OUT_DIR'] = str(destination)
runpy.run_path(str(recipe / 'render.py'), run_name='__main__')
after = json.loads((destination / 'snapshot.json').read_text())
assert old_other == {r['school']: r for r in after['rows'] if r['school'] != 'seu'}
assert hashlib.sha256((recipe / 'onboarding-snapshot.json').read_bytes()).hexdigest() == onboarding_sha
validation = json.loads((destination / 'validation.json').read_text())
assert validation['tracked_rows'] == 61 and validation['newly_measured_schools'] == ['seu']
outputs = ['snapshot.json', 'snapshot-ranked.json', 'table.md', 'table.csv', 'table.txt', 'validation.json']
for name in outputs:
    shutil.copy2(destination / name, recipe / name)
receipt = dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), school='seu', job=job,
    state='COMPLETED', exit_code='0:0', measurement_source=str(measurement),
    measurement_sha256=hashlib.sha256(measurement.read_bytes()).hexdigest(),
    other_39_raw_rows_unchanged=True, onboarding_source_unchanged=True, tracked_rows=61,
    website_publication_unchanged=True,
    before={k: previous[k] for k in ('pis', 'pis_with_papers', 'paper_percent', 'pi_paper_rows')},
    after={k: row[k] for k in ('pis', 'pis_with_papers', 'paper_percent', 'pi_paper_rows')},
    before_stage5=previous['gates']['5']['gate'],
    after_gates={k: g['gate'] for k, g in row['gates'].items()})
(source / 'reports/schools/seu-stage5-close-20261208/checks/progress-refresh.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('SEU_ROW_ONLY_MERGED', receipt, flush=True)
