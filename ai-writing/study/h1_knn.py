"""H1 GPU step: per paper, the mean cosine distance to its k nearest same-year papers of OTHER institutions (E2 analogue; k = 1, 5, 10, 20), for each variant of the sample.

Vectors are centred on one fixed global mean and re-normalised (as labrel); 'raw' keeps uncentred cosine. A neighbour is excluded when it shares any cohort institution
(first 6 authorship institutions) with the paper. Variants (all fixed-size per year within the variant): main, half, quarter (density gradient), nodl / nollm (flagged papers removed,
then every year cut to the smallest remaining year), raw (uncentred cosine). One container per variant: work/h1-dlwave-20261201/knn/<variant>.npz, resumable by year.
usage: h1_knn.py [variants...]   (GPU; one A5000, h1_knn.slurm)
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
KS = (1, 5, 10, 20)
TOPC = 400


def variant_rows(S, name):
    """Row indices (into S) of the variant, in S order. Every year is thinned to the same size by evenly spaced positions in the institution-sorted order."""
    yr = S['year'].to_numpy()
    keep = np.ones(len(S), bool)
    if name == 'nodl':
        keep = ~S['dl'].to_numpy(bool)
    elif name == 'nollm':
        keep = ~S['llm'].to_numpy(bool)
    years = np.unique(yr)
    rows = {y: np.flatnonzero(keep & (yr == y)) for y in years}
    n = min(len(r) for r in rows.values())
    if name == 'half':
        n //= 2
    elif name == 'quarter':
        n //= 4
    out = []
    for y in years:
        r = rows[y]
        out.append(r[np.floor(np.linspace(0, len(r) - 1e-9, n)).astype(int)] if len(r) > n else r)
    return np.concatenate(out), n


def knn_year(X, P, dev):
    n = len(X)
    Xt = torch.from_numpy(X).to(dev)
    Pt = torch.from_numpy(P.astype(np.int64)).to(dev)
    res = np.full((n, len(KS)), np.nan, np.float32)
    B = 2048
    for a in range(0, n, B):
        b = min(n, a + B)
        sim = Xt[a:b] @ Xt.T
        sim[torch.arange(b - a, device=dev), torch.arange(a, b, device=dev)] = -9
        v, ix = sim.topk(min(TOPC, n - 1), dim=1)
        pa, pb = Pt[a:b][:, None, :, None], Pt[ix][:, :, None, :]
        shared = ((pa == pb) & (pa >= 0)).flatten(2).any(2)
        v = torch.where(shared, torch.full_like(v, -9), v)
        v, o = v.sort(dim=1, descending=True)   # valid (other-institution) neighbours first, in similarity order
        d = 1 - v
        nvalid = (v > -8).sum(1)
        cs = d.cumsum(1)
        for j, k in enumerate(KS):
            val = cs[:, k - 1] / k
            val[nvalid < k] = float('nan')
            res[a:b, j] = val.cpu().numpy()
    return res


def main():
    names = sys.argv[1:] or ['main', 'half', 'quarter', 'nodl', 'nollm', 'raw']
    S = pd.read_parquet(H1 / 'sample.parquet', columns=['work', 'year', 'prim', 'dl', 'llm'])
    V = np.load(H1 / 'sample_vectors.npy', mmap_mode='r')
    P = np.load(H1 / 'inst_pad.npy')
    dev = 'cuda'
    mu = np.asarray(V[::7], np.float32).mean(0)
    (H1 / 'knn').mkdir(exist_ok=True)
    for name in names:
        dest = H1 / 'knn' / f'{name}.npz'
        if dest.exists():
            print(name, 'done'); continue
        rows, n = variant_rows(S, 'main' if name == 'raw' else name)
        yr = S['year'].to_numpy()[rows]
        out = np.full((len(rows), len(KS)), np.nan, np.float32)
        for y in np.unique(yr):
            t0 = time.time()
            m = np.flatnonzero(yr == y)
            X = np.asarray(V[rows[m]], np.float32)
            if name != 'raw':
                X = X - mu
            X /= np.linalg.norm(X, axis=1, keepdims=True)
            out[m] = knn_year(X, P[rows[m]], dev)
            print(name, int(y), len(m), 'e2_10', float(np.nanmean(out[m, 2])), round(time.time() - t0), 's', flush=True)
        tmp = H1 / 'knn' / f'.tmp-{name}.npz'
        np.savez(tmp, rows=rows, e2=out, ks=np.array(KS), n=n)
        tmp.replace(dest)


if __name__ == '__main__':
    main()
