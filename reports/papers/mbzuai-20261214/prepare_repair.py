"""Clone the frozen failed candidate without following links or sharing writers."""
import hashlib
import json
import os
import shutil
import sqlite3
from pathlib import Path

import atlas_paths as P

old = Path(os.environ['MBZUAI_ORIGINAL_PRIVATE_ROOT']).resolve()
new = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
assert old != new and P.CODE.resolve() == new
assert not new.exists(), 'Never overwrite a repair candidate.'


def copy_file(source, destination):
    if str(source).endswith('.sqlite'):
        with sqlite3.connect(Path(source).resolve().as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
            src.backup(dst)
    else:
        shutil.copy2(source, destination)
    return destination


shutil.copytree(old, new, symlinks=True, copy_function=copy_file,
                ignore=shutil.ignore_patterns('*.sqlite-wal', '*.sqlite-shm', '*.sqlite-journal'))
# Overlay placement has an absolute school-data/reviewed link. Rebase every
# internal absolute link before a writer could reach the old frozen candidate.
for path in new.rglob('*'):
    if path.is_symlink():
        target = Path(os.readlink(path))
        if target.is_absolute() and target.is_relative_to(old):
            path.unlink()
            path.symlink_to(new / target.relative_to(old))
# The ordinary overlay exposes main's full-text store read-only. This trial
# needs its own publisher-original directory; make that namespace local before
# any metadata install. Other store entries remain explicitly read-only links.
store = P.store('mbzuai')
assert store.is_symlink()
shared = store.resolve()
store.unlink()
store.mkdir()
if shared.exists():
    for source in shared.iterdir():
        if source.name == 'metadata':
            shutil.copytree(source, store / source.name, symlinks=True)
        else:
            (store / source.name).symlink_to(source)
(store / 'metadata').mkdir(exist_ok=True)
assert (store / 'metadata').resolve().is_relative_to(new)
out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
manifest = {}
for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json']:
    path = P.data(name, 'mbzuai')
    assert path.resolve().is_relative_to(new)
    manifest[name] = hashlib.sha256(path.read_bytes()).hexdigest()
(out / 'repair-baseline.json').write_text(json.dumps(dict(original_private=str(old), repair_private=str(new), unchanged_cloned_outputs=manifest), indent=2) + '\n')
print(json.dumps(dict(cloned=str(new), original_untouched=str(old))), flush=True)
