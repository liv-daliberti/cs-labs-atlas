"""H1: the 2005-2015 extension of the field-300 corpus (same institution set, same filters as field300_corpus.py, only the year window differs).

  h1_corpus.py chunk I | merge       (array of 95 chunks of 20 manifest parts, same split as field300)
Output: studies/homogenization/work/h1-dlwave-20261201/corpus_early/{chunks,year=YYYY.parquet}. Streams the public OpenAlex bulk snapshot (no API credits).
"""
import argparse
import json
import os
import re
import time
from pathlib import Path

import field300_common as F
import field300_corpus as FC

F.FIRST, F.LAST = 2005, 2015
YEAR_ANY = re.compile(rb'"publication_year":(\d{4})')
ID_RX = re.compile(rb'"id":"https://openalex.org/W(\d+)"')
OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201/corpus_early')


def stream_part(url, idtab, cs_venues, tokens, yrs):
    """As FC.stream_part, and every work's (id, year) goes to yrs (the reference-age table; no other field is read for works outside 2005-2015)."""
    rows, stat, sidecar = [], dict(lines=0, year=0, hit=0, type=0, inst=0, cs=0, cs_any=0, ok=0), {}
    for line in FC.OA.stream_lines(url):
        stat['lines'] += 1
        if not line:
            continue
        my = YEAR_ANY.search(line)
        if not my:
            continue
        y = int(my.group(1))
        mi = ID_RX.search(line, 0, 200)
        if mi:
            yrs.append((int(mi.group(1)), y))
        if not (2005 <= y <= 2015):
            continue
        stat['year'] += 1
        if not ({t.decode() for t in FC.OA.TOKEN.findall(line)} & tokens):
            continue
        stat['hit'] += 1
        w = json.loads(line)
        r, why = FC.row_of(w, idtab, cs_venues)
        stat[why] += 1
        if r:
            rows.append(r)
        elif why in ('cs', 'cs_any'):
            k = (w['publication_year'], why)
            sidecar[k] = sidecar.get(k, 0) + 1
    return rows, stat, sidecar


def cmd_chunk(i):
    import pandas as pd
    roster = F.load_roster()
    idtab, tokens, cs_v = FC.id_table(roster), set(FC.id_table(roster)), FC.venues()
    todo = FC.chunks(FC.parts_of(), FC.PER_CHUNK)[i]
    out = OUT / 'chunks'
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f'chunk-{i:03d}.parquet'
    if dest.exists() and (out / f'wy-{i:03d}.npz').exists():
        print(json.dumps(dict(chunk=i, skipped='done')), flush=True)
        return
    rows, tot, side, t0, yrs = [], {}, {}, time.time(), []
    for n, (url, size, _) in enumerate(todo):
        for attempt in range(4):
            try:
                r, st, sd = stream_part(url, idtab, cs_v, tokens, yrs)
                break
            except Exception as e:  # noqa: BLE001
                print(json.dumps(dict(part_retry=url, attempt=attempt, error=str(e)[:120])), flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += r
        for k, v in st.items():
            tot[k] = tot.get(k, 0) + v
        for k, v in sd.items():
            side[k] = side.get(k, 0) + v
        print(json.dumps(dict(chunk=i, part=n + 1, of=len(todo), kept=len(rows), seconds=int(time.time() - t0), **st)), flush=True)
    import numpy as np
    ya = np.array(yrs, dtype=np.int64).reshape(-1, 2)
    yd = out / f'wy-{i:03d}.npz'
    np.savez_compressed(yd.with_name('.tmp-' + yd.name + '.npz'), w=ya[:, 0], y=ya[:, 1].astype(np.int16))
    yd.with_name('.tmp-' + yd.name + '.npz').replace(yd)
    df = pd.DataFrame(rows)
    tmp = dest.with_name('.tmp-' + dest.name)
    df.to_parquet(tmp, index=False)
    tmp.replace(dest)
    pd.DataFrame([dict(year=k[0], reason=k[1], n=v) for k, v in sorted(side.items())], columns=['year', 'reason', 'n']).to_parquet(out / f'side-{i:03d}.parquet', index=False)
    print(json.dumps(dict(chunk=i, finished=str(dest), rows=len(df), **tot)), flush=True)


def cmd_merge():
    import pandas as pd
    n = len(FC.chunks(FC.parts_of(), FC.PER_CHUNK))
    d = OUT / 'chunks'
    miss = [i for i in range(n) if not (d / f'chunk-{i:03d}.parquet').exists()]
    if miss:
        raise SystemExit(f'chunks missing: {miss}')
    frames = [pd.read_parquet(d / f'chunk-{i:03d}.parquet') for i in range(n)]
    df = pd.concat([f for f in frames if len(f.columns)], ignore_index=True)
    df = df.drop_duplicates('work', keep='last').sort_values('work').reset_index(drop=True)
    for y, g in df.groupby('year'):
        g.to_parquet(OUT / f'year={y}.parquet', index=False, compression='zstd')
    side = pd.concat([pd.read_parquet(d / f'side-{i:03d}.parquet') for i in range(n)], ignore_index=True).groupby(['year', 'reason'], as_index=False)['n'].sum()
    side.to_parquet(OUT / 'side_counts.parquet', index=False)
    df['has_abs'] = df['abstract'].str.split().str.len().fillna(0) >= 50
    print(df.groupby('year').agg(papers=('work', 'size'), abs50=('has_abs', 'sum'), refs=('n_refs', lambda x: int((x > 0).sum()))).to_string())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['chunk', 'merge'])
    ap.add_argument('i', nargs='*', type=int)
    a = ap.parse_args()
    if a.cmd == 'chunk':
        cmd_chunk(a.i[0] if a.i else int(os.environ['SLURM_ARRAY_TASK_ID']))
    else:
        cmd_merge()
