"""Preserve the prior native frame before finishing missing primary searches."""
import datetime
import hashlib
import json
from pathlib import Path
import shutil

import atlas_paths as P

root = P.SCRATCH / 'ucla-technion-papers-20261208'
source = root / 'final-frames' / 'technion'
target = root / 'before-primary-completion-frames' / 'technion'
assert source.exists() and not target.exists()
assert json.loads((root / 'final/technion-validation.json').read_text())['violations'] == 0
assert json.loads((root / 'final/technion-conservation.json').read_text())['unexplained_original_link_losses'] == 0
original_manifest = (source / 'MANIFEST.json').read_bytes()
target.parent.mkdir(parents=True, exist_ok=True)
source.rename(target)
(target / 'MANIFEST.original.json').write_bytes(original_manifest)
manifest = json.loads(original_manifest)
for row in manifest['files']:
    row['frozen'] = str(target / Path(row['frozen']).relative_to(source))
    assert hashlib.sha256(Path(row['frozen']).read_bytes()).hexdigest() == row['sha256']
manifest['relocation'] = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                              original_manifest_sha256=hashlib.sha256(original_manifest).hexdigest(),
                              reason='Retain the earlier native frame while finishing all remaining primary-site searches')
(target / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
audit = root / 'before-primary-completion-audit'
audit.mkdir(exist_ok=True)
for path in (root / 'final').glob('technion-*'):
    shutil.copy2(path, audit / path.name)
discovery = P.data('labpage-audit-discovery.jsonl', 'technion')
if discovery.exists():
    shutil.copy2(discovery, root / 'technion-discovery-before-completion.jsonl')
print(json.dumps(dict(status='prior frame retained', manifest=str(target / 'MANIFEST.json'))))
