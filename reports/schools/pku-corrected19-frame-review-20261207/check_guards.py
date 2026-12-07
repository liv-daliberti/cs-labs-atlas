"""Read-only current canonical/source boundary checks with producer snapshot charter verification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

r = Path('/n/fs/resemble/homogenizing-science/scratch/stage5-pku-corrected19-independent-20261207')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = json.loads((r / 'draw-receipt.json').read_text())
rows = []
for name, before in a['canonical_inputs'].items():
    p = Path(name)
    if name.startswith('/tmp/atlas-code-') and name.endswith('/schools/pku.toml') and not p.exists():
        body = subprocess.check_output(['git', 'show', a['source_commit'] + ':schools/pku.toml'])
        after = dict(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        method = 'Removed producer-only code snapshot charter verified against exact pinned git object'
    elif not p.exists():
        after = None
        method = 'absent'
    elif before and before.get('kind') == 'directory':
        after = dict(kind='directory', modified_ns=p.stat().st_mtime_ns)
        method = 'directory mtime'
    elif before and 'modified_ns' in before:
        after = dict(bytes=p.stat().st_size, modified_ns=p.stat().st_mtime_ns)
        method = 'large source stat guard'
    else:
        after = dict(bytes=p.stat().st_size, sha256=sha(p))
        method = 'complete file hash'
    rows.append(dict(path=name, before=before, after=after, unchanged=before == after, method=method))
changed = [e for e in rows if not e['unchanged']]
assert not changed, changed
worker = Path(a['private_overlay'])
source_checks = {name: dict(expected=h, actual=sha(worker / name)) for name, h in a['source_files'].items()}
assert all(x['expected'] == x['actual'] for x in source_checks.values())
spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)
spec = importlib.util.spec_from_file_location('pi_coverage', Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_coverage.py')
coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage)
reasons = json.loads((r / 'overlay/hierarchy/pku/reviewed/lab-coverage-reasons.json').read_text())
recognized = {name: coverage.reason_ok(SimpleNamespace(reasons=reasons), name, ('papers',)) for name in ['陈立军', '迟惠生', '杨芙清']}
assert all(recognized.values())
result = dict(source_commit=a['source_commit'], canonical_guards=rows, canonical_guard_count=len(rows),
              all_canonical_unchanged=True, worker_frame_source_checks=source_checks,
              all_worker_scientific_inputs_unchanged=True, actual_stock_papers_reason_recognition=recognized,
              scientific_and_canonical_writes=[])
(r / 'canonical-and-source-postguard.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('All146 canonical guards and21 current worker-frame hashes unchanged; actual stock recognizes all3 bounded papers reasons.')
