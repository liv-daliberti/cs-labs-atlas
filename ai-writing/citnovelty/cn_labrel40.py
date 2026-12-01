"""Inputs of the citation-novelty study (Experiment A) for the 40-school lab-relative build (owner 2026-12-01: re-run the older citation measures on the 40).

  cn_labrel40.py build  -> $CN_DATA/universe.sqlite (papers, lab_papers) + $CN_DATA/oa_extra.sqlite (works: id, year, n_refs, refs zlib)

The paper set is entropy32's papers_latest (the labrel frame); reference lists are labrel's snapshot pull (labrel/refs/refs-*.parquet, OpenAlex
referenced_works). Then the usual stages run unchanged with
  CN_UNIVERSE_DB=$CN_DATA/universe.sqlite CN_OA_EXTRA=$CN_DATA/oa_extra.sqlite CN_DATA=<dir> CN_PREP_TAG=-labrel40  cn_run.sh stream | measures
and the fits use labrel's design (labrel/ladder.py novelty): lab + year FE, topic FE, 2019-2022 check, per +10 points of AI share.
"""
import argparse
import json
import sqlite3
import sys
import zlib
from pathlib import Path

import pandas as pd

import cn_common as C

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'labrel'))
import labrel as LR  # noqa: E402


def cmd_build(a):
    C.DATA.mkdir(parents=True, exist_ok=True)
    lat = pd.read_parquet(LR.E32 / 'papers_latest.parquet', columns=['paper_id', 'oa', 'year', 'title', 'doi', 'home_school', 'labs'])
    lat = lat[lat['year'].between(LR.FIRST, LR.LAST)].drop_duplicates('paper_id')
    uni = Path(str(C.UNIVERSE_DB) + '.part'); uni.unlink(missing_ok=True)
    db = sqlite3.connect(uni)
    db.execute('create table papers (paper_id text primary key, oa text, doi text, title text, year int, home_school text)')
    db.execute('create table lab_papers (paper_id text, school text, lab_id text, year int)')
    db.executemany('insert into papers values (?,?,?,?,?,?)', lat[['paper_id', 'oa', 'doi', 'title', 'year', 'home_school']].astype(object).where(lat.notna(), None).itertuples(index=False, name=None))
    rows = []
    for p, y, labs in zip(lat['paper_id'], lat['year'], lat['labs']):
        for lab in json.loads(labs or '[]'):
            rows.append((p, lab.split('::', 1)[0], lab, int(y)))
    db.executemany('insert into lab_papers values (?,?,?,?)', rows)
    db.commit(); db.close(); uni.replace(C.UNIVERSE_DB)
    yr = {o: int(y) for o, y in zip(lat['oa'], lat['year']) if isinstance(o, str) and o.startswith('W')}
    refs = pd.concat([pd.read_parquet(f) for f in sorted((LR.OUT / 'refs').glob('refs-*.parquet'))]).drop_duplicates('w')
    ex = Path(str(C.OA_EXTRA) + '.part'); ex.unlink(missing_ok=True)
    db = sqlite3.connect(ex)
    db.execute('create table works (id text primary key, year int, n_refs int, refs blob)')
    n = 0
    for w, r in zip(refs['w'], refs['refs']):
        y = yr.get(f'W{w}')
        if y is None:
            continue
        r = [] if r is None else [int(x) for x in r]
        db.execute('insert into works values (?,?,?,?)', (f'W{w}', y, len(r), zlib.compress(','.join(map(str, r)).encode()) if r else None))
        n += 1
    db.commit(); db.close(); ex.replace(C.OA_EXTRA)
    C.log(universe=str(C.UNIVERSE_DB), papers=len(lat), lab_rows=len(rows), works=n, works_with_5_refs=int((refs['refs'].map(lambda r: 0 if r is None else len(r)) >= 5).sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build'])
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
