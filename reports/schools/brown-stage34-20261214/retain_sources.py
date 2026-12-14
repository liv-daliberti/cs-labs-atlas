"""Append accepted original responses to Brown's canonical cache, without replacing existing sources."""
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P


def main():
    assert P.overlay_main() is None
    report = Path(__file__).resolve().parent
    root = P.SCRATCH / 'brown-s34-20261214'
    meta = json.loads((root / 'private' / '.overlay.json').read_text())
    assert meta['school'] == 'brown'
    source_db = Path(json.loads((root / 'reviewed-preimage.json').read_text())['private_path'])
    # The private DB's exact path is recorded by the producer; use the overlay's school-data directory via atlas_paths in a child receipt.
    source_db = Path((root / 'private-source-db.txt').read_text().strip())
    target_db = P.data('school-captures.sqlite', 'brown')
    src = sqlite3.connect(source_db.as_uri() + '?mode=ro', uri=True)
    dest = sqlite3.connect(target_db)
    backup = root / 'canonical-captures-before-retention.sqlite'
    assert not backup.exists()
    with sqlite3.connect(backup) as copy:
        dest.backup(copy)
    receipts = []
    specs = json.loads((report / 'appointment-decisions.json').read_text())
    for spec in specs:
        if spec.get('method') == 'POST':
            create = src.execute("select sql from sqlite_master where type='table' and name='stage4_http_sources'").fetchone()[0]
            dest.execute(create.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ', 1))
            row = src.execute('select * from stage4_http_sources where method=? and url=? and request_sha256=? and sha256=?',
                              ('POST', spec['url'], spec['request_sha256'], spec['sha256'])).fetchone()
            assert row and row[4] == 200 and hashlib.sha256(zlib.decompress(row[8])).hexdigest() == spec['sha256']
            old = dest.execute('select sha256 from stage4_http_sources where method=? and url=? and request_sha256=?', ('POST', spec['url'], spec['request_sha256'])).fetchone()
            assert old is None or old[0] == spec['sha256']
            dest.execute('insert or ignore into stage4_http_sources values (?,?,?,?,?,?,?,?,?)', row)
        else:
            row = src.execute('select * from live where url=? and sha256=? and status=200', (spec['url'], spec['sha256'])).fetchone()
            assert row and hashlib.sha256(zlib.decompress(row[5])).hexdigest() == spec['sha256']
            old = dest.execute('select sha256 from live where url=?', (spec['url'],)).fetchone()
            assert old is None or old[0] == spec['sha256'], 'Canonical source changed; never overwrite it'
            dest.execute('insert or ignore into live values (?,?,?,?,?,?,?)', row)
        receipts.append(dict(name=spec['name'], url=spec['url'], sha256=spec['sha256'], already_present=old is not None))
    dest.commit()
    (root / 'source-retention-receipt.json').write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(verified=len(receipts), appended=sum(not x['already_present'] for x in receipts))))


if __name__ == '__main__':
    main()
