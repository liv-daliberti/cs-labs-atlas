"""X6: one decomposition of the headline convergence (owner request 2026-12-01: replace the ~8 caveats around one number by one figure and table).

Targets
  T1 (dose)   E2 coefficient: z_field_lab (distance to other labs, lab SDs) on detector AI share per +10 points, lab + year FE, post = 2023-2025,
              weights 1/n_labs. Spaces: abs:specter2_proximity (four components), ft_specter2 and cites (no wording component: there is no
              all-AI-rewritten whole paper or citation list).
  T2 (trend)  raw fall in mean d_field (abstract distance to other labs), 2016 -> 2025, split by shift-share into within lab x subfield change,
              lab composition (shares of labs: entry, exit, growth) and topic composition (OpenAlex subfield mix inside a lab); then the part
              the dose coefficient x the change in mean AI share could account for.

Components of T1 (an ADJUSTMENT each; the coefficient is re-estimated with every subset of them switched on, v(S))
  topic     OpenAlex topic fixed effects (withintopic.py topic_fe) AND papers with a language-model title (labrel.LLM_RX) left out
  wording   the same papers and labs in the all-AI-rewritten space (abs:specter2_proximity__allai): every paper's wording is AI, so what is left is
            not a difference in wording (abstract space only)
  exposure  K1 lab exposure tertile (share of the lab's 2016-22 papers in AI / vision / language subfields; low, middle, high, unknown) x year dummies
  panel     fixed-lab panel: labs with >= 3 rows in 2016-19 and >= 3 in 2023-25 (entry and exit of labs removed)
Shapley value of component i = average over all subsets S of the other components of v(S) - v(S + i): the part of the (negative) coefficient it
accounts for. Stored phi is negative when the component removes convergence, so shares phi_i / v(empty) are positive then (and negative when adding
it makes the convergence stronger). v(empty) = sum of phi_i + residual, residual = v(all).
Component 5 (detector-selection pattern) is not an adjustment: it is the same spec in 2019-2022 (the placebo); level shift = post - placebo.
Intervals: lab bootstrap (labs resampled with replacement, the whole decomposition recomputed on each draw). A resampled lab is a row weight on the
lab's rows (the same as drawing a copy: a copy of a lab has identical data and its own fixed effect). Papers shared by labs are two rows of weight 1/2.
No pooled sets here, so the grouped jackknife of ladder.py pool is not needed.

  decomp.py t1 [--space S] [--boot B]   -> OUT/decomp/t1_<S>.json
  decomp.py t2 [--boot B]               -> OUT/decomp/t2.json
  decomp.py merge                       -> OUT/decomp/decomp.json
Co-authored papers shared by labs are excluded inside d_field already: labrel.field_and_novelty drops every candidate whose lab set intersects the
query paper's lab set (excl), so a neighbour from the paper's own lab(s) is never one of its 10 nearest other-lab papers (this script reads d_field as is).
"""
import argparse
import itertools
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import k1 as K1  # noqa: E402

OUT = LR.OUT / 'decomp'
META = LR.OUT / 'appendix' / 'meta40.parquet'
POST, PLAC = list(range(LR.POST_FIRST, LR.LAST + 1)), list(range(LR.NOV_FIRST, LR.PRE_LAST + 1))
PANEL_MIN = 3
SEED = 20261201


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


# ------------------------------------------------------------------ data
class Data:
    """Arrays for one space on the common sample (rows with a value in every space used and an OpenAlex topic)."""
    pass


def load(space):
    cols = ['k', 'lab', 'year', 'ai_share_main', 'w', 'z_field_lab', 'd_field', 'llm']
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space)}.parquet', columns=cols)
    meta = pd.read_parquet(META, columns=['k', 'topic_id'])
    lp = lp.merge(meta, on='k', how='left')
    lp = lp.rename(columns={'z_field_lab': 'z0', 'd_field': 'r0'})
    wording = space == 'abs:specter2_proximity'
    if wording:
        al = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space + "__allai")}.parquet', columns=['k', 'lab', 'z_field_lab', 'd_field'])
        al = al.rename(columns={'z_field_lab': 'z1', 'd_field': 'r1'})
        lp = lp.merge(al, on=['k', 'lab'], how='inner')
    keep = lp['z0'].notna() & lp['ai_share_main'].notna() & lp['topic_id'].notna()
    if wording:
        keep &= lp['z1'].notna()
    lp = lp[keep].reset_index(drop=True)
    e, hi, lo = K1.exposure()
    g = pd.Series(3, index=lp.index)
    lab_e = lp['lab'].map(e)
    g[lab_e.notna()] = 1
    g[lp['lab'].map(hi).fillna(False).astype(bool)] = 2
    g[lp['lab'].map(lo).fillna(False).astype(bool)] = 0
    lp['expo'] = g.astype(int)
    early = lp[lp['year'].between(2016, 2019)].groupby('lab').size()
    late = lp[lp['year'].between(2023, 2025)].groupby('lab').size()
    pan = set(early[early >= PANEL_MIN].index) & set(late[late >= PANEL_MIN].index)
    lp['panel'] = lp['lab'].isin(pan)
    D = Data()
    D.space, D.wording = space, wording
    D.lab = pd.factorize(lp['lab'])[0]
    D.labs = pd.factorize(lp['lab'])[1]
    D.topic = pd.factorize(lp['topic_id'])[0]
    for c in ('year', 'expo'):
        setattr(D, c, lp[c].to_numpy())
    D.ai10 = lp['ai_share_main'].to_numpy(float) * 10
    D.w = lp['w'].to_numpy(float)
    D.llm = lp['llm'].to_numpy(bool)
    D.panel = lp['panel'].to_numpy(bool)
    D.y = {'z': {0: lp['z0'].to_numpy(float)}, 'raw': {0: lp['r0'].to_numpy(float)}}
    if wording:
        D.y['z'][1] = lp['z1'].to_numpy(float); D.y['raw'][1] = lp['r1'].to_numpy(float)
    D.k = lp['k'].to_numpy(); D.labname = lp['lab'].to_numpy()
    D.rows = len(lp)
    log(space=space, rows=D.rows, labs=len(D.labs), panel_labs=len(pan), panel_rows=int(D.panel.sum()), llm_rows=int(D.llm.sum()),
        expo={int(k): int(v) for k, v in zip(*np.unique(D.expo, return_counts=True))})
    return D


# ------------------------------------------------------------------ the regression engine
def _indicator(codes, ng):
    n = len(codes)
    return sps.csr_matrix((np.ones(n), (np.arange(n), codes)), shape=(n, ng))


def beta(D, mult, years, topic=False, wording=False, expo=False, panel=False, ykey='z', lab_equal=False, topic_fe=None, drop_llm=None):
    """Coefficient on AI share (per 10 pts): y ~ ai10 + year dummies [+ exposure x year] with lab FE [+ OpenAlex topic FE], weights w x mult,
    fixed effects removed by alternating projections weighted by mult (the lab bootstrap), as labrel.within does for mult = 1."""
    topic_fe = topic if topic_fe is None else topic_fe
    drop_llm = topic if drop_llm is None else drop_llm
    m = np.isin(D.year, years) & (mult > 0)
    if panel:
        m &= D.panel
    if drop_llm:
        m &= ~D.llm
    if m.sum() < 500:
        return np.nan
    y = D.y[ykey][1 if wording else 0][m]
    ok = np.isfinite(y)
    idx = np.nonzero(m)[0][ok]
    y = y[ok]
    yr, lab, mu, w = D.year[idx], D.lab[idx], mult[idx], D.w[idx]
    cols = [D.ai10[idx]]
    ys = sorted(set(yr.tolist()))
    for t in ys[1:]:
        cols.append((yr == t).astype(float))
    if expo:
        ex = D.expo[idx]
        for gq in (1, 2, 3):
            for t in ys[1:]:
                c = ((yr == t) & (ex == gq)).astype(float)
                if c.any():
                    cols.append(c)
    X = np.column_stack([y] + cols)
    lc, nl = np.unique(lab, return_inverse=True)[1], len(np.unique(lab))
    groups = [(_indicator(lc, nl), None)]
    if topic_fe:
        tc = np.unique(D.topic[idx], return_inverse=True)[1]
        groups.append((_indicator(tc, tc.max() + 1), None))
    groups = [(G, (G.T @ mu)) for G, _ in groups]
    for _ in range(1 if len(groups) == 1 else 40):
        before = X.copy() if len(groups) > 1 else None
        for G, den in groups:
            mean = (G.T @ (X * mu[:, None])) / np.maximum(den, 1e-12)[:, None]
            X = X - G @ mean
        if before is not None and np.abs(X - before).max() < 1e-9:
            break
    ww = w * mu
    if lab_equal:
        tot = np.bincount(lc, weights=ww)
        ww = ww / tot[lc]
    Y, R = X[:, 0], X[:, 1:]
    keep = R.std(0) > 1e-9
    R = R[:, keep]
    A = (R.T * ww) @ R
    b = np.linalg.pinv(A) @ ((R.T * ww) @ Y)
    return float(b[0])


COMPS_ABS = ['topic', 'wording', 'exposure', 'panel']
COMPS_OTHER = ['topic', 'exposure', 'panel']
NAMES = dict(topic='Topic mix (OpenAlex topic FE + no language-model titles)', wording='Wording (all-AI-rewritten abstracts)',
             exposure='Field / ML exposure (K1 tertile x year)', panel='Lab composition (fixed-lab panel)')


def flags(comps, S):
    return dict(topic='topic' in S, wording='wording' in S, expo='exposure' in S, panel='panel' in S)


def all_values(D, mult, comps, **kw):
    """{frozenset S: (post coef, placebo coef)} for every subset of comps."""
    out = {}
    for r in range(len(comps) + 1):
        for S in itertools.combinations(comps, r):
            f = flags(comps, set(S))
            out[frozenset(S)] = (beta(D, mult, POST, **f, **kw), beta(D, mult, PLAC, **f, **kw))
    return out


def shapley(v, comps, j):
    """phi_i for outcome j (0 post, 1 placebo): average over subsets S of the others of v(S) - v(S + i). Returns ({i: phi}, residual = v(all))."""
    n = len(comps)
    phi = {}
    for i in comps:
        others = [c for c in comps if c != i]
        tot = 0.0
        for r in range(len(others) + 1):
            wt = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
            for S in itertools.combinations(others, r):
                S = frozenset(S)
                tot += wt * (v[S][j] - v[S | {i}][j])
        phi[i] = tot
    return phi, v[frozenset(comps)][j]


def summarise(v, comps):
    ph, res = shapley(v, comps, 0)
    pp, resp = shapley(v, comps, 1)
    base, basep = v[frozenset()]
    full, fullp = v[frozenset(comps)]
    out = dict(base_post=base, base_placebo=basep, full_post=full, full_placebo=fullp,
               phi_post=ph, phi_placebo=pp,
               phi_levelshift={c: ph[c] - pp[c] for c in comps},          # decomposition of post - placebo
               levelshift_base=base - basep, levelshift_full=full - fullp,
               residual_post=res, residual_levelshift=full - fullp)
    out['share_post'] = {c: ph[c] / base for c in comps}
    out['share_residual'] = res / base
    return out


def flat(s, comps):
    """The summary as a flat dict of scalars (for the bootstrap table)."""
    o = {'base_post': s['base_post'], 'base_placebo': s['base_placebo'], 'full_post': s['full_post'], 'full_placebo': s['full_placebo'],
         'levelshift_base': s['levelshift_base'], 'levelshift_full': s['levelshift_full'], 'share_residual': s['share_residual']}
    for c in comps:
        o[f'phi_{c}'] = s['phi_post'][c]; o[f'share_{c}'] = s['share_post'][c]
        o[f'phi_placebo_{c}'] = s['phi_placebo'][c]; o[f'phi_ls_{c}'] = s['phi_levelshift'][c]
    return o


_G = {}


def _draw(seed):
    D, comps = _G['D'], _G['comps']
    rng = np.random.default_rng(seed)
    nl = len(D.labs)
    cnt = rng.multinomial(nl, np.full(nl, 1.0 / nl)).astype(float)
    mult = cnt[D.lab]
    v = all_values(D, mult, comps)
    return flat(summarise(v, comps), comps)


def pct(arr):
    a = np.asarray([x for x in arr if np.isfinite(x)])
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if len(a) else [None, None]


def cmd_t1(a):
    D = load(a.space)
    comps = COMPS_ABS if D.wording else COMPS_OTHER
    ones = np.ones(D.rows)
    t0 = time.time()
    v = all_values(D, ones, comps)
    s = summarise(v, comps)
    log(point_done=round(time.time() - t0, 1), base=s['base_post'], full=s['full_post'])
    # sensitivity: the pieces of the topic component, lab-equal weights (each lab counts once, not by paper count)
    sens = dict(topic_fe_only=beta(D, ones, POST, topic_fe=True, drop_llm=False), no_llm_titles_only=beta(D, ones, POST, topic_fe=False, drop_llm=True),
                base_lab_equal_weights=beta(D, ones, POST, lab_equal=True), panel_lab_equal_weights=beta(D, ones, POST, panel=True, lab_equal=True),
                full_lab_equal_weights=beta(D, ones, POST, lab_equal=True, topic=True, expo=True, panel=True, wording=D.wording),
                base_on_common_sample=v[frozenset()][0])
    if D.wording:
        sens['wording_only_paired'] = dict(original=v[frozenset()][0], allai=v[frozenset(['wording'])][0], diff=v[frozenset()][0] - v[frozenset(['wording'])][0])
    # reproduction of the published coefficient with labrel.dose_fit on the same rows (CR1 SE)
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(a.space)}.parquet')
    lp = lp[lp['lab'].isin(D.labs)]
    pub = json.loads((LR.OUT / f'fit_{LR.safe(a.space)}.json').read_text())['E2']['z_field_lab']['post']['ai_per_10pts']
    pubfit = dict(published_b=pub['b'], published_lo=pub['lo'], published_hi=pub['hi'], n=json.loads((LR.OUT / f'fit_{LR.safe(a.space)}.json').read_text())['E2']['z_field_lab']['post']['n'])
    sens['published_fit'] = pubfit
    # bootstrap
    _G['D'], _G['comps'] = D, comps
    seeds = [SEED + i for i in range(a.boot)]
    t0 = time.time()
    with mp.get_context('fork').Pool(a.procs) as pool:
        draws = []
        for i, r in enumerate(pool.imap(_draw, seeds, chunksize=1)):
            draws.append(r)
            if (i + 1) % 20 == 0:
                log(draws=i + 1, minutes=round((time.time() - t0) / 60, 1))
    keys = draws[0].keys()
    ci = {k: pct([d[k] for d in draws]) for k in keys}
    point = flat(s, comps)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), boot=a.boot, rows=D.rows, labs=int(len(D.labs)),
               panel_labs=int(len(np.unique(D.lab[D.panel]))), components=comps, names={c: NAMES[c] for c in comps},
               v={'+'.join(sorted(S)) or 'none': dict(post=x[0], placebo=x[1]) for S, x in v.items()},
               point=point, ci=ci, summary=s, sensitivity=sens, rows_by_component=dict(llm_rows=int(D.llm.sum()), panel_rows=int(D.panel.sum())),
               boot_sd={k: float(np.nanstd([d[k] for d in draws])) for k in keys})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f't1_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=a.space, base=point['base_post'], ci=ci['base_post'], full=point['full_post'])


# ------------------------------------------------------------------ T2: the raw yearly fall
def t2_data():
    pp = pd.read_parquet(LR.OUT / 'papers_abs_specter2_proximity.parquet', columns=['k', 'year', 'labs', 'ai_share_main', 'd_field'])
    meta = pd.read_parquet(META, columns=['k', 'subfield'])
    pp['labs'] = pp['labs'].map(json.loads)
    pp['nl'] = pp['labs'].map(len)
    pl = pp.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    pl['w'] = 1.0 / pl['nl']
    pl = pl.merge(meta, on='k', how='left')
    pl['subfield'] = pl['subfield'].fillna('(none)')
    pl = pl[pl['d_field'].notna()].reset_index(drop=True)
    return pl


def shift_share(cell, lab_of_cell, W, S, years, ncell, nlab):
    """Three-factor Shapley split of the change in a weighted mean between years[0] and years[1].
    W, S: dict year -> per-cell weight and weighted sum of d_field. Factors: lab share a, within-lab cell share b, cell mean m."""
    t0, t1 = years
    La = {t: np.bincount(lab_of_cell, weights=W[t], minlength=nlab) for t in years}
    a = {t: La[t] / La[t].sum() for t in years}
    with np.errstate(invalid='ignore', divide='ignore'):
        b = {t: np.where(La[t][lab_of_cell] > 0, W[t] / La[t][lab_of_cell], np.nan) for t in years}
        mm = {t: np.where(W[t] > 0, S[t] / W[t], np.nan) for t in years}
    # impute what a year cannot supply with the other year's value: it only ever multiplies a zero share
    for t, o in ((t0, t1), (t1, t0)):
        b[t] = np.where(np.isnan(b[t]), np.where(np.isnan(b[o]), 0.0, b[o]), b[t])
        mm[t] = np.where(np.isnan(mm[t]), np.where(np.isnan(mm[o]), 0.0, mm[o]), mm[t])
    # lab absent in t: b[t] for its cells was imputed from the other year, a[t] = 0
    def Dval(fa, fb, fm):
        ta, tb, tm = (t1 if x else t0 for x in (fa, fb, fm))
        return float(np.sum(a[ta][lab_of_cell] * b[tb] * mm[tm]))
    out = {}
    n = 3
    for f in range(3):
        tot = 0.0
        others = [x for x in range(3) if x != f]
        for r in range(3):
            wt = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
            for Sx in itertools.combinations(others, r):
                lo = [1 if x in Sx else 0 for x in range(3)]
                hi = list(lo); hi[f] = 1
                tot += wt * (Dval(*hi) - Dval(*lo))
        out[('lab_composition', 'topic_composition', 'within')[f]] = tot
    d0, d1 = Dval(0, 0, 0), Dval(1, 1, 1)
    out['D0'], out['D1'], out['total'] = d0, d1, d1 - d0
    # fixed panel: labs present in both years
    both = (La[t0] > 0) & (La[t1] > 0)
    pm = {t: float(S[t][both[lab_of_cell]].sum() / W[t][both[lab_of_cell]].sum()) for t in years}
    out['fixed_panel_change'] = pm[t1] - pm[t0]
    out['panel_labs'] = int(both.sum())
    out['panel_weight_share'] = {str(t): float(W[t][both[lab_of_cell]].sum() / W[t].sum()) for t in years}
    return out


def cmd_t2(a):
    pl = t2_data()
    labs, lab_c = np.unique(pl['lab'].to_numpy(), return_inverse=True)
    sub_c = pd.factorize(pl['subfield'])[0]
    cell_key = lab_c.astype(np.int64) * (sub_c.max() + 1) + sub_c
    cu, cell_c = np.unique(cell_key, return_inverse=True)
    lab_of_cell = (cu // (sub_c.max() + 1)).astype(int)
    ncell, nlab = len(cu), len(labs)
    yr = pl['year'].to_numpy()
    d = pl['d_field'].to_numpy(float); w = pl['w'].to_numpy(float)
    ai = pl['ai_share_main'].to_numpy(float)
    log(t2_rows=len(pl), labs=nlab, cells=ncell, subfields=int(sub_c.max() + 1))

    def periods(sets, mult):
        W, S, AI = {}, {}, {}
        for t, ys in sets.items():
            m = np.isin(yr, ys)
            ww = w[m] * mult[lab_c[m]]
            W[t] = np.bincount(cell_c[m], weights=ww, minlength=ncell)
            S[t] = np.bincount(cell_c[m], weights=ww * d[m], minlength=ncell)
            okm = np.isfinite(ai[m])
            AI[t] = float(np.sum(ww[okm] * ai[m][okm]) / np.sum(ww[okm])) if okm.any() else np.nan
        return W, S, AI

    dose_D = load('abs:specter2_proximity')
    dose_lab_to_all = pd.Series(np.arange(nlab), index=labs)
    dose_map = dose_lab_to_all.reindex(dose_D.labs).to_numpy()      # dose-data lab index -> T2 lab index
    assert not np.isnan(dose_map).any()
    dose_map = dose_map.astype(int)

    def one(mult, withdose=True):
        r = {}
        for name, sets in (('end', {0: [2016], 1: [2025]}), ('window', {0: [2016, 2017, 2018], 1: [2023, 2024, 2025]})):
            W, S, AI = periods(sets, mult)
            ss = shift_share(None, lab_of_cell, W, S, (0, 1), ncell, nlab)
            ss['ai_share_t0'], ss['ai_share_t1'] = AI[0], AI[1]
            ss['d_ai'] = AI[1] - AI[0]
            r[name] = ss
        if withdose:
            dmult = mult[dose_map][dose_D.lab]
            r['dose_raw_base'] = beta(dose_D, dmult, POST, ykey='raw')
            r['dose_raw_adj'] = beta(dose_D, dmult, POST, ykey='raw', topic=True, expo=True, panel=True)
            r['dose_raw_adj_wording'] = beta(dose_D, dmult, POST, ykey='raw', topic=True, expo=True, panel=True, wording=True)
        return r

    ones = np.ones(nlab)
    pt = one(ones)
    # yearly series
    ser = {}
    for y in range(2016, 2026):
        m = yr == y
        ser[str(y)] = dict(mean_d_field=float(np.sum(w[m] * d[m]) / np.sum(w[m])), mean_ai=float(np.nansum(w[m] * ai[m]) / np.sum(w[m][np.isfinite(ai[m])])),
                           rows=int(m.sum()), labs=int(len(np.unique(lab_c[m]))))
    log(point=pt['end'], dose=(pt['dose_raw_base'], pt['dose_raw_adj']))

    def flat2(r):
        o = {}
        for name in ('end', 'window'):
            for k, v_ in r[name].items():
                if isinstance(v_, (int, float)):
                    o[f'{name}_{k}'] = v_
            o[f'{name}_ai_dose_base'] = r['dose_raw_base'] * (r[name]['d_ai'] * 10)
            o[f'{name}_ai_dose_adj'] = r['dose_raw_adj'] * (r[name]['d_ai'] * 10)
            o[f'{name}_ai_dose_adj_wording'] = r['dose_raw_adj_wording'] * (r[name]['d_ai'] * 10)
        o['dose_raw_base'], o['dose_raw_adj'], o['dose_raw_adj_wording'] = r['dose_raw_base'], r['dose_raw_adj'], r['dose_raw_adj_wording']
        return o

    pf = flat2(pt)
    draws = []
    rng = np.random.default_rng(SEED)
    t0 = time.time()
    for i in range(a.boot):
        mult = rng.multinomial(nlab, np.full(nlab, 1.0 / nlab)).astype(float)
        draws.append(flat2(one(mult)))
        if (i + 1) % 20 == 0:
            log(draws=i + 1, minutes=round((time.time() - t0) / 60, 1))
    ci = {k: pct([d_[k] for d_ in draws]) for k in pf}
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), boot=a.boot, rows=int(len(pl)), labs=int(nlab), cells=int(ncell),
               topic_unit='OpenAlex subfield (235 in the table; papers without one: one cell)', point=pt, flat=pf, ci=ci, series=ser,
               note='shift-share cells = lab x OpenAlex subfield; weights 1/n_labs; mean d_field of the abstract space (original wording)')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 't2.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote='t2', end_total=pf['end_total'], ci=ci['end_total'])


# ------------------------------------------------------------------ T2 density-matched (coordinator follow-up 2026-12-01)
def fixed_pool_dfield(sub, V, N, rng):
    """d_field with every year's candidate pool cut to N randomly drawn papers of that year (the same rule as labrel.field_and_novelty otherwise:
    mean distance to the 10 nearest candidates sharing no lab with the query; queries are every paper of the year)."""
    labsets = sub['labs'].map(frozenset).to_numpy()
    years = sub['year'].to_numpy()
    rows = sub['r'].to_numpy()
    out = np.full(len(sub), np.nan, np.float32)
    for y in range(LR.FIRST, LR.LAST + 1):
        iy = np.nonzero(years == y)[0]
        pool = rng.choice(iy, size=N, replace=False) if len(iy) > N else iy
        Q, B = V[rows[iy]], V[rows[pool]]
        lq, lb = labsets[iy], labsets[pool]

        def excl(qi, cand, lq=lq, lb=lb):
            return np.array([bool(lq[qi] & lb[c]) for c in cand])
        out[iy] = 1.0 - LR.topk_mean_sim(Q, B, LR.K_FIELD, exclude=excl)
    return out


def t2_split(pl, d):
    """Shift-share (end years and windows) of the weighted mean of d over the rows of pl (lab x subfield cells, weights 1/n_labs)."""
    lab_c = pd.factorize(pl['lab'])[0]
    sub_c = pd.factorize(pl['subfield'])[0]
    cu, cell_c = np.unique(lab_c.astype(np.int64) * (sub_c.max() + 1) + sub_c, return_inverse=True)
    lab_of_cell = (cu // (sub_c.max() + 1)).astype(int)
    ncell, nlab = len(cu), lab_c.max() + 1
    yr, w = pl['year'].to_numpy(), pl['w'].to_numpy(float)
    ok = np.isfinite(d)
    res = {}
    for name, sets in (('end', {0: [2016], 1: [2025]}), ('window', {0: [2016, 2017, 2018], 1: [2023, 2024, 2025]})):
        W, S = {}, {}
        for t, ys in sets.items():
            m = np.isin(yr, ys) & ok
            W[t] = np.bincount(cell_c[m], weights=w[m], minlength=ncell)
            S[t] = np.bincount(cell_c[m], weights=w[m] * d[m], minlength=ncell)
        res[name] = shift_share(None, lab_of_cell, W, S, (0, 1), ncell, nlab)
    return res


_DD = {}


def _density_draw(seed):
    sub, V, N, pl, lp = _DD['sub'], _DD['V'], _DD['N'], _DD['pl'], _DD['lp']
    rng = np.random.default_rng(seed)
    d = fixed_pool_dfield(sub, V, N, rng)
    dk = pd.Series(d, index=sub['k'].to_numpy())
    dk = dk[~dk.index.duplicated()]
    pl2 = pl
    t2 = t2_split(pl2, pl2['k'].map(dk).to_numpy(float))
    x = lp[['k', 'lab', 'year', 'ai_share_main', 'w', 'pre']].copy()
    x['d_field'] = x['k'].map(dk).to_numpy(float)
    x['z_field_lab'] = LR.standardise_within_lab(x, 'd_field', x['pre'], LR.MIN_PRE)
    fit = LR.dose_fit(x, 'z_field_lab', POST)
    raw = LR.dose_fit(x, 'd_field', POST)
    yrmean = {int(y): float(np.average(g['d_field'][g['d_field'].notna()], weights=g['w'][g['d_field'].notna()])) for y, g in x.groupby('year')}
    return dict(t2=t2, dose_z=fit['ai_per_10pts']['b'], dose_z_n=fit['n'], dose_raw=raw['ai_per_10pts']['b'], yearly_mean_measure_rows=yrmean)


def cmd_t2density(a):
    df = LR.papers()
    idx, V = LR.space('abs:specter2_proximity', df)
    if len(idx) < 240000:
        raise SystemExit(f'abstract space covers only {len(idx)} papers (expected ~256k): school containers missing')
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    counts = sub.groupby('year').size()
    N = int(counts.min())
    log(pool_by_year=counts.to_dict(), N=N, draws=a.boot)
    pl = t2_data()
    lp = pd.read_parquet(LR.OUT / 'measures_abs_specter2_proximity.parquet', columns=['k', 'lab', 'year', 'ai_share_main', 'w', 'pre'])
    _DD.update(sub=sub, V=V, N=N, pl=pl, lp=lp)
    draws = []
    with mp.get_context('fork').Pool(a.procs) as pool:
        for i, r in enumerate(pool.imap(_density_draw, [SEED + 1000 + i for i in range(a.boot)], chunksize=1)):
            draws.append(r)
            log(draw=i + 1)
    def agg(get):
        v = np.array([get(r) for r in draws], float)
        return dict(mean=float(v.mean()), sd=float(v.std(ddof=1)), lo=float(np.percentile(v, 2.5)), hi=float(np.percentile(v, 97.5)))
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), draws=a.boot, pool_size=N, pool_by_year={str(k): int(v) for k, v in counts.items()},
               note='candidate pool of each year cut to N papers (the smallest year); queries stay every paper; draw spread only (labs not resampled)',
               t2={nm: {k: agg(lambda r, nm=nm, k=k: r['t2'][nm][k]) for k in ('total', 'within', 'lab_composition', 'topic_composition', 'D0', 'D1', 'fixed_panel_change')}
                   for nm in ('end', 'window')},
               dose_z=agg(lambda r: r['dose_z']), dose_raw=agg(lambda r: r['dose_raw']), dose_z_n=draws[0]['dose_z_n'],
               yearly_mean=agg_years(draws))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 't2_density.json').write_text(json.dumps(out, indent=1, default=float))
    log(wrote='t2_density', end_total=out['t2']['end']['total'], dose=out['dose_z'])


def agg_years(draws):
    return {str(y): float(np.mean([r['yearly_mean_measure_rows'][y] for r in draws])) for y in draws[0]['yearly_mean_measure_rows']}


def cmd_merge(a):
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), t1={}, t2=None)
    for sp in ('abs:specter2_proximity', 'ft_specter2', 'cites'):
        f = OUT / f't1_{LR.safe(sp)}.json'
        if f.exists():
            out['t1'][sp] = json.loads(f.read_text())
    if (OUT / 't2.json').exists():
        out['t2'] = json.loads((OUT / 't2.json').read_text())
    if (OUT / 't2_density.json').exists():
        out['t2_density'] = json.loads((OUT / 't2_density.json').read_text())
    (OUT / 'decomp.json').write_text(json.dumps(out, indent=1))
    log(wrote=str(OUT / 'decomp.json'), spaces=list(out['t1']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['t1', 't2', 't2density', 'merge'])
    ap.add_argument('--space', default='abs:specter2_proximity')
    ap.add_argument('--boot', type=int, default=200)
    ap.add_argument('--procs', type=int, default=8)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
