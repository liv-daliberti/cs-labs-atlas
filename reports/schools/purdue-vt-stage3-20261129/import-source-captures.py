"""Merge exact source receipts from this task's fetch cache into its private school cache."""
import argparse
import hashlib
import os
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P


def merge(source, target):
    src = sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)
    src.row_factory = sqlite3.Row
    dst = sqlite3.connect(target)
    count = 0
    for row in src.execute('select * from captures'):
        row = dict(row)
        if dst.execute('select 1 from captures where url=? and fetched_at=? and sha256 is ? and error is ? limit 1',
                       (row['url'], row['fetched_at'], row['sha256'], row['error'])).fetchone():
            continue
        if row.get('sha256') and row.get('content'):
            body = row['content']
            try:
                original = zlib.decompress(body)
            except zlib.error:
                original = body
            assert hashlib.sha256(original).hexdigest() == row['sha256'], (row['url'], row['fetched_at'], row['sha256'])
        row.pop('id')
        row['copied_from'] = str(source) + '#captures'
        keys = list(row)
        dst.execute('insert into captures (' + ','.join(keys) + ') values (' + ','.join('?' for _ in keys) + ')', [row[k] for k in keys])
        count += 1
    dst.commit()
    src.close()
    dst.close()
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['purdue', 'vt'])
    args = parser.parse_args()
    source = Path(os.environ['CS_WEBSITES_DIR']) / f'captures-{args.school}.sqlite'
    target = P.data('labpage-audit-captures.sqlite', args.school)
    assert 'purdue-vt-stage3-20261129' in str(target.resolve()), target
    print(args.school, 'merged', merge(source, target))
