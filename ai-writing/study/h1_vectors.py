"""H1: assemble the sample's vectors (sealed 2016-2025 SPECTER2-proximity vectors + the 2005-2015 parts embedded here) in sample.parquet order.
Outputs work/h1-dlwave-20261201/: sample_vectors.npy (N x 768 float16), inst_pad.npy (N x 6 int16, cohort institution indices, -1 padded)."""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
F300 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/field300-2026-11-08')
SNAP = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/snapshots/field300-2026-11-08')

S = pd.read_parquet(H1 / 'sample.parquet', columns=['work', 'year'])
N = len(S)
V = np.zeros((N, 768), np.float16)
have = np.zeros(N, bool)
z = np.load(SNAP / 'embeddings' / 'specter2_proximity' / 'abstract.npz')
ids, X = z['ids'], z['X']
pos = pd.Series(np.arange(len(ids)), index=ids)
m = S['year'].to_numpy() >= 2016
r = pos.reindex(S['work'].to_numpy()[m]).to_numpy()
assert not np.isnan(r).any()
V[np.flatnonzero(m)] = X[r.astype(int)]
have[m] = True
row = pd.Series(np.flatnonzero(~m), index=S['work'].to_numpy()[~m])
for f in sorted(glob.glob(str(H1 / 'emb' / 'parts' / 'specter2_proximity' / 'abstract' / 'part_*.npz'))):
    d = np.load(f)
    w = np.array([int(str(x)[1:]) for x in d['ids']])
    ix = row.reindex(w).to_numpy()
    ok = ~np.isnan(ix)
    V[ix[ok].astype(int)] = d['X'][ok]
    have[ix[ok].astype(int)] = True
print('vectors', int(have.sum()), 'of', N)
assert have.all(), 'missing early vectors'
np.save(H1 / 'sample_vectors.npy', V)
pi = pd.concat([pd.read_parquet(H1 / 'tables' / 'paper_inst_early.parquet'), pd.read_parquet(F300 / 'paper_inst.parquet')], ignore_index=True)
pi = pi[pi['work'].isin(set(S['work']))].sort_values(['work', 'n_auth_inst', 'inst'], ascending=[True, False, True])
pi['k'] = pi.groupby('work').cumcount()
pi = pi[pi['k'] < 6]
P = np.full((N, 6), -1, np.int16)
idx = pd.Series(np.arange(N), index=S['work'].to_numpy()).reindex(pi['work'].to_numpy()).to_numpy().astype(int)
P[idx, pi['k'].to_numpy()] = pi['inst'].to_numpy()
np.save(H1 / 'inst_pad.npy', P)
print('inst_pad', (P >= 0).sum(1).mean())
