"""S2 part C: methods waves (deep learning 2012-, LLM 2022-) on the H1 field-300 fixed samples, and where AI writing fits.

  years_waves.py agg        per (institution, year, wave group) sums from the H1 sample (vectors, E2) -> OUT/work/waves_agg.npz
  years_waves.py curves     aligned event-time curves, speed per +10 pts of wave share, within/between split, spillover  -> OUT/waves_curves.json
  years_waves.py sig        same-signature regressions (institution unit field-300: DL 2013-18, LLM-topic 2022-25) -> OUT/waves_sig_inst.json
  years_waves.py lab        lab-unit regressions (40 schools: LLM-topic 2023-25, AI share within non-LLM-topic, within LLM-topic; placebo) -> OUT/waves_sig_lab.json
  years_waves.py nodl       diagnosis of the H1 no-DL table (LLM 2022-25 E2 = +9.38 SD) incl. a random-removal control (CPU kNN) -> OUT/waves_nodl.json

Conventions (as H1): vectors centred on one global mean (mean of every 7th sample row) and re-normalised; E2 = mean distance to the 10 nearest same-year papers of OTHER institutions
(H1 knn/main.npz, k = 10); institution = the paper's primary cohort institution; wave flags: DL = H1 DL_RX, LLM = labrel LLM_RX, both on title + abstract; bootstrap = the H1 replicates
(W matrix of series/main.npz: 120 institution resamples + the point row), so intervals are comparable with H1.  Positive 'narrowing' = more alike.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sps

HERE = Path(__file__).resolve().parent
OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/years')
WORK = OUT / 'work'
H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
NI = 300
YEARS = list(range(2005, 2026))
WAVES = dict(DL=dict(flag='dl', t0=2012, pre=list(range(2005, 2012)), ref_years=[2016, 2017, 2018], share='share_dl', post=list(range(2013, 2019)), pre_c=list(range(2005, 2013))),
             LLM=dict(flag='llm', t0=2022, pre=list(range(2016, 2022)), ref_years=[2024, 2025], share='share_llm', post=list(range(2022, 2026)), pre_c=list(range(2014, 2022))))
CACHE = {}


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def load_h1():
    S = pd.read_parquet(H1 / 'sample.parquet', columns=['work', 'year', 'prim', 'dl', 'llm'])
    V = np.load(H1 / 'sample_vectors.npy', mmap_mode='r')
    kn = np.load(H1 / 'knn' / 'main.npz')
    assert (kn['rows'] == np.arange(len(S))).all()
    mu = np.asarray(V[::7], np.float32).mean(0)
    return S, V, kn['e2'][:, 2].astype(np.float64), mu


def year_X(S, V, mu, y):
    m = np.flatnonzero(S['year'].to_numpy() == y)
    X = np.asarray(V[m], np.float32) - mu
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return m, X


def ref_centroids(S, V, mu):
    refs = {}
    for w, c in WAVES.items():
        acc = np.zeros(768)
        for y in c['ref_years']:
            m, X = year_X(S, V, mu, y)
            f = S[c['flag']].to_numpy(bool)[m]
            acc += X[f].sum(0)
        refs[w] = acc / np.linalg.norm(acc)
    return refs


def cmd_agg():
    S, V, e2, mu = load_h1()
    refs = ref_centroids(S, V, mu)
    log(refs_cos=float(refs['DL'] @ refs['LLM']))
    nY = len(YEARS)
    agg = {}
    for w in WAVES:
        for g in ('W', 'N'):
            agg[f'{w}_{g}_n'] = np.zeros((nY, NI))
            agg[f'{w}_{g}_ne'] = np.zeros((nY, NI))
            agg[f'{w}_{g}_se2'] = np.zeros((nY, NI))
            agg[f'{w}_{g}_cos'] = np.zeros((nY, NI, 2))     # cosine to the DL ref, to the LLM ref
            agg[f'{w}_{g}_S'] = np.zeros((nY, NI, 768))
    agg['ALL_S'] = np.zeros((nY, NI, 768))
    agg['ALL_n'] = np.zeros((nY, NI))
    R = np.stack([refs['DL'], refs['LLM']], 1)
    for yi, y in enumerate(YEARS):
        m, X = year_X(S, V, mu, y)
        c = S['prim'].to_numpy()[m]
        ok = c >= 0
        e = e2[m]
        cs = X @ R
        for w, cfg in WAVES.items():
            f = S[cfg['flag']].to_numpy(bool)[m]
            for g, mk in (('W', f & ok), ('N', ~f & ok)):
                cc = c[mk]
                agg[f'{w}_{g}_n'][yi] = np.bincount(cc, minlength=NI)
                ev = np.isfinite(e[mk])
                agg[f'{w}_{g}_ne'][yi] = np.bincount(cc[ev], minlength=NI)
                agg[f'{w}_{g}_se2'][yi] = np.bincount(cc[ev], weights=e[mk][ev], minlength=NI)
                for j in range(2):
                    agg[f'{w}_{g}_cos'][yi, :, j] = np.bincount(cc, weights=cs[mk, j], minlength=NI)
                G = sps.csr_matrix((np.ones(mk.sum()), (cc, np.arange(mk.sum()))), shape=(NI, int(mk.sum())))
                agg[f'{w}_{g}_S'][yi] = G @ X[mk].astype(np.float64)
        agg['ALL_n'][yi] = np.bincount(c[ok], minlength=NI)
        G = sps.csr_matrix((np.ones(ok.sum()), (c[ok], np.arange(ok.sum()))), shape=(NI, int(ok.sum())))
        agg['ALL_S'][yi] = G @ X[ok].astype(np.float64)
        log(year=y, n=len(m))
    np.savez(WORK / 'waves_agg.npz', years=np.array(YEARS), **agg)


# ------------------------------------------------------------------ curves
def slope(X, years):
    t = np.asarray(years, float)
    t = t - t.mean()
    return (X * t).sum(1) / (t ** 2).sum()


def pct(x):
    return [float(np.nanpercentile(x[1:], 2.5)), float(np.nanpercentile(x[1:], 97.5))]


def pack(x):
    x = np.asarray(x)
    return dict(est=float(x[0]), lo=pct(x)[0], hi=pct(x)[1])


def packs(R, ix):
    """per year of ix: est/lo/hi from the replicate matrix R (B+1, years)."""
    return [pack(R[:, i]) for i in ix]


def shapley3(s0, a0, b0, s1, a1, b1):
    """E = s a + (1 - s) b changes from (s0, a0, b0) to (s1, a1, b1); Shapley split into share (composition), within-wave (a), non-wave (b). Arrays (B+1,)."""
    import itertools
    out = dict(comp=0, within=0, nonwave=0)
    st0, st1 = dict(s=s0, a=a0, b=b0), dict(s=s1, a=a1, b=b1)

    def E(st):
        return st['s'] * st['a'] + (1 - st['s']) * st['b']
    names = ['s', 'a', 'b']
    perms = list(itertools.permutations(names))
    for p in perms:
        cur = dict(st0)
        for nm in p:
            before = E(cur)
            cur[nm] = st1[nm]
            out[{'s': 'comp', 'a': 'within', 'b': 'nonwave'}[nm]] = out[{'s': 'comp', 'a': 'within', 'b': 'nonwave'}[nm]] + (E(cur) - before) / len(perms)
    return out


def cmd_curves():
    Z = np.load(H1 / 'series' / 'main.npz')
    A = np.load(WORK / 'waves_agg.npz')
    yrs = list(Z['years'])
    Wt = Z['W']
    assert (np.asarray(A['years']) == np.asarray(yrs)).all()
    yi = {y: i for i, y in enumerate(yrs)}
    out = dict(meta=dict(note='event time t = year - t0; t0 = first year the wave share is >= 2% (DL 2012: 2.1%, LLM 2022: 2.2%); alt5 aligns at the first year >= 5% (DL 2016, LLM 2023); '
                              'bootstrap = H1 replicates (120 institution resamples)'), curves={}, speed={}, within_between={}, spill={})
    # pooled SD of year-to-year changes inside the two pre windows (H1 convention), per measure, from the point series
    meas = dict(e2_k10=-1, vendi=-1, disp=-1)
    sd = {}
    for m in meas:
        d = np.concatenate([np.diff(Z[m][0][[yi[y] for y in WAVES[w]['pre']]]) for w in WAVES])
        sd[m] = float(d.std(ddof=1))
    out['meta']['sd_pre_changes_main'] = sd
    for w, cfg in WAVES.items():
        t0 = cfg['t0']
        share = Z[cfg['share']]
        alt0 = next(y for y in yrs if share[0][yi[y]] >= 0.05)
        cu = {}
        for m, sg in meas.items():
            R = Z[m]
            pre_ix = [yi[y] for y in cfg['pre']]
            sl = slope(R[:, pre_ix], cfg['pre'])
            ts = list(range(-7, 14)) if w == 'DL' else list(range(-7, 4))
            ts = [t for t in ts if t0 + t in yi]
            lev, det = [], []
            for t in ts:
                lev.append(pack(R[:, yi[t0 + t]] - R[:, yi[t0]]))
                det.append(pack((R[:, yi[t0 + t]] - R[:, yi[t0]]) - t * sl))
            cu[m] = dict(t=ts, change_from_t0=lev, change_vs_pretrend=det, level=packs(R, [yi[t0 + t] for t in ts]), pre_slope=pack(sl))
        cu['share'] = dict(t=cu['e2_k10']['t'], level=packs(share, [yi[t0 + t] for t in cu['e2_k10']['t']]))
        cu['alt5'] = dict(year0=alt0, t=list(range(-6, 10 if w == 'DL' else 3)), level_share=[], level_e2=[])
        for t in cu['alt5']['t']:
            if alt0 + t in yi:
                cu['alt5']['level_share'].append(pack(share[:, yi[alt0 + t]]))
                cu['alt5']['level_e2'].append(pack(Z['e2_k10'][:, yi[alt0 + t]] - Z['e2_k10'][:, yi[alt0]]))
        out['curves'][w] = cu
        # speed: narrowing per +10 pts of wave share, detrended change vs share change, through the origin
        sp = {}
        for h in ([3, 6] if w == 'DL' else [3]):
            for m, sg in meas.items():
                R = Z[m]
                pre_ix = [yi[y] for y in cfg['pre']]
                sl = slope(R[:, pre_ix], cfg['pre'])
                xs = np.stack([share[:, yi[t0 + t]] - share[:, yi[t0]] for t in range(1, h + 1)], 1) * 100        # points
                ys = np.stack([(R[:, yi[t0 + t]] - R[:, yi[t0]]) - t * sl for t in range(1, h + 1)], 1)
                b = (xs * ys).sum(1) / (xs ** 2).sum(1)           # change in measure per +1 point of share
                nar = -b * 10                                    # narrowing = a fall of the measure: positive per +10 pts of share
                sp[f'{m}_h{h}'] = dict(raw_per10=pack(nar), sd_per10=pack(nar / sd[m]), share_gain_pts=pack(xs[:, -1]), detrended_change=pack(ys[:, -1]))
        out['speed'][w] = sp
    # ---- within / between (E2 composition split, dispersion decomposition, spillover similarity)
    out['within_between'], out['spill'] = within_between(Z, A, Wt, yrs, yi)
    (OUT / 'waves_curves.json').write_text(json.dumps(out, indent=1, default=float))
    log(wrote='waves_curves', speed=out['speed']['DL'].get('e2_k10_h3'), speed_llm=out['speed']['LLM'].get('e2_k10_h3'))


def within_between(Z, A, Wt, yrs, yi):
    res, spill = {}, {}
    for w, cfg in WAVES.items():
        t0 = cfg['t0']
        n_W, n_N = Wt @ A[f'{w}_W_n'].T, Wt @ A[f'{w}_N_n'].T            # (B+1, years)
        ne_W, ne_N = Wt @ A[f'{w}_W_ne'].T, Wt @ A[f'{w}_N_ne'].T
        e_W = (Wt @ A[f'{w}_W_se2'].T) / np.maximum(ne_W, 1)
        e_N = (Wt @ A[f'{w}_N_se2'].T) / np.maximum(ne_N, 1)
        e_all = (Wt @ (A[f'{w}_W_se2'] + A[f'{w}_N_se2']).T) / (ne_W + ne_N)
        s = n_W / (n_W + n_N)
        pre_ix = [yi[y] for y in cfg['pre']]
        sl = slope(e_all[:, pre_ix], cfg['pre'])
        # dispersion pieces: mean pairwise cosine distance among W, among N, and between (exact from vector sums; unit vectors)
        SW = np.einsum('bi,yid->byd', Wt, A[f'{w}_W_S'])
        SN = np.einsum('bi,yid->byd', Wt, A[f'{w}_N_S'])
        nW, nN = n_W, n_N
        sumWW = (SW ** 2).sum(2) - nW                                  # ordered pairs sum of cosines (i != j) within W
        sumNN = (SN ** 2).sum(2) - nN
        sumWN = (SW * SN).sum(2)                                       # one ordered direction
        with np.errstate(divide='ignore', invalid='ignore'):
            d_ww = 1 - sumWW / (nW * (nW - 1))
            d_nn = 1 - sumNN / (nN * (nN - 1))
            d_wn = 1 - sumWN / (nW * nN)
            cen = (SW * SN).sum(2) / np.sqrt((SW ** 2).sum(2) * (SN ** 2).sum(2))   # cosine between the W and N centroids
        tot = nW + nN
        pair_ww, pair_nn, pair_wn = nW * (nW - 1) / (tot * (tot - 1)), nN * (nN - 1) / (tot * (tot - 1)), 2 * nW * nN / (tot * (tot - 1))
        disp = pair_ww * d_ww + pair_nn * d_nn + pair_wn * d_wn
        # similarity of each group to the wave's reference centroid (DL ref for DL, LLM ref for LLM)
        j = 0 if w == 'DL' else 1
        cos_W = (Wt @ A[f'{w}_W_cos'][:, :, j].T) / np.maximum(n_W, 1)
        cos_N = (Wt @ A[f'{w}_N_cos'][:, :, j].T) / np.maximum(n_N, 1)
        horizons = [3, 6] if w == 'DL' else [3]
        wb = dict(years=yrs, share=packs(s, range(len(yrs))), e2_wave=packs(e_W, range(len(yrs))), e2_nonwave=packs(e_N, range(len(yrs))), e2_all=packs(e_all, range(len(yrs))),
                  pre_slope_all=pack(sl),
                  within_wave_dispersion=packs(d_ww, range(len(yrs))), nonwave_dispersion=packs(d_nn, range(len(yrs))), between_dispersion=packs(d_wn, range(len(yrs))),
                  dispersion_total=packs(disp, range(len(yrs))), centroid_cos_wave_nonwave=packs(cen, range(len(yrs))), n_wave_papers=[int(x) for x in n_W[0]],
                  split={})
        for h in horizons:
            i0, i1 = yi[t0], yi[t0 + h]
            sh = shapley3(s[:, i0], e_W[:, i0], e_N[:, i0], s[:, i1], e_W[:, i1], e_N[:, i1])
            tot_ch = e_all[:, i1] - e_all[:, i0]
            pre_tr = h * sl
            excess = tot_ch - pre_tr
            wb['split'][f'h{h}'] = dict(total_change=pack(tot_ch), pre_trend=pack(pre_tr), excess=pack(excess), composition=pack(sh['comp']), within_wave=pack(sh['within']),
                                        nonwave_raw=pack(sh['nonwave']), nonwave_excess=pack(sh['nonwave'] - pre_tr),
                                        share_of_excess=dict(composition=pack(sh['comp'] / excess), within_wave=pack(sh['within'] / excess), nonwave=pack((sh['nonwave'] - pre_tr) / excess)),
                                        d_within_dispersion=pack(d_ww[:, i1] - d_ww[:, i0]), d_nonwave_dispersion=pack(d_nn[:, i1] - d_nn[:, i0]), d_total_dispersion=pack(disp[:, i1] - disp[:, i0]))
        res[w] = wb
        # spillover: non-wave papers' similarity to the wave reference centroid, change vs own pre-trend; and nonwave-only E2 / dispersion
        ssl = slope(cos_N[:, pre_ix], cfg['pre'])
        sp = dict(cos_nonwave_to_wave_ref=packs(cos_N, range(len(yrs))), cos_wave_to_wave_ref=packs(cos_W, range(len(yrs))), pre_slope=pack(ssl), change={})
        for h in horizons:
            i0, i1 = yi[t0], yi[t0 + h]
            sp['change'][f'h{h}'] = dict(cos_nonwave=pack(cos_N[:, i1] - cos_N[:, i0]), cos_nonwave_vs_pretrend=pack(cos_N[:, i1] - cos_N[:, i0] - h * ssl),
                                         e2_nonwave_vs_pretrend=pack(e_N[:, i1] - e_N[:, i0] - h * slope(e_N[:, pre_ix], cfg['pre'])),
                                         disp_nonwave_vs_pretrend=pack(d_nn[:, i1] - d_nn[:, i0] - h * slope(d_nn[:, pre_ix], cfg['pre'])))
        spill[w] = sp
    return res, spill


# ------------------------------------------------------------------ same signature (institution unit, field-300)
MIN_PRE = 8


def zstd(vals, unit, pre_mask, minn=MIN_PRE):
    """(vals - unit pre mean) / unit pre SD (labrel.standardise_within_lab); NaN for units with fewer than minn pre values."""
    df = pd.DataFrame(dict(v=vals, u=unit, p=pre_mask))
    g = df[df['p'] & df['v'].notna()].groupby('u')['v'].agg(['mean', 'std', 'size'])
    g = g[(g['size'] >= minn) & (g['std'] > 0)]
    return ((df['v'] - df['u'].map(g['mean'])) / df['u'].map(g['std'])).to_numpy()


def flag_fit(d, y, flag, unit, year, cl, w=None):
    """y ~ flag + year dummies with unit FE (within), SE clustered on cl; returns coefficient dict (labrel.ols_cluster) and the flag SD."""
    import labrel as LR
    x = d[list(dict.fromkeys([y, flag, unit, year, cl] + ([w] if w else [])))].dropna().copy()
    x[flag] = x[flag].astype(float)
    yd = pd.get_dummies(x[year], prefix='y', drop_first=True, dtype=float)
    x = pd.concat([x, yd], axis=1)
    xs = [flag] + list(yd.columns)
    x = LR.within(x, [y] + xs, unit)
    res, n = LR.ols_cluster(x, y, xs, cl, w)
    return dict(res[flag], n=n, units=int(x[cl].nunique()))


def inst_frame(S, V, e2, mu, cfg):
    """per-paper E1 (distance to the institution's own pre-window centroid, leave-one-out for pre papers), E2 (H1 k = 10) and distance to the year centroid, z-standardised
    by the institution's pre-window values; rows of the pre window (placebo) and the post window."""
    ys = sorted(set(cfg['pre_c']) | set(cfg['post']))
    parts = []
    for y in ys:
        m, X = year_X(S, V, mu, y)
        c = S['prim'].to_numpy()[m]
        yc = X.sum(0)
        yc /= np.linalg.norm(yc)
        parts.append(dict(m=m, X=X, c=c, dc=1 - X @ yc, y=np.full(len(m), y)))
    X = np.concatenate([p['X'] for p in parts])
    c = np.concatenate([p['c'] for p in parts])
    yr = np.concatenate([p['y'] for p in parts])
    m = np.concatenate([p['m'] for p in parts])
    dc = np.concatenate([p['dc'] for p in parts])
    ok = c >= 0
    pre = np.isin(yr, cfg['pre_c'])
    Sc = np.zeros((NI, 768))
    np.add.at(Sc, c[pre & ok], X[pre & ok].astype(np.float64))
    cnt = np.bincount(c[pre & ok], minlength=NI)
    C = Sc[np.where(ok, c, 0)] - np.where(pre[:, None], X, 0)
    C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-12)
    d_own = 1 - (X * C).sum(1)
    d_own[~ok] = np.nan
    f = S[cfg['flag']].to_numpy(bool)[m]
    d = pd.DataFrame(dict(inst=c, year=yr, flag=f, pre=pre, e1=d_own, e2=e2[m], dc=dc))
    d = d[ok].reset_index(drop=True)
    d = d[d['inst'].map(pd.Series(cnt)) >= MIN_PRE].reset_index(drop=True)
    for k in ('e1', 'e2', 'dc'):
        d['z_' + k] = zstd(d[k].to_numpy(), d['inst'].to_numpy(), d['pre'].to_numpy())
    return d


def cmd_sig():
    S, V, e2, mu = load_h1()
    res = {}
    for w, cfg in WAVES.items():
        d = inst_frame(S, V, e2, mu, cfg)
        post, pre = d[~d['pre']], d[d['pre']]
        r = dict(post_years=cfg['post'], pre_window=[cfg['pre_c'][0], cfg['pre_c'][-1]], n_post=int(len(post)), institutions=int(post['inst'].nunique()),
                 flag_share_post=float(post['flag'].mean()), flag_share_pre=float(pre['flag'].mean()), flag_sd_post=float(post['flag'].astype(float).std()),
                 mean_post={k: float(post[k].mean()) for k in ('z_e1', 'z_e2', 'z_dc')},
                 means_by_flag={k: {str(b): float(g[k].mean()) for b, g in post.groupby('flag')} for k in ('z_e1', 'z_e2', 'z_dc', 'e1', 'e2', 'dc')},
                 post={}, placebo_pre_window={})
        for k in ('z_e1', 'z_e2', 'z_dc', 'e1', 'e2', 'dc'):
            r['post'][k] = flag_fit(post, k, 'flag', 'inst', 'year', 'inst')
            r['placebo_pre_window'][k] = flag_fit(pre, k, 'flag', 'inst', 'year', 'inst')
        # only the first three post years, to put DL (6 years) on the LLM horizon
        if w == 'DL':
            r['post_first3'] = {k: flag_fit(post[post['year'] <= 2015], k, 'flag', 'inst', 'year', 'inst') for k in ('z_e1', 'z_e2', 'z_dc')}
        res[w] = r
        log(wave=w, e1=r['post']['z_e1'], e2=r['post']['z_e2'], dc=r['post']['z_dc'])
    (OUT / 'waves_sig_inst.json').write_text(json.dumps(res, indent=1, default=float))


# ------------------------------------------------------------------ lab unit (40 schools): LLM-topic flag, AI share within non-LLM-topic / LLM-topic papers
def cmd_lab():
    sys.path.insert(0, str(HERE))
    import labrel as LR
    lp = pd.read_parquet(LR.OUT / 'measures_abs_specter2_proximity.parquet', columns=['r', 'k', 'lab', 'year', 'ai_share_main', 'llm', 'w', 'z_lab', 'z_field_lab', 'd_lab', 'd_field', 'pre', 'topic'])
    pap = pd.read_parquet(WORK / 'paper40.parquet', columns=['k', 'llm_text', 'dl_text', 'vec_row'])
    lp = lp.merge(pap.drop_duplicates('k'), on='k', how='left')
    # distance to the year centroid, standardised within lab on its pre papers
    V = np.load(WORK / 'V40.npy', mmap_mode='r')
    P = pd.read_parquet(WORK / 'paper40.parquet', columns=['year', 'vec_row'])
    P = P[P['vec_row'] >= 0]
    dcv = np.zeros(len(V), np.float32)
    for y, g in P.groupby('year'):
        X = np.asarray(V[g['vec_row'].to_numpy()])
        c = X.sum(0)
        c /= np.linalg.norm(c)
        dcv[g['vec_row'].to_numpy()] = 1 - X @ c
    vr = lp['vec_row'].fillna(-1).astype(int).to_numpy()
    lp['d_center'] = np.where(vr >= 0, dcv[np.maximum(vr, 0)], np.nan)
    lp['z_dc'] = LR.standardise_within_lab(lp, 'd_center', lp['pre'], LR.MIN_PRE)
    lp = lp.rename(columns={'z_lab': 'z_e1', 'z_field_lab': 'z_e2'})
    post, plc = list(range(2023, 2026)), list(range(2019, 2023))
    outs = ['z_e1', 'z_e2', 'z_dc']
    res = dict(meta=dict(post=post, placebo=plc, note='lab + year FE, weights 1/n_labs, SE on lab (labrel.dose_fit / ols_cluster); z = SDs of the lab\'s own pre (2016-22) values'))

    def dose(sub, label):
        out = {}
        s = sub[sub['year'].isin(post) & sub['ai_share_main'].notna()]
        for o in outs:
            f = LR.dose_fit(sub.rename(columns={o: 'yy'}), 'yy', post)
            p = LR.dose_fit(sub.rename(columns={o: 'yy'}), 'yy', plc)
            tf = LR.dose_fit(sub.rename(columns={o: 'yy'}), 'yy', post, fe=('lab', 'topic'))
            out[o] = dict(post=f['ai_per_10pts'] if f else None, placebo=p['ai_per_10pts'] if p else None, n=f['n'] if f else None, labs=f['labs'] if f else None,
                          n_placebo=p['n'] if p else None, post_topic_fe=tf['ai_per_10pts'] if tf else None)
        out['ai_mean_post'] = float(s['ai_share_main'].mean()) if len(s) else None
        out['ai_sd_post_pts'] = float(s['ai_share_main'].std() * 100) if len(s) else None
        out['mean_z_post'] = {o: float(np.average(s.loc[s[o].notna(), o], weights=s.loc[s[o].notna(), 'w'])) for o in outs} if len(s) else None
        pre = sub[sub['pre'] & sub['year'].between(2019, 2022)]
        out['mean_z_2019_22'] = {o: float(np.average(pre.loc[pre[o].notna(), o], weights=pre.loc[pre[o].notna(), 'w'])) for o in outs} if len(pre) else None
        out['n_rows_post'] = int(len(s))
        log(dose=label, e2=out['z_e2']['post'])
        return out
    for tag, col in (('title', 'llm'), ('text', 'llm_text')):
        d = lp.copy()
        d['llm'] = d[col].fillna(False).astype(bool)
        r = dict(all_papers=dose(d, f'all-{tag}'), non_llm_topic=dose(d[~d['llm']], f'nonllm-{tag}'), llm_topic=dose(d[d['llm']], f'llm-{tag}'),
                 llm_share_post=float(d.loc[d['year'].isin(post), 'llm'].mean()))
        # the LLM-topic flag as the dose (lab + year FE), post and placebo
        fl = {}
        for o in outs:
            x = d.rename(columns={'llm': 'flag'})
            fl[o] = dict(post=flag_fit(x[x['year'].isin(post)], o, 'flag', 'lab', 'year', 'lab', 'w'), placebo=flag_fit(x[x['year'].isin(plc)], o, 'flag', 'lab', 'year', 'lab', 'w'))
        fl['flag_sd_post'] = float(d.loc[d['year'].isin(post), 'llm'].astype(float).std())
        r['llm_flag_as_dose'] = fl
        res[tag] = r
    (OUT / 'waves_sig_lab.json').write_text(json.dumps(res, indent=1, default=float))


# ------------------------------------------------------------------ the H1 no-DL table: why is LLM 2022-25 E2 = +9.38 SD?
def event_point(m, years, pre, s, h, sd=None):
    """H1 event arithmetic on a point series: delta = (m[s+h] - m[s]) - h * pre slope; z = -delta / SD (SD: pooled SD of year-to-year changes in the given pre windows)."""
    yi = {y: i for i, y in enumerate(years)}
    ix = [yi[y] for y in pre]
    t = np.asarray(pre, float)
    t = t - t.mean()
    sl = float((m[ix] * t).sum() / (t ** 2).sum())
    delta = float((m[yi[s + h]] - m[yi[s]]) - h * sl)
    return dict(delta=delta, pre_slope=sl, raw_change=float(m[yi[s + h]] - m[yi[s]]), sd_own=float(np.diff(m[ix]).std(ddof=1)))


def variant_series(S, rows, e2):
    d = pd.DataFrame(dict(year=S['year'].to_numpy()[rows], e2=e2, prim=S['prim'].to_numpy()[rows], llm=S['llm'].to_numpy(bool)[rows], dl=S['dl'].to_numpy(bool)[rows]))
    d = d[(d['prim'] >= 0) & d['e2'].notna()]
    return d


def cmd_nodl():
    sys.path.insert(0, str(HERE.parent / 'study'))
    import h1_knn as K
    S = pd.read_parquet(H1 / 'sample.parquet', columns=['work', 'year', 'prim', 'dl', 'llm'])
    out = dict(note='LLM event 2022 -> 2025 on E2 (k = 10), point estimates; z = -delta / SD with SD = pooled SD of year-to-year changes in the two pre windows of the variant itself (H1) or of the main sample (common)', variants={})
    knn = {v: np.load(H1 / 'knn' / f'{v}.npz') for v in ('main', 'nodl', 'nollm')}
    # random-removal control: every year loses as many RANDOM papers as it has DL papers, then every year is cut to the smallest size (as the nodl variant)
    dest = WORK / 'knn_rnd.npz'
    if not dest.exists():
        rng = np.random.default_rng(20261202)
        yr = S['year'].to_numpy()
        keep = np.ones(len(S), bool)
        for y in YEARS:
            iy = np.flatnonzero(yr == y)
            n_dl = int(S['dl'].to_numpy(bool)[iy].sum())
            keep[rng.choice(iy, n_dl, replace=False)] = False
        rows = {y: np.flatnonzero(keep & (yr == y)) for y in YEARS}
        n = min(len(r) for r in rows.values())
        sel = np.concatenate([r[np.floor(np.linspace(0, len(r) - 1e-9, n)).astype(int)] if len(r) > n else r for r in rows.values()])
        V = np.load(H1 / 'sample_vectors.npy', mmap_mode='r')
        P = np.load(H1 / 'inst_pad.npy')
        mu = np.asarray(V[::7], np.float32).mean(0)
        e2 = np.full((len(sel), len(K.KS)), np.nan, np.float32)
        ysel = yr[sel]
        for y in YEARS:
            t0 = time.time()
            m = np.flatnonzero(ysel == y)
            X = np.asarray(V[sel[m]], np.float32) - mu
            X /= np.linalg.norm(X, axis=1, keepdims=True)
            e2[m] = K.knn_year(X, P[sel[m]], 'cpu')
            log(rnd_year=y, n=len(m), e2=float(np.nanmean(e2[m, 2])), seconds=round(time.time() - t0))
        np.savez(dest, rows=sel, e2=e2, n=n)
    z = np.load(dest)
    knn['rnd'] = z
    ser, sd_main = {}, None
    for v, kz in knn.items():
        d = variant_series(S, kz['rows'], kz['e2'][:, 2])
        g = d.groupby('year')
        ser[v] = dict(mean=g['e2'].mean().reindex(YEARS).to_numpy(), n=g.size().reindex(YEARS).to_numpy(), llm_share=g['llm'].mean().reindex(YEARS).to_numpy(),
                      dl_share=g['dl'].mean().reindex(YEARS).to_numpy(),
                      e2_llm=d[d['llm']].groupby('year')['e2'].mean().reindex(YEARS).to_numpy(), e2_nonllm=d[~d['llm']].groupby('year')['e2'].mean().reindex(YEARS).to_numpy(),
                      e2_dl=d[d['dl']].groupby('year')['e2'].mean().reindex(YEARS).to_numpy(), e2_nondl=d[~d['dl']].groupby('year')['e2'].mean().reindex(YEARS).to_numpy())
    yrs = YEARS
    pre_both = [WAVES['DL']['pre'], WAVES['LLM']['pre']]

    def pooled_sd(m):
        ix = [[yrs.index(y) for y in p] for p in pre_both]
        return float(np.concatenate([np.diff(m[i]) for i in ix]).std(ddof=1))
    sd_main = pooled_sd(ser['main']['mean'])
    for v, s in ser.items():
        m = s['mean']
        ev = event_point(m, yrs, WAVES['LLM']['pre'], 2022, 3)
        evd = event_point(m, yrs, WAVES['DL']['pre'], 2012, 3)
        evd6 = event_point(m, yrs, WAVES['DL']['pre'], 2015, 3)
        sdv = pooled_sd(m)
        out['variants'][v] = dict(
            n_per_year=int(s['n'][0]), series_e2=[float(x) for x in m], llm_share=[float(x) for x in s['llm_share']], dl_share=[float(x) for x in s['dl_share']],
            e2_llm_papers=[None if np.isnan(x) else float(x) for x in s['e2_llm']], e2_nonllm_papers=[None if np.isnan(x) else float(x) for x in s['e2_nonllm']],
            e2_dl_papers=[None if np.isnan(x) else float(x) for x in s['e2_dl']], e2_nondl_papers=[None if np.isnan(x) else float(x) for x in s['e2_nondl']],
            LLM_2022_25=dict(**ev, sd_pooled_own=sdv, z_own_sd=-ev['delta'] / sdv, z_main_sd=-ev['delta'] / sd_main),
            DL_2012_15=dict(**evd, z_own_sd=-evd['delta'] / sdv, z_main_sd=-evd['delta'] / sd_main),
            DL_2015_18=dict(**evd6, z_own_sd=-evd6['delta'] / sdv, z_main_sd=-evd6['delta'] / sd_main))
    out['sd_main_pooled'] = sd_main
    # P(DL | LLM) per year (the LLM papers that the no-DL sample removes)
    both = S.groupby('year').apply(lambda g: float((g['dl'] & g['llm']).sum() / max(g['llm'].sum(), 1)))
    out['p_dl_given_llm'] = [float(both.get(y, np.nan)) for y in YEARS]
    (OUT / 'waves_nodl.json').write_text(json.dumps(out, indent=1, default=float))
    for v, r in out['variants'].items():
        log(variant=v, n=r['n_per_year'], LLM=r['LLM_2022_25'], DL=r['DL_2012_15'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['agg', 'curves', 'sig', 'lab', 'nodl'])
    a = ap.parse_args()
    globals()['cmd_' + a.cmd]()
