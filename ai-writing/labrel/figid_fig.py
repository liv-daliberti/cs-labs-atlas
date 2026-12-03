"""I2b figure-level analyses from OUT/feat/*.sqlite (figid_feat.py): crop cleanliness, clean-embedding and fixed-figure-count identifiability, image E2 with
controls, interpretable features (lab-specificity, trends, AI dose), figure types (k-means on DINOv2 crop embeddings, cluster names read off montages).
  prep    merge the shards -> deep/figs.parquet (one row per figure, features flattened) + deep/emb_raw.npy, deep/emb_clean.npy (f16, rows aligned)
  clean   crop contamination by year; identifiability with raw / clean embeddings / a fixed number of figures per paper; E2 on the same variants
  feats   paper-level interpretable features: between-lab variance share, period change within lab, AI dose with the 2019-22 placebo
  types   k-means figure types, shares per paper, same three tests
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
import figid as F  # noqa: E402
import figid_deep as D  # noqa: E402

OUT = D.OUT
FEAT = F.OUT / 'feat'
POST, PLAC = range(2023, 2026), range(2019, 2023)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=float), flush=True)


def cmd_prep(a):
    rows, E1, E2 = [], [], []
    for f in sorted(FEAT.glob('feat-*of8.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        for k, idx, page, x0, y0, x1, y1, feat, er, em in db.execute('select k, idx, page, x0, y0, x1, y1, feat, emb_raw, emb_mask from figs'):
            d = json.loads(feat)
            hue = d.pop('hue', None)
            d.update(k=k, idx=idx, page=page, x0=x0, y0=y0, x1=x1, y1=y1, has_mask=em is not None)
            if hue is not None:
                d.update({f'hue{i}': h for i, h in enumerate(hue)})
            rows.append(d)
            raw = np.frombuffer(er, np.float16)
            E1.append(raw)
            E2.append(np.frombuffer(em, np.float16) if em is not None else raw)
        log(shard=f.name, figs=len(rows))
    df = pd.DataFrame(rows)
    order = df.sort_values(['k', 'idx']).index.to_numpy()
    df = df.iloc[order].reset_index(drop=True)
    df.to_parquet(OUT / 'figs.parquet')
    np.save(OUT / 'emb_raw.npy', np.stack(E1)[order])
    np.save(OUT / 'emb_clean.npy', np.stack(E2)[order])
    log(done=len(df))


def load_fig():
    df = pd.read_parquet(OUT / 'figs.parquet')
    er = np.load(OUT / 'emb_raw.npy', mmap_mode='r')
    ec = np.load(OUT / 'emb_clean.npy', mmap_mode='r')
    return df, er, ec


def paper_means(df, E, mask=None, per_paper=None, rng=None):
    """k -> mean of the (optionally filtered / subsampled) figure vectors: returns (keys, matrix f32)."""
    idx = np.arange(len(df)) if mask is None else np.nonzero(mask)[0]
    g = df.iloc[idx].groupby('k').indices
    keys, M = [], []
    for k, ii in g.items():
        rows = idx[ii]
        if per_paper is not None:
            if len(rows) < per_paper:
                continue
            rows = rng.choice(rows, per_paper, replace=False)
        keys.append(k)
        M.append(np.asarray(E[np.sort(rows)], np.float32).mean(0))
    return np.array(keys), np.stack(M)


def base_sub():
    sub, X = D.load()
    sub['authors_x'] = D.drop_frequent(sub)
    return sub, X


def with_space(sub, X, name, keys, M, other=('cap', 'text', 'img')):
    """restrict sub to papers having vector `name`; return (sub2, X2 dict) with centred unit vectors on that common set."""
    pos = {k: i for i, k in enumerate(keys)}
    ok = sub['k'].map(pos).notna().to_numpy()
    s2 = sub[ok].reset_index(drop=True)
    X2 = {s: X[s][np.nonzero(ok)[0]] for s in other}
    V = M[s2['k'].map(pos).astype(int).to_numpy()]
    V = V - V.mean(0, keepdims=True)
    X2[name] = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    return s2, X2


def period_acc(sub, X, spaces, rng):
    D.SPACES = tuple(spaces)
    sub = sub.copy()
    sub['authors_x'] = [set()] * len(sub)
    rs = [D.year_eval(sub, X, y, rng) for y in range(2016, 2026)]
    R = pd.concat([r for r in rs if r is not None], ignore_index=True)
    out = {}
    yearly = {}
    for s in spaces:
        R[f'{s}_p'] = D.p_topk(R[f'{s}_all_nb'], R['L1'])
        yearly[s] = {int(y): float(g[f'{s}_p'].mean()) for y, g in R.groupby('year')}
    for per, yrs in D.PERIODS.items():
        Rp = R[R['year'].isin(list(yrs))]
        out[per] = {s: D.lab_boot(Rp, f'{s}_p') for s in spaces}
    D.SPACES = D.SPACES
    return out, yearly, int(len(R))


def cmd_clean(a):
    rng = np.random.default_rng(20261211)
    df, er, ec = load_fig()
    sub, X = base_sub()
    res = {}
    df['year'] = df['k'].map(dict(zip(sub['k'], sub['year']))).fillna(0).astype(int)
    fy = df[df['year'] > 0].groupby('year').agg(figs=('k', 'size'), caps=('caps', lambda s: (s > 0).mean()), paras=('paras', lambda s: (s > 0).mean()),
                                                  masked_gt10=('masked', lambda s: (s > 0.1).mean()), words_gt60=('words', lambda s: (s > 60).mean()),
                                                  raster=('raster', 'mean'))
    npaper = df[df['year'] > 0].groupby(['year', 'k']).size().groupby('year').mean()
    fy['figs_per_paper'] = npaper
    res['crop_contamination_by_year'] = fy.round(4).reset_index().to_dict('records')
    log(contam=res['crop_contamination_by_year'][0])
    # paper means: raw (reproduces I2), clean (masked where text was found), fixed 4 figures (raw / clean), text-free figures only
    variants = {}
    k1, M1 = paper_means(df, er)
    variants['img_raw'] = (k1, M1)
    k2, M2 = paper_means(df, ec)
    variants['img_clean'] = (k2, M2)
    k3, M3 = paper_means(df, ec, mask=((df['caps'] == 0) & (df['paras'] == 0)).to_numpy())
    variants['img_textfree'] = (k3, M3)
    k4, M4 = paper_means(df, er, per_paper=4, rng=rng)
    variants['img_raw4'] = (k4, M4)
    k5, M5 = paper_means(df, ec, per_paper=4, rng=rng)
    variants['img_clean4'] = (k5, M5)
    # reproduce I2 stored mean: correlation with X['img'] on shared papers
    res['accuracy'] = {}
    res['yearly'] = {}
    # a common set of papers having >= 4 figures so the variants compare on the same papers
    common = set(k4) & set(k5) & set(k2) & set(k3)
    sc = sub[sub['k'].isin(common)].reset_index(drop=True)
    Xc = {s: X[s][sub['k'].isin(common).to_numpy()] for s in D.SPACES0}
    for name, (kk, MM) in variants.items():
        pos = {k: i for i, k in enumerate(kk)}
        V = MM[sc['k'].map(pos).astype(int).to_numpy()]
        V = V - V.mean(0, keepdims=True)
        Xc[name] = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    sp = list(variants) + ['cap', 'text']
    acc, yearly, n = period_acc(sc, Xc, sp, rng)
    res['accuracy'] = acc
    res['yearly'] = yearly
    res['n_papers_common'] = n
    log(acc={p: {s: round(v[0], 3) for s, v in d.items()} for p, d in acc.items()})
    # E2-like distance on the same variants (fixed pool of 1100 papers per year, K=10, other labs only)
    e2 = {}
    N, K, DR = 1100, 10, 20
    for y in range(2016, 2026):
        g = sc[sc['year'] == y]
        if len(g) < N:
            continue
        e2[y] = {}
        for s in sp:
            vals = []
            for _ in range(DR):
                pick = rng.choice(g.index.to_numpy(), N, replace=False)
                Z = Xc[s][pick]
                labs = sc.loc[pick, 'lab'].to_numpy()
                Dm = 1 - Z @ Z.T
                Dm[labs[:, None] == labs[None, :]] = 9
                vals.append(np.sort(Dm, 1)[:, :K].mean())
            e2[y][s] = float(np.mean(vals))
        log(e2=y, **{s: round(v, 4) for s, v in e2[y].items()})
    res['e2_fixed_pool'] = e2
    D.save('fig_clean', res)


FEATS = {   # paper-level features: name -> (figure column, transform)
    'aspect_log': ('aspect', np.log),
    'whitespace': ('white', None),
    'chromatic_share': ('chrom', None),
    'colour_entropy': ('colour_entropy', None),
    'mean_saturation': ('mean_sat', None),
    'tab10_share': ('tab10_share', None),
    'seaborn_deep_share': ('deep_share', None),
    'tab10_hues_used': ('tab10_n', None),
    'raster_share': ('raster', None),
    'vector_log': ('vec', np.log1p),
    'words_in_crop_log': ('words', np.log1p),
    'page_share': ('page_share', None),
}


def paper_table(df):
    """one row per paper: mean of each figure feature (colour features over figures that have chromatic pixels), n_figs, share of colourful figures with the
    matplotlib default look (>= 2 tab10 hues and >= 50% of chromatic pixels within 40 RGB units of tab10), hue shares, figure-type shares if present."""
    d = df.copy()
    for name, (col, fn) in FEATS.items():
        d[name] = fn(d[col].astype(float) + (1e-3 if fn is np.log else 0)) if fn else d[col].astype(float)
    colourful = d['chrom'] >= 0.02
    for c in ('tab10_share', 'seaborn_deep_share', 'tab10_hues_used', 'mean_saturation'):
        d.loc[~colourful, c] = np.nan
    d['mpl_default'] = np.where(colourful, ((d['tab10_share'] >= 0.5) & (d['tab10_hues_used'] >= 2)).astype(float), np.nan)
    d['colourful'] = colourful.astype(float)
    cols = list(FEATS) + ['mpl_default', 'colourful'] + [c for c in d.columns if c.startswith('hue') or c.startswith('type_')]
    g = d.groupby('k')[cols].mean()
    g['n_figs'] = d.groupby('k').size()
    return g


def adj_eta(y, groups):
    """adjusted share of variance between groups (omega-squared form) for the non-missing values of y."""
    ok = ~np.isnan(y)
    y, g = y[ok], pd.Series(groups[ok])
    n, k = len(y), g.nunique()
    gm = pd.Series(y).groupby(g.to_numpy()).transform('mean').to_numpy()
    ssb, ssw = ((gm - y.mean()) ** 2).sum(), ((y - gm) ** 2).sum()
    msw = ssw / max(n - k, 1)
    return float(max((ssb - (k - 1) * msw) / (ssb + ssw + msw), 0.0))


def feature_report(P, feats):
    """P: DataFrame with lab, year, subfield, ai_share_main, w + feature columns."""
    out = {}
    labn = P.groupby('lab')['k'].transform('size')
    big = P[labn >= 8].copy()
    for f in feats:
        y = big[f].to_numpy(float)
        yr = big.groupby('year')[f].transform('mean').to_numpy()       # remove year means before measuring the lab share
        yy = y - yr
        o = dict(lab_share=adj_eta(yy, big['lab'].to_numpy()), subfield_share=adj_eta(yy[big['subfield'].notna().to_numpy()], big.loc[big['subfield'].notna(), 'subfield'].to_numpy()),
                 sd=float(np.nanstd(P[f])))
        # lab share within subfield: lab share after removing subfield-year means
        sf = big['subfield'].notna().to_numpy()
        sub_ = big[sf]
        r2 = sub_[f] - sub_.groupby(['subfield', 'year'])[f].transform('mean')
        o['lab_share_within_subfield'] = adj_eta(r2.to_numpy(float), sub_['lab'].to_numpy())
        o['by_year'] = {int(k): float(v) for k, v in P.groupby('year')[f].mean().items()}
        # within-lab period change (labs present in both periods), lab bootstrap
        sd = float(np.nanstd(P[f])) or 1.0
        Q = P[P['year'].isin([2016, 2017, 2018, 2023, 2024, 2025])].copy()
        Q['late'] = (Q['year'] >= 2023).astype(float)
        Q = Q[Q[f].notna()]
        per = Q.groupby(['lab', 'late'])[f].mean().unstack()
        per = per.dropna()
        d = (per[1.0] - per[0.0]) / sd
        rng = np.random.default_rng(3)
        bs = [d.to_numpy()[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)]
        o['period_change_sd'] = dict(b=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), labs=int(len(d)))
        # AI dose, lab FE + year dummies, post and placebo (outcome in SD units)
        Z = P[['lab', 'year', 'ai_share_main', 'w']].copy()
        Z['y'] = (P[f] - P[f].mean()) / sd
        o['ai_post'] = _dose(Z, POST)
        o['ai_placebo'] = _dose(Z, PLAC)
        out[f] = o
    return out


def _dose(Z, years):
    r = EX.fit(Z, 'y', years, min_rows=200, min_labs=30)
    if r is None:
        return None
    b = r['ai_per_10pts']
    return dict(b=float(b['b']), lo=float(b['lo']) if 'lo' in b else None, hi=float(b['hi']) if 'hi' in b else None, se=float(b['se']) if 'se' in b else None, n=r['n'], labs=r['labs'])


def cmd_feats(a):
    df, er, ec = load_fig()
    sub, X = base_sub()
    P = paper_table(df)
    meta = sub[['k', 'lab', 'year', 'subfield', 'ai_share_main']].drop_duplicates('k').set_index('k')
    P = P.join(meta, how='inner').reset_index()
    P['w'] = 1.0
    feats = list(FEATS) + ['mpl_default', 'colourful', 'n_figs'] + [f'hue{i}' for i in range(12)]
    P['n_figs'] = P['n_figs'].astype(float)
    rep = feature_report(P, feats)
    log(papers=len(P))
    for f in feats:
        o = rep[f]
        log(f=f, lab_share=round(o['lab_share'], 3), within_sub=round(o['lab_share_within_subfield'], 3), chg=round(o['period_change_sd']['b'], 3), post=None if o['ai_post'] is None else round(o['ai_post']['b'], 4))
    D.save('fig_feats', rep)
    P.to_parquet(OUT / 'paper_feats.parquet')


TYPE_K = 14


def cmd_cluster(a):
    """k-means (cosine) on the clean DINOv2 CLS crops -> deep/fig_cluster.npy; montages of 8 random crops per cluster for naming (view only; scratch dir arg)."""
    from sklearn.cluster import MiniBatchKMeans
    df, er, ec = load_fig()
    E = np.asarray(ec[:, :768], np.float32)
    E /= np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-12)
    km = MiniBatchKMeans(TYPE_K, random_state=20261213, batch_size=8192, n_init=3).fit(E[np.random.default_rng(1).choice(len(E), min(len(E), 80000), replace=False)])
    lab = km.predict(E)
    np.save(OUT / 'fig_cluster.npy', lab.astype(np.int16))
    log(sizes=np.bincount(lab).tolist())
    if a.montage:
        import figid_thumbs as T
        from PIL import Image
        pdfmap = pd.read_parquet(F.OUT / 'sample.parquet').set_index('k')['pdf'].to_dict()
        rng = np.random.default_rng(5)
        for c in range(TYPE_K):
            rows = df[lab == c]
            rows = rows.iloc[rng.choice(len(rows), 8, replace=False)]
            ims = []
            for r in rows.itertuples():
                try:
                    im = T.render(pdfmap[r.k], {int(r.idx)}).get(int(r.idx))
                except Exception:
                    im = None
                ims.append(im or Image.new('RGB', (200, 150), 'grey'))
            W = 200
            tiles = [i.resize((W, max(1, int(i.height * W / i.width)))).crop((0, 0, W, 170)) for i in ims]
            canvas = Image.new('RGB', (W * 4, 170 * 2), 'white')
            for j, tl in enumerate(tiles):
                canvas.paste(tl, ((j % 4) * W, (j // 4) * 170))
            canvas.save(Path(a.montage) / f'cluster_{c:02d}.png')
        log(montages=a.montage)


def cmd_types(a):
    names = json.loads((OUT / 'types.json').read_text())     # {"0": "plot", ...} written by hand after reading the montages
    df, er, ec = load_fig()
    df['type'] = [names[str(c)] for c in np.load(OUT / 'fig_cluster.npy')]
    for t_ in sorted(set(names.values())):
        df[f'type_{t_}'] = (df['type'] == t_).astype(float)
    sub, X = base_sub()
    P = paper_table(df)
    meta = sub[['k', 'lab', 'year', 'subfield', 'ai_share_main']].drop_duplicates('k').set_index('k')
    P = P.join(meta, how='inner').reset_index()
    P['w'] = 1.0
    feats = [c for c in P.columns if c.startswith('type_')]
    rep = feature_report(P, feats)
    shares = df.assign(year=df['k'].map(meta['year'])).dropna(subset=['year']).groupby('year')['type'].value_counts(normalize=True).unstack().fillna(0)
    rep['_share_by_year'] = {t_: {int(y): float(v) for y, v in shares[t_].items()} for t_ in shares.columns}
    D.save('fig_types', rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['prep', 'clean', 'feats', 'cluster', 'types'])
    ap.add_argument('--montage', default='')
    a = ap.parse_args()
    {'prep': cmd_prep, 'clean': cmd_clean, 'feats': cmd_feats, 'cluster': cmd_cluster, 'types': cmd_types}.get(a.cmd, lambda a: None)(a)


if __name__ == '__main__':
    main()
