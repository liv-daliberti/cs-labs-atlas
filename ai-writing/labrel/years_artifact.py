"""S2 part B: the narrowing artifact made visible. E2 (labrel d_field: mean distance to the 10 nearest same-year papers sharing no lab with the paper, abstract space
specter2_proximity, 40 schools) by year under different candidate pools.

  years_artifact.py run --out NAME   -> OUT/artifact_<NAME>.json   (one array task per series; see SERIES)
  years_artifact.py merge            -> OUT/artifact.json

Series (all queries = every paper of the year that has an abstract vector unless said; mean over lab rows with weight 1/n_labs = paper-level mean):
  raw           full candidate pool of the year (what labrel/X6 publish)
  pool<N>       candidate pool = N random papers of the year (N = 2500, 5000, 10000, 17838 capped at the smallest year with vectors = 17,803); 3 draws each
  panel_q       fixed lab panel on the QUERY side only (labs with >= 1 abstract paper in EVERY year 2016-2025), pool fixed at the smallest year (17,803), 3 draws
  panel_pool    queries and pool both restricted to panel-lab papers, pool fixed at the smallest panel year, 3 draws
  null<i>       NULL: paper -> year labels shuffled (i = 0..4), full pool of the pseudo-year at its REAL size, so the year-size profile is kept and every real trend is destroyed
Neighbour rule as labrel.field_and_novelty: a candidate sharing any lab with the query is dropped (this includes the paper itself); exact when >= 10 valid among the 300 most
similar (else the paper has no value; the count is reported).
"""
import argparse
import json
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch

HERE = Path(__file__).resolve().parent
OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/years')
WORK = OUT / 'work'
YEARS = list(range(2016, 2026))
TOPC = 300
K = 10
SEED = 20261202


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def load():
    P = pd.read_parquet(WORK / 'paper40.parquet', columns=['k', 'year', 'labs', 'vec_row', 'n_labs'])
    P = P[P['vec_row'] >= 0].sort_values('vec_row').reset_index(drop=True)
    V = np.load(WORK / 'V40.npy', mmap_mode='r')
    assert len(P) == V.shape[0] and len(P) >= 240000, (len(P), V.shape)
    ls = P['labs'].map(json.loads)
    codes = {}
    for x in ls:
        for l in x:
            codes.setdefault(l, len(codes))
    L = max(len(x) for x in ls)
    pad = np.full((len(P), L), -1, np.int32)
    for i, x in enumerate(ls):
        pad[i, :len(x)] = [codes[l] for l in x]
    return P, np.asarray(V, np.float32), pad, codes


def knn_e2(V, pad, qrows, prows, k=K, block=1024):
    """per query row: mean distance to its k nearest valid pool papers (no shared lab); nan where fewer than k valid among the TOPC most similar."""
    Pt = torch.from_numpy(V[prows])
    Lp = torch.from_numpy(pad[prows].astype(np.int64))
    out = np.full(len(qrows), np.nan, np.float32)
    nc = min(TOPC, len(prows))
    for a in range(0, len(qrows), block):
        qi = qrows[a:a + block]
        sim = torch.from_numpy(V[qi]) @ Pt.T
        v, ix = sim.topk(nc, dim=1)
        pa = torch.from_numpy(pad[qi].astype(np.int64))[:, None, :, None]
        pb = Lp[ix][:, :, None, :]
        shared = ((pa == pb) & (pa >= 0)).flatten(2).any(2)
        v = torch.where(shared, torch.full_like(v, -9), v)
        v, _ = v.sort(dim=1, descending=True)
        nvalid = (v > -8).sum(1)
        d = (1 - v[:, :k]).mean(1)
        d[nvalid < k] = float('nan')
        out[a:a + block] = d.numpy()
    return out


def wmean(e, qrows, P, lab_ok=None):
    """paper-level weights = sum over the paper's lab rows of 1/n_labs (lab_ok: boolean per lab code -> only panel lab rows count, weight = share of the paper's labs in the panel)."""
    w = np.ones(len(qrows))
    ok = np.isfinite(e)
    return float(np.sum(w[ok] * e[ok]) / np.sum(w[ok])), int(ok.sum()), int((~ok).sum())


def series_run(name, P, V, pad, codes):
    yr = P['year'].to_numpy()
    rng = np.random.default_rng(SEED + zlib.crc32(name.encode()) % 1000)
    rows_by_year = {y: np.flatnonzero(yr == y) for y in YEARS}
    nmin = min(len(r) for r in rows_by_year.values())
    res = dict(name=name, years=YEARS, pool_sizes={y: len(r) for y, r in rows_by_year.items()}, nmin=nmin, draws={})
    lab_year = {}
    for y in YEARS:
        s = set(pad[rows_by_year[y]].ravel().tolist()) - {-1}
        lab_year[y] = s
    panel = set.intersection(*lab_year.values())
    res['panel_labs'] = len(panel)
    pm = np.zeros(max(codes.values()) + 2, bool)
    pm[list(panel)] = True
    in_panel = (pm[np.where(pad >= 0, pad, len(pm) - 1)] & (pad >= 0)).any(1)   # paper has >= 1 panel lab
    prow = {y: rows_by_year[y][in_panel[rows_by_year[y]]] for y in YEARS}
    res['panel_papers'] = {y: len(r) for y, r in prow.items()}
    if name == 'raw':
        specs = [(None, 1)]
    elif name.startswith('pool'):
        N = int(name[4:])
        specs = [(min(N, nmin), 3)]
    elif name == 'panel_q':
        specs = [(nmin, 3)]
    elif name == 'panel_pool':
        specs = [(min(len(r) for r in prow.values()), 3)]
    elif name.startswith('null'):
        specs = [(None, 1)]
    else:
        raise SystemExit(name)
    N, nd = specs[0]
    for d in range(nd):
        t0 = time.time()
        mean, cnt, miss = {}, {}, {}
        if name.startswith('null'):
            perm = np.random.default_rng(SEED + 7 + int(name[4:])).permutation(len(yr))
            pyr = yr[perm]       # pseudo-year of paper i = real year of paper perm[i]; sizes per pseudo-year equal the real sizes
        for y in YEARS:
            if name.startswith('null'):
                q = np.flatnonzero(pyr == y)
                p = q
            elif name == 'raw':
                q = p = rows_by_year[y]
            elif name == 'panel_q':
                q = prow[y]
                p = rng.choice(rows_by_year[y], N, replace=False)
            elif name == 'panel_pool':
                q = prow[y]
                p = rng.choice(prow[y], N, replace=False)
            else:
                q = rows_by_year[y]
                p = rng.choice(q, N, replace=False)
            e = knn_e2(V, pad, q, p)
            mean[y], cnt[y], miss[y] = wmean(e, q, P)
        res['draws'][d] = dict(mean=mean, n=cnt, missing=miss)
        log(series=name, draw=d, seconds=round(time.time() - t0), mean=mean)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'merge'])
    ap.add_argument('--out')
    a = ap.parse_args()
    torch.set_num_threads(16)
    if a.cmd == 'run':
        P, V, pad, codes = load()
        res = series_run(a.out, P, V, pad, codes)
        (OUT / f'artifact_{a.out}.json').write_text(json.dumps(res, indent=1))
    else:
        out = {}
        for f in sorted(OUT.glob('artifact_*.json')):
            if f.name == 'artifact.json':
                continue
            r = json.loads(f.read_text())
            out[r['name']] = r
        (OUT / 'artifact.json').write_text(json.dumps(out, indent=1))
        log(merged=list(out))


if __name__ == '__main__':
    main()
