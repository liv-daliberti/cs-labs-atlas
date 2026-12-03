"""S1 part A: the pull toward the field's centre, three pictures.

  geometry_a.py tug --space abs|allai|cites     tug-of-war axis: t on the lab-centroid -> year-centroid axis, orthogonal distance, placebo -> OUT/tug_<space>.json (+ .parquet)
  geometry_a.py radial --space S                lab-year centroids, fixed-size samples, radius to the year's field centre -> OUT/radial_<space>.json
  geometry_a.py cloud                           fixed-pool distance of every paper to its year's centroid -> OUT/cloud.json

Tug-of-war. For a paper x of lab L (centroid of the lab's papers up to 2022, unit vector) and year centroid C (unit): a = C - L, u = x - L,
t = u.a / |a|^2 (t = 0 own lab, 1 field centre), orth = |u - t a|. Placebo: papers of 2019-22 against the lab's 2016-18 centroid and the same year's centre.
Within-lab t = t minus the mean t of the lab's papers in that year. Fits: labrel.dose_fit (per +10 pts AI share, lab + year FE, weights 1/n_labs, lab-clustered).
Intervals for band means: lab-cluster bootstrap (labs resampled with replacement), B = 400.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry_common as G  # noqa: E402
import labrel as LR  # noqa: E402

log = G.log
B_BOOT = 400


# ------------------------------------------------------------------ bootstrap helpers
def cluster_boot(d, cell, val, B=B_BOOT, seed=G.SEED, ref=None, cats=None):
    """Weighted mean of val per cell (category column) with a lab-cluster bootstrap interval; ref: also the difference of every cell to cell ref."""
    cats = cats if cats is not None else sorted(d[cell].dropna().unique(), key=str)
    ci = pd.Categorical(d[cell], categories=cats).codes
    li, labs = pd.factorize(d['lab'])
    nc = len(cats)
    num = np.zeros((len(labs), nc)); den = np.zeros((len(labs), nc)); cn = np.zeros((len(labs), nc))
    m = ci >= 0
    np.add.at(num, (li[m], ci[m]), (d[val] * d['w']).to_numpy()[m]); np.add.at(den, (li[m], ci[m]), d['w'].to_numpy()[m])
    np.add.at(cn, (li[m], ci[m]), 1.0)
    cnt = np.random.default_rng(seed).multinomial(len(labs), np.full(len(labs), 1.0 / len(labs)), size=B).astype(float)
    with np.errstate(invalid='ignore', divide='ignore'):
        est = (cnt @ num) / (cnt @ den)
        pt = num.sum(0) / den.sum(0)
    out = []
    for j, c in enumerate(cats):
        lo, hi = np.nanpercentile(est[:, j], [2.5, 97.5])
        r = dict(cat=str(c), mean=float(pt[j]), lo=float(lo), hi=float(hi), n=int(cn[:, j].sum()), labs=int((cn[:, j] > 0).sum()))
        if ref is not None and c != ref:
            k = cats.index(ref)
            dd = est[:, j] - est[:, k]
            r.update(diff=float(pt[j] - pt[k]), diff_lo=float(np.nanpercentile(dd, 2.5)), diff_hi=float(np.nanpercentile(dd, 97.5)))
        out.append(r)
    return out


def wquant(x, w, qs):
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return [float(x[min(np.searchsorted(c, q), len(x) - 1)]) for q in qs]


def hist(x, w, lo, hi, nb):
    h, e = np.histogram(np.clip(x, lo + 1e-9, hi - 1e-9), bins=nb, range=(lo, hi), weights=w)
    return (h / h.sum()).round(5).tolist()


# ------------------------------------------------------------------ tug of war
def logmap(X, L):
    """Tangent vectors at L (unit) of the unit vectors X on the sphere: (theta / sin theta) (x - (x.L) L)."""
    rho = np.clip((X * L).sum(1), -1 + 1e-7, 1 - 1e-7)
    th = np.arccos(rho)
    return (th / np.sin(th))[:, None] * (X - rho[:, None] * L), th


def geometry_rows(pr, V, ycent, L_labs, L_mat, years, which, frozen=None):
    """Rows of (paper, lab) with year in years and the lab in L_labs, in the tangent plane at the lab centroid L (log map: random drift has E[t] = 0):
    v_x, v_C = log_L(x), log_L(C); t = v_x.v_C / |v_C|^2 (0 = own lab, 1 = field centre C), orth = |v_x - t v_C|, cos_ua = heading cosine of v_x with v_C.
    d_lab = 1 - x.L, d_c = 1 - x.C (cosine distances). frozen: centre held at one year's centroid (t_fz, cos_fz)."""
    q = pr[pr['year'].isin(years) & pr['lab'].isin(set(L_labs))].copy()
    li = pd.Index(L_labs).get_indexer(q['lab'])
    X = V[q['r'].to_numpy()]
    L = L_mat[li]
    Cm = np.stack([ycent[int(y)] for y in q['year']])
    vx, th = logmap(X, L)
    for tag, cen in (('', Cm), ('_fz', None if frozen is None else np.broadcast_to(frozen, X.shape))):
        if cen is None:
            continue
        vc, thc = logmap(np.ascontiguousarray(cen, dtype=np.float32), L)
        aa = (vc * vc).sum(1)
        t = (vx * vc).sum(1) / aa
        q['t' + tag] = t
        q['cos_ua' + tag] = (vx * vc).sum(1) / np.sqrt(th ** 2 * aa + 1e-18)
        if tag == '':
            q['orth'] = np.sqrt(np.maximum(th ** 2 - t * t * aa, 0))
            q['a_norm'] = np.sqrt(aa)
    q['d_lab'] = 1 - (X * L).sum(1)
    q['d_c'] = 1 - (X * Cm).sum(1)
    q['theta'] = th
    q['which'] = which
    return q


def tug_rows(key):
    sub, V = G.load_space(key.replace('_raw', ''), centre=not key.endswith('_raw'))
    pr = G.pairs(sub)
    ycent = G.year_centroids(sub, V)
    labs1, L1 = G.lab_centroids(pr, V, (2016, G.PRE_LAST), G.MIN_PRE)
    labs0, L0 = G.lab_centroids(pr, V, (2016, G.PLAC_PRE_LAST), G.MIN_PRE_PLAC)
    post = geometry_rows(pr, V, ycent, labs1, L1, G.POST_YEARS, 'post', frozen=ycent[2022])
    plac = geometry_rows(pr, V, ycent, labs0, L0, G.PLAC_YEARS, 'placebo', frozen=ycent[2018])
    log(space=key, post=len(post), placebo=len(plac), labs_post=len(labs1), labs_plac=len(labs0))
    return sub, V, pr, post, plac


def add_within(d, col):
    g = d.groupby(['which', 'lab', 'year'])[col]
    d[col + '_w'] = d[col] - g.transform('mean')
    d.loc[g.transform('size') < 2, col + '_w'] = np.nan
    return d


def cmd_tug(a):
    sub, V, pr, post, plac = tug_rows(a.space)
    rows = pd.concat([post, plac], ignore_index=True)
    rows['band'] = G.band_of(rows['ai'])
    rows['topic'] = rows['topic_id']
    for c in ('t', 'orth'):
        rows = add_within(rows, c)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), boot=B_BOOT,
               n_post=int((rows['which'] == 'post').sum()), n_placebo=int((rows['which'] == 'placebo').sum()),
               n_post_scored=int(((rows['which'] == 'post') & rows['ai'].notna()).sum()), bands={}, fits={}, hist={}, field={})
    T_LO, T_HI, NB = -3.0, 4.0, 70
    res['hist_axis'] = dict(lo=T_LO, hi=T_HI, bins=NB)
    for part in ('post', 'placebo'):
        d = rows[(rows['which'] == part) & rows['ai'].notna() & rows['band'].notna()].copy()
        d['band'] = d['band'].astype(str)
        res['bands'][part] = {}
        res['hist'][part] = {}
        for col in ('t', 'orth', 't_w', 'd_lab', 'd_c', 'cos_ua', 't_fz', 'cos_ua_fz', 'theta'):
            dd = d[d[col].notna()]
            res['bands'][part][col] = cluster_boot(dd, 'band', col, ref='<10%', cats=G.BAND_NAMES)
        for b in G.BAND_NAMES:
            x = d[d['band'] == b]
            if len(x) < 30:
                continue
            res['hist'][part][b] = dict(
                t=hist(x['t'].to_numpy(), x['w'].to_numpy(), T_LO, T_HI, NB),
                t_w=hist(x['t_w'].dropna().to_numpy(), x.loc[x['t_w'].notna(), 'w'].to_numpy(), -3.0, 3.0, 60) if x['t_w'].notna().sum() > 30 else None,
                n=int(len(x)), q_t=wquant(x['t'].to_numpy(), x['w'].to_numpy(), [.1, .25, .5, .75, .9]),
                share_t_gt_0=float(np.average(x['t'] > 0, weights=x['w'])), share_t_gt_1=float(np.average(x['t'] > 1, weights=x['w'])))
        # all papers of the window (any scored status), for the baseline distribution
        res['field'][part] = dict(n=int((rows['which'] == part).sum()),
                                  mean_a_norm=float(rows.loc[rows['which'] == part, 'a_norm'].mean()),
                                  mean_t=float(np.average(rows.loc[rows['which'] == part, 't'], weights=rows.loc[rows['which'] == part, 'w'])))
    # dose fits per +10 pts: lab + year FE, and with OpenAlex topic FE; post vs placebo
    for part, yrs in (('post', G.POST_YEARS), ('placebo', G.PLAC_YEARS)):
        d = rows[rows['which'] == part].rename(columns={'ai': 'ai_share_main'})
        res['fits'][part] = {}
        for col in ('t', 'orth', 't_w', 'd_lab', 'd_c', 'cos_ua', 't_fz', 'cos_ua_fz', 'theta'):
            f1 = LR.dose_fit(d, col, yrs)
            dt = d[d['topic'].notna()]
            f2 = LR.dose_fit(dt, col, yrs, fe=('lab', 'topic'))
            f3 = LR.dose_fit(d, col, yrs, drop_llm=True)
            res['fits'][part][col] = dict(lab_year=f1, topic_fe=f2, no_llm_titles=f3)
    keep = ['k', 'lab', 'year', 'ai', 'w', 'llm', 'topic_id', 't', 'orth', 'd_lab', 'd_c', 'a_norm', 'cos_ua', 'which', 't_w', 'orth_w', 't_fz', 'cos_ua_fz', 'theta']
    rows[keep].to_parquet(G.OUT / f'tug_{a.space}.parquet', index=False)
    (G.OUT / f'tug_{a.space}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=f'tug_{a.space}', t_dose=res['fits']['post']['t']['lab_year']['ai_per_10pts'], t_plac=(res['fits']['placebo']['t']['lab_year'] or {}).get('ai_per_10pts'))


# ------------------------------------------------------------------ radial
M_SAMPLE, R_DRAWS = 8, 100


def sample_radius(Xs, c, m, R, rng):
    """Mean over R draws of |mean of m of the rows - c| (Xs unit vectors, c field mean vector)."""
    n = len(Xs)
    r = np.empty(R)
    for i in range(R):
        s = Xs[rng.choice(n, m, replace=False)].mean(0)
        r[i] = np.linalg.norm(s - c)
    return float(r.mean())


def boot_slope(y, X, labs_idx, B=1000, seed=G.SEED):
    """OLS coefficient on X[:,0] with a lab bootstrap (each lab is one row, so resampling rows)."""
    n = len(y)
    rng = np.random.default_rng(seed)

    def fit(ix):
        Z = np.column_stack([np.ones(len(ix)), X[ix]])
        b = np.linalg.lstsq(Z, y[ix], rcond=None)[0]
        return b[1]
    b0 = fit(np.arange(n))
    bs = np.array([fit(rng.integers(0, n, n)) for _ in range(B)])
    return dict(b=float(b0), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), n=int(n))


def cmd_radial(a):
    sub, V = G.load_space(a.space)
    pr = G.pairs(sub)
    m = a.m
    per = {'p0': (2016, 2018), 'p1': (2019, 2022), 'p2': (2025, 2025)}
    cfield = {k: V[sub[sub['year'].between(*yr)]['r'].to_numpy()].mean(0) for k, yr in per.items()}
    rng = np.random.default_rng(G.SEED)
    # field noise floor: random m-paper samples of the whole period
    floor = {}
    for k, yr in per.items():
        Xf = V[sub[sub['year'].between(*yr)]['r'].to_numpy()]
        floor[k] = sample_radius(Xf, cfield[k], m, 400, rng)
    # PCA plane of 2016-22 lab centroids around the 2016-22 field mean
    labs1, L1 = G.lab_centroids(pr, V, (2016, 2022), G.MIN_PRE)
    c1 = V[sub[sub['year'].between(2016, 2022)]['r'].to_numpy()].mean(0)
    Z = L1 - c1
    U, S, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False)
    pcs = Vt[:2]
    ev = (S ** 2 / (S ** 2).sum())[:2]
    rows = []
    for lab, g in pr.groupby('lab', sort=False):
        d = {}
        ok = True
        for k, yr in per.items():
            gg = g[g['year'].between(*yr)]
            d[k] = gg
        if len(d['p1']) < m or len(d['p2']) < m:
            continue
        sc = d['p2']['ai'].dropna()
        if len(sc) < 3:
            continue
        r = dict(lab=lab, ai2025=float(sc.mean()), n1=len(d['p1']), n2=len(d['p2']), n_scored2=len(sc))
        for k in ('p1', 'p2') + (('p0',) if len(d['p0']) >= m else ()):
            Xk = V[d[k]['r'].to_numpy()]
            r['r_' + k] = sample_radius(Xk, cfield[k], m, R_DRAWS, rng)
            o = G.unit(Xk.mean(0)) - cfield[k]
            r['x_' + k], r['y_' + k] = float(o @ pcs[0]), float(o @ pcs[1])
            r['full_r_' + k] = float(np.linalg.norm(Xk.mean(0) - cfield[k]))
        rows.append(r)
    lab = pd.DataFrame(rows)
    lab['school'] = lab['lab'].str.split('::').str[0]
    lab['d_in'] = lab['r_p1'] - lab['r_p2']                 # + = moved toward the centre
    lab['d_in_prior'] = lab['r_p0'] - lab['r_p1']
    lab['ai10'] = lab['ai2025'] * 10
    res = dict(space=a.space, m=m, draws=R_DRAWS, labs=int(len(lab)), labs_with_p0=int(lab['r_p0'].notna().sum()), floor=floor,
               field_radius_full={k: float(np.linalg.norm(cfield[k] - c1)) for k in per}, pca_explained=[float(x) for x in ev],
               mean_radius=dict(p1=float(lab['r_p1'].mean()), p2=float(lab['r_p2'].mean())), mean_inward=float(lab['d_in'].mean()))
    # slopes of inward movement on 2025 AI share
    y = lab['d_in'].to_numpy()
    res['slope_raw'] = boot_slope(y, lab[['ai10']].to_numpy(), None)
    res['slope_ctrl_r1'] = boot_slope(y, lab[['ai10', 'r_p1']].to_numpy(), None)
    sch = pd.get_dummies(lab['school'], drop_first=True, dtype=float).to_numpy()
    res['slope_ctrl_r1_school'] = boot_slope(y, np.column_stack([lab[['ai10', 'r_p1']].to_numpy(), sch]), None, B=300)
    l0 = lab[lab['r_p0'].notna()]
    if len(l0) > 100:
        res['slope_ctrl_r1_prior'] = boot_slope(l0['d_in'].to_numpy(), l0[['ai10', 'r_p1', 'd_in_prior']].to_numpy(), None)
        res['pretrend_slope'] = boot_slope(l0['d_in_prior'].to_numpy(), l0[['ai10', 'r_p0']].to_numpy(), None)   # did labs that later wrote with AI already move inward 2016-18 -> 2019-22?
        # placebo: inward move 2016-18 -> 2019-22 on the lab's 2019-22 AI share (almost nobody flagged)
        a1 = pr[pr['year'].between(2019, 2022)].groupby('lab')['ai'].mean()
        l0 = l0.assign(ai10_p1=l0['lab'].map(a1) * 10)
        l0 = l0[l0['ai10_p1'].notna()]
        res['placebo_2016_18_to_2019_22'] = boot_slope(l0['d_in_prior'].to_numpy(), l0[['ai10_p1', 'r_p0']].to_numpy(), None)
        res['placebo_ai_p1_mean_pts'] = float(l0['ai10_p1'].mean() * 10)
    lab['band'] = pd.cut(lab['ai2025'], [-1, 0.10, 0.25, 0.50, 1.01], labels=G.BAND_NAMES, right=True)
    bb = []
    for b, g in lab.groupby('band', observed=True):
        v = g['d_in'].to_numpy()
        bs = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(1000)])
        bb.append(dict(band=str(b), n=int(len(g)), mean_inward=float(v.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                       mean_r1=float(g['r_p1'].mean()), mean_r2=float(g['r_p2'].mean())))
    res['bands'] = bb
    lab.to_parquet(G.OUT / f'radial_labs_{a.space}.parquet', index=False)
    (G.OUT / f'radial_{a.space}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=f'radial_{a.space}', labs=len(lab), slope=res['slope_raw'], ctrl=res['slope_ctrl_r1'])


# ------------------------------------------------------------------ shrinking cloud
def cmd_cloud(a):
    sub, V = G.load_space(a.space.replace('_raw', ''), centre=not a.space.endswith('_raw'))
    pr = G.pairs(sub)
    rng = np.random.default_rng(G.SEED)
    yrs = list(range(2016, 2026))
    n_y = sub.groupby('year').size()
    N = int(n_y.min())
    log(pool=N, sizes=n_y.to_dict())
    dC = np.zeros(len(sub), np.float32)
    for y in yrs:
        iy = np.nonzero(sub['year'].to_numpy() == y)[0]
        acc = np.zeros(len(iy), np.float64)
        for _ in range(a.draws):
            pool = rng.choice(len(iy), N, replace=False)
            inp = np.zeros(len(iy), bool); inp[pool] = True
            X = V[sub['r'].to_numpy()[iy]]
            S = X[pool].sum(0)
            cen = np.where(inp[:, None], S[None, :] - X, S[None, :])     # leave self out when it is in the pool
            cen /= np.maximum(np.linalg.norm(cen, axis=1, keepdims=True), 1e-12)
            acc += 1 - (X * cen).sum(1)
        dC[iy] = acc / a.draws
        log(year=y, mean=float(dC[iy].mean()))
    sub['d_year'] = dC
    base = G.unit(V[sub[sub['year'].between(2016, 2018)]['r'].to_numpy()].mean(0))
    sub['d_base'] = 1 - V @ base          # distance to the frozen 2016-18 centre
    # lab-pair table for lab-clustered stats
    q = pr.merge(sub[['r', 'd_year', 'd_base']], on='r')
    q['band'] = G.band_of(q['ai'])
    res = dict(space=a.space, pool=N, draws=a.draws, years=yrs, n_by_year=n_y.to_dict(), generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    res['by_year'] = {}
    for col in ('d_year', 'd_base'):
        rows = []
        for y in yrs:
            d = q[q['year'] == y]
            cb = cluster_boot(d, 'year', col, B=300)[0]
            rows.append(dict(year=y, mean=cb['mean'], lo=cb['lo'], hi=cb['hi'], n=cb['n'],
                             q=wquant(d[col].to_numpy(), d['w'].to_numpy(), [.1, .25, .5, .75, .9]),
                             sd=float(np.sqrt(np.cov(d[col], aweights=d['w'])))))
        res['by_year'][col] = rows
    res['by_band'] = {}
    for col in ('d_year', 'd_base'):
        res['by_band'][col] = {}
        for y in range(2023, 2026):
            d = q[(q['year'] == y) & q['band'].notna()].copy()
            d['band'] = d['band'].astype(str)
            res['by_band'][col][y] = cluster_boot(d, 'band', col, B=300, ref='<10%', cats=G.BAND_NAMES)
        d = q[q['year'].isin(G.POST_YEARS) & q['band'].notna()].copy()
        d['band'] = d['band'].astype(str)
        res['by_band'][col]['2023-25'] = cluster_boot(d, 'band', col, B=300, ref='<10%', cats=G.BAND_NAMES)
        dq = {}
        for b in G.BAND_NAMES:
            x = d[d['band'] == b]
            dq[b] = dict(q=wquant(x[col].to_numpy(), x['w'].to_numpy(), [.1, .25, .5, .75, .9]), n=int(len(x)))
        res['by_band'][col]['quantiles_2023-25'] = dq
    # dose fits (lab + year FE), post and placebo, abs space
    res['fits'] = {}
    d0 = q.rename(columns={'ai': 'ai_share_main'}).assign(topic=lambda x: x['topic_id'])
    for col in ('d_year', 'd_base'):
        res['fits'][col] = dict(post=LR.dose_fit(d0, col, G.POST_YEARS), placebo=LR.dose_fit(d0, col, G.PLAC_YEARS),
                                post_topic_fe=LR.dose_fit(d0[d0['topic'].notna()], col, G.POST_YEARS, fe=('lab', 'topic')))
    (G.OUT / f'cloud_{a.space}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=f'cloud_{a.space}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['tug', 'radial', 'cloud'])
    ap.add_argument('--space', default='abs')
    ap.add_argument('--m', type=int, default=M_SAMPLE)
    ap.add_argument('--draws', type=int, default=20)
    a = ap.parse_args()
    G.OUT.mkdir(parents=True, exist_ok=True)
    {'tug': cmd_tug, 'radial': cmd_radial, 'cloud': cmd_cloud}[a.cmd](a)


if __name__ == '__main__':
    main()
