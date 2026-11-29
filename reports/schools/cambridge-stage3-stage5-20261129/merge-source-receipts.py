"""Append exact finite-fetch receipts to the Cambridge cache with a SQLite backup."""
import argparse
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

import atlas_paths as P

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--canonical', action='store_true')
parser.add_argument('--batch', choices=['fetch-05', 'fetch-06'], default='fetch-05')
a = parser.parse_args()
base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
source = base / 'web-prep' / a.batch / 'captures-cambridge.sqlite'
target = P.data('labpage-audit-captures.sqlite', 'cambridge')
assert (P.overlay_main() is None) == a.canonical
if not a.canonical:
    assert target.resolve().is_relative_to(P.CODE.resolve()) and not target.is_symlink()
label = 'canonical' if a.canonical else 'private'
backup = base / ('before-' + a.batch + '-' + label + '.sqlite')
receipt = base / (a.batch + '-' + label + '-integration.json')
assert not backup.exists() and not receipt.exists()
with sqlite3.connect(target.resolve().as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(backup) as saved:
    original.backup(saved)
loader = importlib.util.spec_from_file_location('source_importer', Path(__file__).parent.parent / 'purdue-vt-stage3-20261129/import-source-captures.py')
module = importlib.util.module_from_spec(loader)
loader.loader.exec_module(module)
count = module.merge(source, target)
receipt.write_text(json.dumps(dict(source=str(source), source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    target=str(target), backup=str(backup), appended=count, kind=label), indent=2) + '\n')
print(receipt, count)
