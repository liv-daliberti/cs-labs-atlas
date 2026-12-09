"""Persist snapshot controls that would otherwise link to an expired job dir."""
import argparse
import json
from pathlib import Path
import shutil

import atlas_paths as P
import overlay_root


def repair(school, snapshot, worktree):
    campaign = 'nanjing-papers-under20-20261209' if school == 'nju' else 'madison-usc-nanjing-20261209'
    root = P.SCRATCH / campaign
    private = root / f'private-{school}'
    changes = []
    for name in (*overlay_root.CODE_DIRS, 'schemas'):
        target = private / name
        if not target.is_symlink():
            continue
        old = str(target.readlink())
        target.unlink()
        if name in ('docs', 'schemas'):
            shutil.copytree(snapshot / name, target)
            replacement = 'materialized snapshot controls'
        else:
            target.symlink_to(worktree / name, target_is_directory=True)
            replacement = str(worktree / name)
        changes.append(dict(path=str(target), previous_link=old, replacement=replacement))
    assert (private / 'docs' / 'RULES.md').is_file()
    metadata_path = private / '.overlay.json'
    metadata = json.loads(metadata_path.read_text())
    metadata['worktree'] = str(worktree)
    metadata_path.write_text(json.dumps(metadata, indent=2) + '\n')
    (root / f'{school}-persistent-controls.json').write_text(json.dumps(dict(
        school=school, why='The initial overlay linked code/control dirs into the temporary preparation snapshot. '
        'That snapshot expired before the native job; rules provenance correctly failed validation. '
        'Persist controls and pin tool imports per subsequent job. Initial diagnostics remain retained.', changes=changes), indent=2) + '\n')
    print(json.dumps(dict(school=school, repaired_links=len(changes))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=('uwmadison', 'usc', 'nju'))
    parser.add_argument('--snapshot', required=True, type=Path)
    parser.add_argument('--worktree', required=True, type=Path)
    args = parser.parse_args()
    repair(args.school, args.snapshot, args.worktree)
