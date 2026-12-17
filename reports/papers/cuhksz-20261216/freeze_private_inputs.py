"""Freeze original The Chinese University of Hong Kong, Shenzhen inputs and reify an isolated, coherently copied overlay."""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

import atlas_paths as P
import overlay_root


def main():
    run = Path(os.environ['CUHKSZ_RUN_DIR'])
    private = run / 'private'
    if P.overlay_main() is not None:
        raise RuntimeError('Source snapshots must be read from canonical data slots')
    originals = run / 'initial-native-pis.json'
    if not originals.exists():
        originals.write_bytes(P.data('pis.json', 'cuhksz').read_bytes())
    frozen = []
    layout = P.data_layout()
    directories = [overlay_root.out_part(private, 'cuhksz', kind, layout) for kind in ['reviewed', 'reports']]
    directories.append(private / P.data('census-overrides.json').parent.relative_to(P.CODE))
    for directory in directories:
        for target in directory.rglob('*'):
            if target.is_file() and target.is_symlink():
                original = target.resolve()
                raw = original.read_bytes()
                target.unlink()
                target.write_bytes(raw)
                frozen.append(dict(path=str(target), source=str(original), sha256=hashlib.sha256(raw).hexdigest()))
    (run / 'private-reviewed-copies.json').write_text(json.dumps(frozen, indent=1) + '\n')
    snapshots = []
    for source_dir, target_dir in [
        (P.school_part('cuhksz', 'raw'), overlay_root.out_part(private, 'cuhksz', 'raw', layout)),
        (P.school_part('cuhksz', 'listings-raw'), overlay_root.out_part(private, 'cuhksz', 'listings', layout) / 'raw'),
    ]:
        for original in source_dir.glob('*.sqlite'):
            target = target_dir / original.name
            target_dir.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + '.coherent-snapshot')
            if temporary.exists():
                raise RuntimeError('An unfinished SQLite snapshot requires inspection: ' + str(temporary))
            with sqlite3.connect(original.resolve().as_uri() + '?mode=ro', uri=True) as source:
                with sqlite3.connect(temporary) as dest:
                    source.backup(dest, pages=4096)
            # No private writer exists during preparation. Discard any copied foreign WAL sidecars.
            for suffix in ('-wal', '-shm', '-journal'):
                sidecar = target.with_name(target.name + suffix)
                if sidecar.is_symlink() or sidecar.exists():
                    sidecar.unlink()
            temporary.replace(target)
            snapshots.append(dict(source=str(original), target=str(target), bytes=target.stat().st_size,
                                  sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    (run / 'sqlite-snapshots.json').write_text(json.dumps(snapshots, indent=1) + '\n')
    print(json.dumps(dict(original_native_groups=len(json.loads(originals.read_text())), frozen_review_files=len(frozen), sqlite_snapshots=len(snapshots))))


if __name__ == '__main__':
    main()
