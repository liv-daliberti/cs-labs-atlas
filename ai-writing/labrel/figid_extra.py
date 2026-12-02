"""I2 follow-ups on figid.py's sample: (1) period difference (2016-18 vs 2023-25) in top-1 per space, labs resampled independently in each period (lab bootstrap) and the
linear trend per year; (2) topic control: image vectors with the paper's caption (or whole-paper text) embedding regressed out (ridge, fitted on the common sample),
then the same task. -> OUT/figid_extra.json"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figid as F  # noqa: E402

NPAP, NLAB = F.NPAP, F.NLAB


def lab_hits(g, V, rng, ndraw=300):
    cnt = g.groupby('lab').size()
    elig = cnt[cnt >= NPAP].index.to_numpy()
    by = {lab: g.loc[g['lab'] == lab, 'r'].to_numpy() for lab in elig}
    hits = {lab: [] for lab in elig}
    for _ in range(ndraw):
        labs = rng.choice(elig, NLAB, replace=False)
        rows = np.stack([rng.choice(by[lab], NPAP, replace=False) for lab in labs])
        for lab, v in zip(labs, F.loo_task(V, rows).mean(1)):
            hits[lab].append(v)
    return {lab: float(np.mean(v)) for lab, v in hits.items() if v}


def study(name, V, sub, rng, B=1000):
    per_year = {}
    for y in range(2016, 2026):
        g = sub[sub['year'] == y]
        if g.groupby('lab').size().ge(NPAP).sum() >= 60:
            per_year[y] = np.array(list(lab_hits(g, V, rng).values()))
    def agg(ys):
        return np.concatenate([per_year[y] for y in ys if y in per_year])
    pre, post = agg(range(2016, 2019)), agg(range(2023, 2026))
    diffs = [rng.choice(post, len(post)).mean() - rng.choice(pre, len(pre)).mean() for _ in range(B)]
    ys = sorted(per_year)
    slopes = []
    for _ in range(B):
        m = [rng.choice(per_year[y], len(per_year[y])).mean() for y in ys]
        slopes.append(np.polyfit(ys, m, 1)[0])
    return dict(pre=float(pre.mean()), post=float(post.mean()), diff=float(post.mean() - pre.mean()),
                diff_lo=float(np.percentile(diffs, 2.5)), diff_hi=float(np.percentile(diffs, 97.5)),
                slope_per_year=float(np.polyfit(ys, [per_year[y].mean() for y in ys], 1)[0]),
                slope_lo=float(np.percentile(slopes, 2.5)), slope_hi=float(np.percentile(slopes, 97.5)))


def residualise(Y, X, lam=1.0):
    """Y minus its ridge regression on X (both centred)."""
    X = X - X.mean(0)
    Y = Y - Y.mean(0)
    W = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
    return Y - X @ W


def main():
    rng = np.random.default_rng(20261205)
    d = F.load()
    V = F.vecs(d)
    common = np.nonzero((d['has_cap'] & d['has_img'] & d['emb_row'].notna()).to_numpy())[0]
    assert len(common) > 10000, len(common)
    sub = d.iloc[common][['k', 'year', 'lab', 'ai_share_main']].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    B = {k: F.prep(V[k], common) for k in ('cap', 'img', 'text')}
    sp = {'cap': B['cap'], 'img': B['img'], 'text': B['text'], 'cap+img': F.combine([B['cap'], B['img']])}
    for nm, ctrl in (('img|cap', 'cap'), ('img|text', 'text'), ('img|cap+text', None)):
        X = B['cap'] if ctrl == 'cap' else B['text'] if ctrl == 'text' else np.concatenate([B['cap'], B['text']], 1)
        R = residualise(B['img'], X)
        sp[nm] = R / np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-12)
    out = dict(n_common=int(len(common)))
    for nm, M in sp.items():
        out[nm] = dict(period=study(nm, M, sub, rng), accuracy_by_year={})
        F.log(space=nm, **out[nm]['period'])
        for y in range(2016, 2026):
            g = sub[sub['year'] == y]
            r = F.year_curve(g, M, rng, 100)
            if r:
                out[nm]['accuracy_by_year'][str(y)] = r
        m = pd.concat([F.margins(sub[sub['year'] == y], M) for y in range(2016, 2026)], ignore_index=True)
        grp = m.groupby('year')['margin']
        m['z'] = (m['margin'] - grp.transform('mean')) / grp.transform('std')
        out[nm]['margin'] = dict(post=F.EX.fit(m, 'z', range(2023, 2026), min_rows=200, min_labs=30), placebo=F.EX.fit(m, 'z', range(2019, 2023), min_rows=200, min_labs=30))
    (F.OUT / 'figid_extra.json').write_text(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main()
