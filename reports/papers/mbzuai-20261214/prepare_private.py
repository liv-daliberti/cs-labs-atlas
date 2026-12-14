"""Freeze the original lab frame and detach trial reviewed inputs from symlinks."""
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

out = Path(os.environ['MBZUAI_REPORT'])
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
reviewed = P.school_part('mbzuai', 'reviewed')
assert reviewed.resolve().is_relative_to(private)
for path in reviewed.rglob('*'):
    if path.is_symlink() and path.is_file():
        raw = path.read_bytes()
        path.unlink()
        path.write_bytes(raw)
manifest = {}
for name in ['pis.json', 'census-faculty.json', 'lab_papers.jsonl.gz', 'students.json']:
    src = P.data(name, 'mbzuai')
    dst = out / ('before-' + name)
    if not dst.exists():
        shutil.copy2(src, dst)
    manifest[name] = dict(path=str(src), sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
(out / 'baseline.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(dict(private=str(private), reviewed=str(reviewed), baseline=manifest)), flush=True)
