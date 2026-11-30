"""Re-split finished rewrite shards into a new shard count (owner 2026-11-30: the 40-school rewrite runs on more GPUs than the 9-school one did).

  reshard.py --style polish --of 6     EMB/allai/shards/<style>_*of<old>.sqlite -> <style>_<i>of6.sqlite (rows by rewrite.shard_of(paper_id, 6)),
                                       the old files moved to shards/seed-<old>/ so `rewrite.py merge` never reads a row twice.
rewrite.py run skips the papers already in its own shard file, so after this a run with --of 6 rewrites only the papers no shard holds yet.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'embeddings'))
sys.path.insert(0, str(HERE))
import rewrite as RW  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--style', default='polish')
    ap.add_argument('--of', type=int, required=True)
    a = ap.parse_args()
    d = RW.ALLAI / 'shards'
    old = [f for f in sorted(d.glob(f'{a.style}_*of*.sqlite')) if not f.name.endswith(f'of{a.of}.sqlite')]
    if not old:
        print('nothing to re-split'); return
    dbs = {i: RW.shard_db(a.style, i, a.of) for i in range(a.of)}
    n = 0
    for f in old:
        s = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        meta = list(s.execute('select key, value from meta'))
        for row in s.execute('select * from rw'):
            dbs[RW.shard_of(row[0], a.of)].execute('insert or replace into rw values (?,?,?,?,?,?,?,?,?,?,?)', row); n += 1
        for db in dbs.values():
            db.executemany('insert or ignore into meta values (?,?)', meta)
        s.close()
    for db in dbs.values():
        db.commit(); db.close()
    seed = d / f'seed-{len(old)}'
    seed.mkdir(exist_ok=True)
    for f in old:
        f.replace(seed / f.name)
    print(f'{n} rows from {len(old)} files into {a.of} shards; old files in {seed}')


if __name__ == '__main__':
    main()
