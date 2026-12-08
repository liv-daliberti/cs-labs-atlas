"""Install only validated five-work additive outputs with guarded preimages."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil

import atlas_paths as P

B = P.SCRATCH / 'ntu-target40-20261208'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


plan = read(B / 'materialization-final-five.json')
proof = read(B / 'integration-validation.json')
assert proof['canonical']['after_empty'] == 39 and proof['canonical']['schemas_passed'] == 6
assert sha(P.data('identity-bindings-school.json', 'ntu')) == plan['reviewed_sha256'], 'land reviewed inputs first'
refs = read(B / 'canonical-preimages.json')
destinations = {name: P.data(name, 'ntu') for name in refs}
for name, destination in destinations.items():
    assert str(destination) == refs[name]['canonical_path']
    assert sha(destination) == refs[name]['sha256'], ('changed canonical preimage', name)
raw = P.data('pi-works.sqlite', 'ntu')
assert sha(raw) == plan['raw_preimage']['sha256']
source_raw = Path(plan['proposed_raw']['path'])
assert sha(source_raw) == plan['proposed_raw']['sha256']
stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup = B / ('canonical-backup-' + stamp)
backup.mkdir()
for name, path in destinations.items():
    shutil.copy2(path, backup / name)
shutil.copy2(raw, backup / raw.name)
staged = []
for name, destination in destinations.items():
    source = B / 'canonical-five' / name
    assert sha(source) == proof['canonical']['outputs'][name]['sha256']
    temp = destination.with_name(destination.name + '.ntu-target40-' + stamp)
    shutil.copy2(source, temp)
    assert sha(temp) == sha(source)
    staged.append((temp, destination))
temp_raw = raw.with_name(raw.name + '.ntu-target40-' + stamp)
shutil.copy2(source_raw, temp_raw)
assert sha(temp_raw) == plan['proposed_raw']['sha256']
# Check all originals again after staging, before any replacement.
for name, destination in destinations.items():
    assert sha(destination) == refs[name]['sha256']
assert sha(raw) == plan['raw_preimage']['sha256']
os.replace(temp_raw, raw)
for temp, destination in staged:
    os.replace(temp, destination)
receipt = dict(installed_at_utc=stamp, backup=str(backup), canonical_empty=39,
               raw_sha256=sha(raw), outputs={name: sha(path) for name, path in destinations.items()},
               scope='Exactly five reviewed native witnesses; every prior paper row, membership and student row preserved.')
for path in [B / 'canonical-installation.json', P.ROOT / 'reports/papers/ntu-target40-20261208/canonical-installation.json']:
    path.write_text(json.dumps(receipt, indent=2) + '\n')
print('Installed five additive native witnesses; NTU canonical empty39; guarded backups retained.', flush=True)
