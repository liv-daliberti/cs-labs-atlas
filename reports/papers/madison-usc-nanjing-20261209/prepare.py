"""Freeze canonical preimages and materialize isolated school source packages."""
import argparse
import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import atlas_paths as P
import overlay_root


def digest(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def prepare(school, worktree):
    campaign = 'nanjing-papers-under20-20261209' if school == 'nju' else 'madison-usc-nanjing-20261209'
    root = P.SCRATCH / campaign
    root.mkdir(parents=True, exist_ok=True)
    receipt = root / f'{school}-preparation.json'
    assert not receipt.exists(), 'A prepared overlay is preserved; do not recreate it from changing canonical inputs'
    baseline = root / 'baseline' / school
    baseline.mkdir(parents=True, exist_ok=True)
    originals = {}
    for name in ('pis.json', 'report.json', 'students.json', 'student_papers.jsonl.gz',
                 'lab_papers.jsonl.gz', 'census-faculty.json', 'collection.json.gz'):
        source = P.data(name, school)
        if source.exists():
            target = baseline / name
            assert not target.exists(), target
            shutil.copy2(source, target)
            originals[name] = dict(source=str(source), frozen=str(target), sha256=digest(target))
    private = root / f'private-{school}'
    assert not private.exists(), private
    overlay_root.build(school, private, worktree, private=True)
    metadata = json.loads((private / '.overlay.json').read_text())
    reviewed = {}
    for source_dir, target_dir in (
        (P.school_part(school, 'reviewed'), overlay_root.out_part(private, school, 'reviewed', metadata['layout'])),
        (P.data('census-overrides.json').parent, private / 'hierarchy' / 'reviewed'),
    ):
        assert target_dir.resolve().is_relative_to(private)
        for source in source_dir.iterdir():
            if source.is_file():
                target = target_dir / source.name
                if target.is_symlink():
                    target.unlink()
                shutil.copy2(source, target)
                reviewed[str(source)] = dict(frozen=str(target), sha256=digest(target))
    raw_source = P.school_part(school, 'raw')
    raw_target = overlay_root.out_part(private, school, 'raw', metadata['layout'])
    sqlite_sources = []
    for source in raw_source.glob('*.sqlite'):
        target = raw_target / source.name
        if target.is_symlink() or target.exists():
            target.unlink()
        with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as src, \
                closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
        sqlite_sources.append(dict(source=str(source), private=str(target), sha256=digest(target)))
    for row in originals.values():
        assert digest(Path(row['source'])) == row['sha256'], row['source']
    receipt.write_text(json.dumps(dict(school=school, private_root=str(private), canonical_preimages=originals,
                                       materialized_reviewed=reviewed, sqlite_backup_snapshots=sqlite_sources), indent=2) + '\n')
    print(json.dumps(dict(school=school, private_root=str(private), canonical_files=len(originals),
                          reviewed_files=len(reviewed), sqlite_snapshots=len(sqlite_sources))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=('uwmadison', 'usc', 'nju'))
    parser.add_argument('--worktree', required=True)
    args = parser.parse_args()
    prepare(args.school, Path(args.worktree))
