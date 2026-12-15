"""Detach reviewed inputs and preserve the Brown package before recovery."""
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

out = Path(os.environ['BROWN_REPORT'])
private = Path(os.environ['BROWN_PRIVATE_ROOT']).resolve()
reviewed = P.school_part('brown', 'reviewed')
assert reviewed.resolve().is_relative_to(private)
for path in reviewed.iterdir():
    if path.is_symlink():
        raw = path.read_bytes()
        path.unlink()
        path.write_bytes(raw)
entries = {}
for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'census-faculty.json']:
    path = P.data(name, 'brown')
    entries[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    target = out / ('before-' + name)
    if not target.exists():
        shutil.copy2(path, target)
if not (out / 'baseline.json').exists():
    (out / 'baseline.json').write_text(json.dumps(entries, indent=2) + '\n')
print('Private Brown inputs detached; original package retained.', flush=True)
