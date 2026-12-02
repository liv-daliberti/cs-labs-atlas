"""I2 analysis: can the lab be told from a paper's figures, and is that changing? (I1's protocol on figure captions, figure images, both, and the whole-paper text
of the same papers.) Cosine throughout; vectors centred on the sample then normalised; post = 2023-2025, placebo = 2019-2022.

  pilot   30 labs x 10 papers x 2 periods (2016-18, 2023-25): leave-one-out nearest-centroid top-1 per period, chance 1/30, permutation null and p
  run     per year, 20 x (50 random labs x 6 papers) leave-one-out nearest centroid (I1's task), draw intervals AND a lab-bootstrap interval for the year mean
          (per-lab accuracy over many draws, labs resampled); per-paper margin on AI share (lab + year FE), post and placebo; spaces: cap, img, text (whole-paper
          SPECTER2 of the same papers), cap+img, all three, each on the common sample (papers that have all three), and cap alone on every captioned paper
  -> OUT/figid_pilot.json, OUT/figid.json
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extras as EX  # noqa: E402
import figid_select as S  # noqa: E402
import labrel as LR  # noqa: E402

OUT = S.OUT
NDRAW, NLAB, NPAP = 20, 50, 6
NDRAW_BOOT = 200


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def load():
    s = pd.read_parquet(OUT / 'sample.parquet')
    rows = []
    for f in sorted((OUT / 'shards').glob('*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        for k, nc, nf, err, cap, ce, ie in db.execute('select k, n_caps, n_figs, err, captions, cap_emb, img_emb from papers'):
            rows.append((k, nc, nf, err, ce, ie))
    d = pd.DataFrame(rows, columns=['k', 'n_caps', 'n_figs', 'err', 'ce', 'ie'])
    d['hi'] = d['ie'].notna()
    d = d.sort_values('hi', ascending=False).drop_duplicates('k')   # a paper in the pilot and a pool shard: keep the copy with images
    d = s.merge(d, on='k', how='left')
    d['has_cap'] = d['ce'].notna()
    d['has_img'] = d['ie'].notna()
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'emb_row'])
    d = d.merge(sc, on='k', how='left')
    return d


def vecs(d):
    """dict name -> centred, normalised float32 matrices aligned to d (NaN rows where missing)."""
    X = np.load(LR.E32 / 'X_specter2_base.npy', mmap_mode='r')
    out = {}
    raw = {'cap': (d['ce'], 768), 'img': (d['ie'], 1536)}
    for name, (col, dim) in raw.items():
        M = np.full((len(d), dim), np.nan, np.float32)
        for i, b in enumerate(col):
            if isinstance(b, (bytes, bytearray)):
                M[i] = np.frombuffer(b, np.float16)
        out[name] = M
    M = np.full((len(d), 768), np.nan, np.float32)
    ok = d['emb_row'].notna().to_numpy()
    M[ok] = np.asarray(X[d.loc[ok, 'emb_row'].astype(int).to_numpy()], dtype=np.float32)
    out['text'] = M
    return out


def prep(M, rows):
    V = M[rows].copy()
    V -= V.mean(0, keepdims=True)
    return V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)


def combine(parts):
    """Equal-weight concatenation of unit blocks: the cosine of the concatenation is the mean of the block cosines."""
    return np.concatenate(parts, axis=1) / np.sqrt(len(parts))


def loo_task(V, rows6):
    """rows6: n_lab x 6 row indices -> per (lab, paper) correct flags (leave-one-out nearest centroid among the n_lab labs)."""
    X = V[rows6]
    S_ = X.sum(1)
    C = S_ / np.maximum(np.linalg.norm(S_, axis=1, keepdims=True), 1e-12)
    n = X.shape[0]
    ok = np.zeros((n, X.shape[1]))
    for j in range(X.shape[1]):
        x = X[:, j]
        own = S_ - x
        own /= np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-12)
        sims = x @ C.T
        sims[np.arange(n), np.arange(n)] = (own * x).sum(1)
        ok[:, j] = sims.argmax(1) == np.arange(n)
    return ok


def year_curve(g, V, rng, ndraw, boot=True):
    """g: papers of one year (cols r, lab); V rows indexed by r."""
    cnt = g.groupby('lab').size()
    elig = cnt[cnt >= NPAP].index.to_numpy()
    if len(elig) < 60:
        return None
    by = {l: g.loc[g['lab'] == l, 'r'].to_numpy() for l in elig}
    draws, lab_hits = [], {l: [] for l in elig}
    for _ in range(ndraw):
        labs = rng.choice(elig, NLAB, replace=False)
        rows = np.stack([rng.choice(by[l], NPAP, replace=False) for l in labs])
        ok = loo_task(V, rows)
        draws.append(ok.mean())
        for l, v in zip(labs, ok.mean(1)):
            lab_hits[l].append(v)
    res = dict(top1=float(np.mean(draws)), lo=float(np.percentile(draws[:NDRAW], 2.5)), hi=float(np.percentile(draws[:NDRAW], 97.5)), eligible_labs=int(len(elig)))
    if boot:
        per = np.array([np.mean(lab_hits[l]) if lab_hits[l] else np.nan for l in elig])
        per = per[~np.isnan(per)]
        bs = [rng.choice(per, len(per)).mean() for _ in range(1000)]
        res.update(boot_lo=float(np.percentile(bs, 2.5)), boot_hi=float(np.percentile(bs, 97.5)), labs_covered=int(len(per)))
    return res


def margins(g, V):
    ge = g[g.groupby('lab')['r'].transform('size') >= NPAP]
    li, labs = pd.factorize(ge['lab'])
    X = V[ge['r'].to_numpy()]
    S_ = np.zeros((len(labs), V.shape[1]), np.float32)
    np.add.at(S_, li, X)
    C = S_ / np.maximum(np.linalg.norm(S_, axis=1, keepdims=True), 1e-12)
    own = S_[li] - X
    own /= np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-12)
    so = (own * X).sum(1)
    SS = X @ C.T
    SS[np.arange(len(X)), li] = -9
    return pd.DataFrame(dict(k=ge['k'].to_numpy(), lab=ge['lab'].to_numpy(), year=ge['year'].to_numpy(), ai_share_main=ge['ai_share_main'].to_numpy(),
                             margin=so - SS.max(1), correct=(so > SS.max(1)).astype(float), w=1.0))


def analyse(name, d, M, rows, rng, ndraw):
    V = prep(M, rows) if not isinstance(M, np.ndarray) or M.shape[0] != len(rows) else M
    sub = d.iloc[rows][['k', 'year', 'lab', 'ai_share_main']].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    acc, mg = {}, []
    for y in range(2016, 2026):
        g = sub[sub['year'] == y]
        r = year_curve(g, V, rng, ndraw)
        if r:
            acc[str(y)] = r
            m = margins(g, V)
            mg.append(m)
            log(space=name, year=y, top1=round(r['top1'], 3), boot=[round(r['boot_lo'], 3), round(r['boot_hi'], 3)], labs=r['eligible_labs'])
    m = pd.concat(mg, ignore_index=True)
    grp = m.groupby('year')['margin']
    m['z_margin_year'] = (m['margin'] - grp.transform('mean')) / grp.transform('std')
    f = lambda y, yrs: EX.fit(m, y, yrs, min_rows=200, min_labs=30)   # noqa: E731
    P_, L_ = range(2023, 2026), range(2019, 2023)
    return dict(n_papers=int(len(sub)), accuracy_by_year=acc,
                margin=dict(post=f('z_margin_year', P_), placebo=f('z_margin_year', L_)),
                correct=dict(post=f('correct', P_), placebo=f('correct', L_)))


def cmd_run(a):
    rng = np.random.default_rng(20261203)
    d = load()
    d['lab'] = d['lab']
    cov = d.groupby('year').agg(sampled=('k', 'size'), captions=('has_cap', 'sum'), images=('has_img', 'sum')).reset_index()
    log(coverage=cov.to_dict('records'))
    V = vecs(d)
    common = np.nonzero((d['has_cap'] & d['has_img'] & d['emb_row'].notna()).to_numpy())[0]
    capall = np.nonzero(d['has_cap'].to_numpy())[0]
    res = dict(coverage=cov.to_dict('records'), n_common=int(len(common)), n_capall=int(len(capall)),
               figs_per_paper=float(d.loc[d['has_img'], 'n_figs'].mean()), caps_per_paper=float(d.loc[d['has_cap'], 'n_caps'].mean()))
    blocks = {k: prep(V[k], common) for k in ('cap', 'img', 'text')}
    spaces = {'cap': blocks['cap'], 'img': blocks['img'], 'text': blocks['text'],
              'cap+img': combine([blocks['cap'], blocks['img']]), 'cap+img+text': combine([blocks['cap'], blocks['img'], blocks['text']])}
    for name, M in spaces.items():
        res[name] = analyse(name, d, M, common, rng, a.draws)
        (OUT / 'figid.json').write_text(json.dumps(res, indent=1, default=float))
    res['cap_all'] = analyse('cap_all', d, prep(V['cap'], capall), capall, rng, a.draws)
    (OUT / 'figid.json').write_text(json.dumps(res, indent=1, default=float))
    log(done=True)


def cmd_pilot(a):
    rng = np.random.default_rng(20261204)
    d = load()
    d = d[d['pilot'] == 1].reset_index(drop=True)
    V = vecs(d)
    d['period'] = np.where(d['year'] <= 2018, '2016-18', '2023-25')
    out = dict(coverage=dict(papers=int(len(d)), captions=int(d['has_cap'].sum()), images=int(d['has_img'].sum()),
                             figs_per_paper=float(d.loc[d['has_img'], 'n_figs'].mean())))
    common = np.nonzero((d['has_cap'] & d['has_img'] & d['emb_row'].notna()).to_numpy())[0]
    blocks = {k: prep(V[k], common) for k in ('cap', 'img', 'text')}
    spaces = {'cap': blocks['cap'], 'img': blocks['img'], 'text': blocks['text'], 'cap+img': combine([blocks['cap'], blocks['img']])}
    sub = d.iloc[common].reset_index(drop=True)
    for name, X in spaces.items():
        out[name] = {}
        for per, g in sub.groupby('period'):
            labs, y = np.unique(g['lab'], return_inverse=True)
            Xg = X[g.index.to_numpy()]

            def top1(yy):
                S_ = np.zeros((len(labs), X.shape[1]), np.float32)
                np.add.at(S_, yy, Xg)
                n = np.bincount(yy, minlength=len(labs))
                own = S_[yy] - Xg
                C = S_ / np.maximum(np.linalg.norm(S_, axis=1, keepdims=True), 1e-12)
                sims = Xg @ C.T
                sims[np.arange(len(yy)), yy] = (Xg * own / np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-12)).sum(1)
                ok = (n[yy] > 1) & (sims.argmax(1) == yy)
                return ok.mean()
            obs = top1(y)
            null = np.array([top1(rng.permutation(y)) for _ in range(500)])
            out[name][per] = dict(top1=float(obs), labs=int(len(labs)), papers=int(len(y)), chance=float(1 / len(labs)),
                                  null_mean=float(null.mean()), null_p95=float(np.percentile(null, 95)), p=float((null >= obs).mean()))
            log(space=name, period=per, **out[name][per])
    (OUT / 'figid_pilot.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['pilot', 'run'])
    ap.add_argument('--draws', type=int, default=NDRAW_BOOT)
    a = ap.parse_args()
    {'pilot': cmd_pilot, 'run': cmd_run}[a.cmd](a)
