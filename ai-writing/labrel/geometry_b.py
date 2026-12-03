"""S1 part B: how does own-lab drift happen? Channels of the E1 AI-dose slope, direction of the drift, persistence.

  geometry_b.py build                  paper-lab table with every channel -> OUT/b_rows.parquet
  geometry_b.py shapley [--boot B]     Shapley / sequential decomposition of the E1 slope (topic, people, collaboration, wording), strata,
                                       paper-vs-lab-level (Mundlak) split, variance decomposition -> OUT/b_shapley.json
  geometry_b.py direction              cosine of each drift vector (tangent at the lab centroid) with the year centre, the LLM-topic centre and the co-author lab's centroid -> OUT/b_direction.json
  geometry_b.py persist                do labs follow their AI-heavy papers (leading edge) or do those papers stay outliers (excursions) -> OUT/b_persist.json

E1 outcome = labrel z_lab (distance to the lab's 2016-22 centroid in lab SDs) from measures_abs_specter2_proximity.parquet; wording = the same outcome in the all-AI-rewritten space.
Slope = per +10 pts detector AI share, lab + year FE, weights 1/n_labs, post = 2023-25; a covariate set or an outcome swap is an ADJUSTMENT; the Shapley value of a
component is its average removal of the slope over all subsets of the others (decomp.py convention). Intervals: lab bootstrap (labs are row multipliers).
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry_common as G  # noqa: E402
import geometry_a as GA  # noqa: E402
import labrel as LR  # noqa: E402

log = G.log
AUTH = LR.OUT / 'seed' / 'authors.parquet'
LINKS = LR.OUT / 'students' / 'links.parquet'
INDUSTRY = LR.OUT / 'target' / 'industry' / 'industry_all.parquet'
ROWS = G.OUT / 'b_rows.parquet'
MIN_ABSENT_YEAR = 2018      # an author first seen before this is not "new" (left censoring: the panel starts 2016)


# ------------------------------------------------------------------ build the row table
def cmd_build(a):
    sub, V = G.load_space('abs')
    pr = G.pairs(sub)
    ms = {}
    for key in ('abs', 'allai', 'cites'):
        m = pd.read_parquet(LR.OUT / f'measures_{LR.safe(G.SPACES[key])}.parquet', columns=['k', 'lab', 'z_lab', 'd_lab', 'pre'])
        ms[key] = m.rename(columns={'z_lab': 'z_' + key, 'd_lab': 'd_' + key})
    pr = pr.merge(ms['abs'][['k', 'lab', 'z_abs', 'd_abs']], on=['k', 'lab'], how='left')
    pr = pr.merge(ms['allai'][['k', 'lab', 'z_allai', 'd_allai']], on=['k', 'lab'], how='left')
    pr = pr.merge(ms['cites'][['k', 'lab', 'z_cites']], on=['k', 'lab'], how='left')
    # authors: first year of every (lab, author) over all of the lab's papers (also papers without an abstract vector)
    allp = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'paper_id', 'year', 'labs', 'oa'])
    allp = allp[allp['year'].between(2016, 2025)]
    allp['labs'] = allp['labs'].map(json.loads)
    au = pd.read_parquet(AUTH)
    allp = allp.merge(au, on='k', how='left')
    allp = allp[allp['authors'].notna()]
    allp['first_author'] = allp['authors'].map(lambda x: x[0] if len(x) else None)
    ex = allp.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    ea = ex[['k', 'lab', 'year', 'authors']].explode('authors').dropna().rename(columns={'authors': 'aid'})
    fy = ea.groupby(['lab', 'aid'])['year'].min().rename('fy')
    npap = ea.groupby(['lab', 'aid'])['k'].nunique().rename('npap')
    ea = ea.join(fy, on=['lab', 'aid']).join(npap, on=['lab', 'aid'])
    ea['new'] = (ea['fy'] >= MIN_ABSENT_YEAR) & (ea['fy'] >= ea['year'] - 2)
    ea['once'] = ea['npap'] == 1
    agg = ea.groupby(['k', 'lab']).agg(n_auth=('aid', 'size'), new_share=('new', 'mean'), once_share=('once', 'mean')).reset_index()
    fa = ex[['k', 'lab', 'first_author']].dropna().merge(fy.reset_index().rename(columns={'aid': 'first_author'}), on=['lab', 'first_author'], how='left')
    fa = fa.merge(ex[['k', 'lab', 'year']].drop_duplicates(), on=['k', 'lab'])
    fa['new_first'] = ((fa['fy'] >= MIN_ABSENT_YEAR) & (fa['fy'] >= fa['year'] - 2)).astype(float)
    fa['first_years'] = (fa['year'] - fa['fy']).clip(0, 8)
    pr = pr.merge(agg, on=['k', 'lab'], how='left').merge(fa[['k', 'lab', 'new_first', 'first_years']], on=['k', 'lab'], how='left')
    pr['has_authors'] = pr['new_first'].notna()
    # student role of the first author where the roster knows it
    lk = pd.read_parquet(LINKS, columns=['lab', 'paper_id', 'pos', 'role'])
    lk['k'] = lk['paper_id'].str.replace('oa:', '', regex=False)
    first = lk[lk['pos'] == 1].drop_duplicates(['k', 'lab'])
    pr = pr.merge(first[['k', 'lab', 'role']].rename(columns={'role': 'first_role'}), on=['k', 'lab'], how='left')
    pr['first_phd'] = (pr['first_role'] == 'phd').astype(float)
    # company collaboration (public OpenAlex snapshot rows with a company-affiliated author) and cross-lab papers
    ind = pd.read_parquet(INDUSTRY, columns=['w', 'n_auth', 'n_comp_auth']).drop_duplicates('w')
    ind['k'] = 'W' + ind['w'].astype(str)
    ind['company_share'] = ind['n_comp_auth'] / ind['n_auth'].clip(lower=1)
    pr = pr.merge(ind[['k', 'company_share']], on='k', how='left')
    pr['company_any'] = (pr['company_share'].fillna(0) > 0).astype(float)
    pr['company_share'] = pr['company_share'].fillna(0.0)
    pr['cross_lab'] = (pr['nl'] > 1).astype(float)
    for c in ('new_share', 'once_share'):
        pr[c] = pr[c].fillna(pr.loc[pr['has_authors'], c].mean())
    pr['new_first'] = pr['new_first'].fillna(0.0); pr['first_years'] = pr['first_years'].fillna(pr['first_years'].mean())
    pr.to_parquet(ROWS, index=False)
    log(rows=len(pr), with_authors=float(pr['has_authors'].mean()), new_first=float(pr['new_first'].mean()), first_phd=float(pr['first_phd'].mean()),
        company=float(pr['company_any'].mean()), cross_lab=float(pr['cross_lab'].mean()))


# ------------------------------------------------------------------ regression engine (decomp.beta, with covariates and several regressors)
class D:
    pass


COVS = dict(people=['new_first', 'new_share', 'first_years'], collab=['cross_lab', 'once_share', 'company_share'])
COMPS = ['topic', 'people', 'collab', 'wording']
NAMES = dict(topic='Topic switch (OpenAlex topic FE + no language-model titles)', people='People (new first author, new-author share, first author tenure)',
             collab='Collaboration (cross-lab paper, one-time co-author share, company co-author share)', wording='Wording (all-AI-rewritten abstracts)')


def load_rows(years=range(2019, 2026), space='abs'):
    r = pd.read_parquet(ROWS)
    need = r['z_cites'].notna() if space == 'cites' else (r['z_abs'].notna() & r['z_allai'].notna())
    r = r[r['year'].isin(list(years)) & r['ai'].notna() & need & r['topic_id'].notna()].reset_index(drop=True)
    d = D()
    d.df = r
    d.lab = pd.factorize(r['lab'])[0]; d.labs = pd.factorize(r['lab'])[1]
    d.topic = pd.factorize(r['topic_id'])[0]
    d.year = r['year'].to_numpy()
    d.ai10 = r['ai'].to_numpy(float) * 10
    d.w = r['w'].to_numpy(float)
    d.llm = r['llm'].to_numpy(bool)
    d.y = {'abs': r['z_cites'].to_numpy(float) if space == 'cites' else r['z_abs'].to_numpy(float)}
    if space == 'abs':
        d.y['allai'] = r['z_allai'].to_numpy(float)
    d.space = space
    d.comps = COMPS if space == 'abs' else [c for c in COMPS if c != 'wording']
    d.cov = {c: r[c].to_numpy(float) for c in sum(COVS.values(), [])}
    d.ly = pd.factorize(r['lab'] + '|' + r['year'].astype(str))[0]
    # Mundlak split of the AI share: weighted lab-year mean and the deviation from it
    num = np.bincount(d.ly, weights=d.w * d.ai10); den = np.bincount(d.ly, weights=d.w)
    d.ai_b = (num / den)[d.ly]
    d.ai_w = d.ai10 - d.ai_b
    d.rows = len(r)
    log(rows=d.rows, labs=len(d.labs), post=int(np.isin(d.year, G.POST_YEARS).sum()))
    return d


def _ind(codes, ng):
    return sps.csr_matrix((np.ones(len(codes)), (np.arange(len(codes)), codes)), shape=(len(codes), ng))


def reg(d, mult, years, reg_cols=('ai10',), topic=False, people=False, collab=False, wording=False, ret='b'):
    """Coefficients on reg_cols (names among ai10, ai_w, ai_b) of  z ~ regressors + year dummies [+ covariates] with lab FE [+ topic FE]."""
    m = np.isin(d.year, years) & (mult > 0)
    if topic:
        m &= ~d.llm
    if m.sum() < 500:
        return np.full(len(reg_cols), np.nan)
    idx = np.nonzero(m)[0]
    y = d.y['allai' if wording else 'abs'][idx]
    yr, lab, mu, w = d.year[idx], d.lab[idx], mult[idx], d.w[idx]
    cols = [getattr(d, c)[idx] for c in reg_cols]
    ys = sorted(set(yr.tolist()))
    cols += [(yr == t).astype(float) for t in ys[1:]]
    for flag, key in ((people, 'people'), (collab, 'collab')):
        if flag:
            cols += [d.cov[c][idx] for c in COVS[key]]
    X = np.column_stack([y] + cols)
    lc = np.unique(lab, return_inverse=True)[1]
    groups = [_ind(lc, lc.max() + 1)]
    if topic:
        tc = np.unique(d.topic[idx], return_inverse=True)[1]
        groups.append(_ind(tc, tc.max() + 1))
    groups = [(Gm, Gm.T @ mu) for Gm in groups]
    for _ in range(1 if len(groups) == 1 else 40):
        before = X.copy() if len(groups) > 1 else None
        for Gm, den in groups:
            X = X - Gm @ ((Gm.T @ (X * mu[:, None])) / np.maximum(den, 1e-12)[:, None])
        if before is not None and np.abs(X - before).max() < 1e-9:
            break
    ww = w * mu
    Y, R = X[:, 0], X[:, 1:]
    keep = R.std(0) > 1e-9
    nk = len(reg_cols)
    A = (R[:, keep].T * ww) @ R[:, keep]
    b = np.linalg.pinv(A) @ ((R[:, keep].T * ww) @ Y)
    out = np.full(nk, np.nan)
    kk = np.nonzero(keep)[0]
    for j in range(nk):
        if j in kk:
            out[j] = b[list(kk).index(j)]
    if ret == 'var':       # weighted variance of each regressor after the fixed effects (for the within / between split)
        return np.array([np.average(R[:, j] ** 2, weights=ww) for j in range(nk)]), out
    return out


def all_values(d, mult):
    out = {}
    for r in range(len(COMPS) + 1):
        for S in itertools.combinations(COMPS, r):
            f = {c: (c in S) for c in COMPS}
            out[frozenset(S)] = (reg(d, mult, G.POST_YEARS, **f)[0], reg(d, mult, G.PLAC_YEARS, **f)[0])
    return out


def shapley(v, j):
    n = len(COMPS)
    phi = {}
    for i in COMPS:
        others = [c for c in COMPS if c != i]
        tot = 0.0
        for r in range(len(others) + 1):
            wt = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
            for S in itertools.combinations(others, r):
                S = frozenset(S)
                tot += wt * (v[S][j] - v[S | {i}][j])
        phi[i] = tot
    return phi, v[frozenset(COMPS)][j]


def summarise(v):
    ph, res = shapley(v, 0)
    pp, resp = shapley(v, 1)
    base, basep = v[frozenset()]
    o = dict(base_post=base, base_placebo=basep, full_post=res, full_placebo=resp, share_residual=res / base)
    for c in COMPS:
        o['phi_' + c] = ph[c]; o['share_' + c] = ph[c] / base; o['phi_placebo_' + c] = pp[c]
    return o


_G = {}


def _draw(seed):
    d = _G['d']
    rng = np.random.default_rng(seed)
    nl = len(d.labs)
    cnt = rng.multinomial(nl, np.full(nl, 1.0 / nl)).astype(float)
    mult = cnt[d.lab]
    v = all_values(d, mult)
    o = summarise(v)
    # sequential (order: topic, people, collaboration, wording) and the Mundlak split
    seq, S = {}, set()
    prev = v[frozenset()][0]
    for c in COMPS:
        S.add(c)
        cur = v[frozenset(S)][0]
        seq[c] = prev - cur
        prev = cur
    for c in COMPS:
        o['seq_' + c] = seq[c]; o['seqshare_' + c] = seq[c] / v[frozenset()][0]
    var, b = reg(d, mult, G.POST_YEARS, reg_cols=('ai_w', 'ai_b'), ret='var')
    o.update(b_within=b[0], b_between=b[1], share_var_within=var[0] / (var[0] + var[1]))
    o['slope_share_within'] = var[0] * b[0] / (var[0] * b[0] + var[1] * b[1])
    return o


def pct(x):
    a = np.asarray([v for v in x if np.isfinite(v)])
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if len(a) else [None, None]


def cmd_shapley(a):
    global COMPS
    d = load_rows(space=a.space)
    COMPS = list(d.comps)
    ones = np.ones(d.rows)
    t0 = time.time()
    v = all_values(d, ones)
    s = summarise(v)
    log(point=round(time.time() - t0, 1), base=s['base_post'], full=s['full_post'])
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), rows_post=int(np.isin(d.year, G.POST_YEARS).sum()), labs=int(len(d.labs)), boot=a.boot,
               components=COMPS, names=NAMES, v={'+'.join(sorted(S)) or 'none': dict(post=x[0], placebo=x[1]) for S, x in v.items()}, point=s)
    # sensitivity: single adjustments and Mundlak at the point
    sens = {}
    for c in COMPS:
        f = {k: (k == c) for k in COMPS}
        sens['only_' + c] = reg(d, ones, G.POST_YEARS, **f)[0]
    var, b = reg(d, ones, G.POST_YEARS, reg_cols=('ai_w', 'ai_b'), ret='var')
    sens['mundlak'] = dict(b_within=b[0], b_between=b[1], share_var_within=float(var[0] / (var[0] + var[1])), slope_share_within=float(var[0] * b[0] / (var[0] * b[0] + var[1] * b[1])))
    df = d.df
    post = df[df['year'].isin(G.POST_YEARS)]
    ly = post.groupby(['lab', 'year'])
    sens['ai_variance'] = dict(total=float(np.average((post['ai'] - np.average(post['ai'], weights=post['w'])) ** 2, weights=post['w'])),
                               within_lab_year_share=float(np.average((post['ai'] - ly['ai'].transform('mean')) ** 2, weights=post['w']) / max(np.average((post['ai'] - post['ai'].mean()) ** 2, weights=post['w']), 1e-12)))
    zc = 'z_cites' if a.space == 'cites' else 'z_abs'
    sens['z_variance_within_lab_year_share'] = float(np.average((post[zc] - ly[zc].transform('mean')) ** 2, weights=post['w']) / np.average((post[zc] - post[zc].mean()) ** 2, weights=post['w']))
    res['sens'] = sens
    # strata: the E1 slope inside each kind of paper (lab + year FE), and the share of AI-heavy papers each kind holds
    strata = {}
    pm = df['year'].isin(G.POST_YEARS)
    defs = {'first author new to lab (<=2 yrs)': df['new_first'] > 0, 'first author established': (df['new_first'] == 0) & df['has_authors'],
            'first author a roster PhD student': df['first_phd'] > 0, 'first author not a roster PhD student': (df['first_phd'] == 0) & df['has_authors'],
            'cross-lab paper': df['cross_lab'] > 0, 'single-lab paper': df['cross_lab'] == 0,
            'company co-author': df['company_any'] > 0, 'no company co-author': df['company_any'] == 0}
    for nm, msk in defs.items():
        q = df[msk.to_numpy() & pm.to_numpy()].rename(columns={'ai': 'ai_share_main', ('z_cites' if a.space == 'cites' else 'z_abs'): 'zz'}).assign(topic=lambda x: x['topic_id'])
        heavy = q['ai_share_main'] >= 0.25
        strata[nm] = dict(n=int(len(q)), share_of_all_post=float(len(q) / pm.sum()), mean_ai=float(np.average(q['ai_share_main'], weights=q['w'])),
                          share_of_ai_heavy_papers=float(heavy.sum() / (df.loc[pm.to_numpy(), 'ai'] >= 0.25).sum()),
                          z_lab_mean=float(np.average(q['zz'], weights=q['w'])),
                          fit=LR.dose_fit(q, 'zz', G.POST_YEARS), fit_topic_fe=LR.dose_fit(q, 'zz', G.POST_YEARS, fe=('lab', 'topic')))
    res['strata'] = strata
    # bootstrap
    _G['d'] = d
    seeds = [G.SEED + i for i in range(a.boot)]
    t0 = time.time()
    draws = []
    with mp.get_context('fork').Pool(a.procs) as pool:
        for i, r in enumerate(pool.imap(_draw, seeds, chunksize=1)):
            draws.append(r)
            if (i + 1) % 20 == 0:
                log(draws=i + 1, minutes=round((time.time() - t0) / 60, 1))
    res['ci'] = {k: pct([x[k] for x in draws]) for k in draws[0]}
    res['boot_point'] = {k: float(np.nanmean([x[k] for x in draws])) for k in draws[0]}
    (G.OUT / ('b_shapley.json' if a.space == 'abs' else f'b_shapley_{a.space}.json')).write_text(json.dumps(res, indent=1, default=float))
    log(wrote='b_shapley', base=s['base_post'], ci=res['ci']['base_post'])


# ------------------------------------------------------------------ direction of the drift
def basis_r2(v, B):
    """Share of |v|^2 on the span of the rows of B (n, k, d): least squares by the normal equations with a small ridge."""
    Gm = np.einsum('nkd,njd->nkj', B, B) + 1e-6 * np.eye(B.shape[1])[None]
    rhs = np.einsum('nkd,nd->nk', B, v)
    c = np.linalg.solve(Gm, rhs[..., None])[..., 0]
    return (c * rhs).sum(1) / np.maximum((v * v).sum(1), 1e-18)


def direction_rows(sub, V, pr, years, pre_years, min_pre, label):
    ycent = G.year_centroids(sub, V)
    llm_c = {int(y): G.unit(V[g['r'].to_numpy()].mean(0)) for y, g in sub[sub['llm']].groupby('year') if len(g) >= 20}
    labs, L = G.lab_centroids(pr, V, pre_years, min_pre)
    lab_pos = {l: i for i, l in enumerate(labs)}
    q = pr[pr['year'].isin(years) & pr['lab'].isin(set(labs)) & pr['ai'].notna()].reset_index(drop=True)
    q = q[q['year'].isin(list(llm_c))].reset_index(drop=True)
    li = np.array([lab_pos[l] for l in q['lab']])
    out = {c: np.full(len(q), np.nan) for c in ('cos_c', 'cos_m', 'cos_co', 'r2_cm', 'r2_cmo', 'cos_cm_axes', 'theta2')}
    CH = 20000
    for s in range(0, len(q), CH):
        sl = slice(s, s + CH)
        X = V[q['r'].to_numpy()[sl]]
        Ls = L[li[sl]]
        vx, th = GA.logmap(X, Ls)
        vc, _ = GA.logmap(np.stack([ycent[int(y)] for y in q['year'].to_numpy()[sl]]).astype(np.float32), Ls)
        vm, _ = GA.logmap(np.stack([llm_c[int(y)] for y in q['year'].to_numpy()[sl]]).astype(np.float32), Ls)
        nx = np.linalg.norm(vx, axis=1) + 1e-12
        out['theta2'][sl] = nx ** 2
        out['cos_c'][sl] = (vx * vc).sum(1) / nx / np.linalg.norm(vc, axis=1)
        out['cos_m'][sl] = (vx * vm).sum(1) / nx / np.linalg.norm(vm, axis=1)
        out['cos_cm_axes'][sl] = (vc * vm).sum(1) / np.linalg.norm(vc, axis=1) / np.linalg.norm(vm, axis=1)
        out['r2_cm'][sl] = basis_r2(vx, np.stack([vc, vm], 1))
    # co-author labs: for papers in several labs, the tangent direction from this lab's centroid to each other lab's centroid (mean)
    q['nl'] = q['nl']
    cross = q[q['nl'] > 1]
    other_map = pr[pr['k'].isin(set(cross['k']))].groupby('k')['lab'].apply(list)
    rows_i, vco = [], []
    for i, (k, lab) in zip(cross.index, zip(cross['k'], cross['lab'])):
        oth = [o for o in other_map.get(k, []) if o != lab and o in lab_pos]
        if not oth:
            continue
        Lo = L[[lab_pos[o] for o in oth]]
        v, _ = GA.logmap(Lo, np.repeat(L[lab_pos[lab]][None], len(oth), 0))
        rows_i.append(i); vco.append(v.mean(0))
    if rows_i:
        ri = np.array(rows_i)
        vco = np.asarray(vco)
        X = V[q.loc[ri, 'r'].to_numpy()]
        vx, _ = GA.logmap(X, L[li[ri]])
        vc, _ = GA.logmap(np.stack([ycent[int(y)] for y in q.loc[ri, 'year']]).astype(np.float32), L[li[ri]])
        vm, _ = GA.logmap(np.stack([llm_c[int(y)] for y in q.loc[ri, 'year']]).astype(np.float32), L[li[ri]])
        out['cos_co'][ri] = (vx * vco).sum(1) / (np.linalg.norm(vx, axis=1) + 1e-12) / (np.linalg.norm(vco, axis=1) + 1e-12)
        for s in range(0, len(ri), 10000):
            sl = slice(s, s + 10000)
            out['r2_cmo'][ri[sl]] = basis_r2(vx[sl], np.stack([vc[sl], vm[sl], vco[sl]], 1))
        cc = np.full(len(q), np.nan); cc[ri] = (vc * vco).sum(1) / np.linalg.norm(vc, axis=1) / (np.linalg.norm(vco, axis=1) + 1e-12)
        out['cos_axes_c_co'] = cc
    for c, v in out.items():
        q[c] = v
    q['resid_cm'] = 1 - q['r2_cm']
    q['along_cm'] = q['theta2'] * q['r2_cm']          # squared drift on the span of the year centre and the LLM-topic centre
    q['perp_cm'] = q['theta2'] * (1 - q['r2_cm'])     # squared drift elsewhere
    q['which'] = label
    log(direction=label, rows=len(q), cross_rows=int(q['cos_co'].notna().sum()))
    return q


def cmd_direction(a):
    sub, V = G.load_space('abs', centre=not a.raw)
    pr = G.pairs(sub)
    rows = pd.concat([direction_rows(sub, V, pr, G.POST_YEARS, (2016, G.PRE_LAST), G.MIN_PRE, 'post'),
                      direction_rows(sub, V, pr, G.PLAC_YEARS, (2016, G.PLAC_PRE_LAST), G.MIN_PRE_PLAC, 'placebo')], ignore_index=True)
    rows['band'] = G.band_of(rows['ai'])
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), bands={}, fits={}, means={})
    cols = ['cos_c', 'cos_m', 'cos_co', 'r2_cm', 'resid_cm', 'r2_cmo', 'theta2', 'along_cm', 'perp_cm']
    sfx = '_raw' if a.raw else ''
    for part, yrs in (('post', G.POST_YEARS), ('placebo', G.PLAC_YEARS)):
        d = rows[rows['which'] == part]
        res['bands'][part] = {}
        for c in cols:
            dd = d[d[c].notna() & d['band'].notna()].copy()
            dd['band'] = dd['band'].astype(str)
            res['bands'][part][c] = GA.cluster_boot(dd, 'band', c, B=300, ref='<10%', cats=G.BAND_NAMES)
        dd = d.rename(columns={'ai': 'ai_share_main'}).assign(topic=lambda x: x['topic_id'])
        res['fits'][part] = {c: dict(lab_year=LR.dose_fit(dd, c, yrs), topic_fe=LR.dose_fit(dd[dd['topic'].notna()], c, yrs, fe=('lab', 'topic'))) for c in cols}
        res['means'][part] = dict(n=int(len(d)), n_cross=int(d['cos_co'].notna().sum()), **{c: float(d[c].mean()) for c in cols},
                                  cos_axes_year_vs_llm=float(d['cos_cm_axes'].mean()), cos_axes_year_vs_coauthor=float(d['cos_axes_c_co'].mean()))
    rows.to_parquet(G.OUT / f'b_direction{sfx}.parquet', index=False)
    (G.OUT / f'b_direction{sfx}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote='b_direction', cos_c=res['fits']['post']['cos_c']['lab_year']['ai_per_10pts'])


# ------------------------------------------------------------------ persistence (leading edge or excursion)
def lab_follow(sub, V, pr, early, later, pre_years, min_pre, n_perm, rng, label):
    """Per lab: drift directions of the early papers weighted by their AI share (covariance with the lab's mean) against the lab's later displacement.
    stat = cos(D, e), D = unit(mean of later papers) - L, e = mean_p (ai_p - mean ai)(x_p - mean x) over the early papers. Null: ai permuted across the lab's early papers.
    gain: per early paper, d(x, L) - d(x, later centroid)."""
    labs, L = G.lab_centroids(pr, V, pre_years, min_pre)
    lab_pos = {l: i for i, l in enumerate(labs)}
    q = pr[pr['lab'].isin(set(labs))]
    rows, prow = [], []
    for lab, g in q.groupby('lab', sort=False):
        ge = g[g['year'].between(*early) & g['ai'].notna()]
        gl = g[g['year'].between(*later)]
        if len(ge) < 4 or len(gl) < 5:
            continue
        Li = L[lab_pos[lab]]
        Xe = V[ge['r'].to_numpy()]
        a_ = ge['ai'].to_numpy(float)
        if a_.std() < 1e-9:
            continue
        cl = G.unit(V[gl['r'].to_numpy()].mean(0))
        Dv = cl - Li
        Dn = np.linalg.norm(Dv)
        if Dn < 1e-9:
            continue
        def stat(av):
            e = ((av - av.mean())[:, None] * (Xe - Xe.mean(0))).mean(0)
            ne = np.linalg.norm(e)
            return float(Dv @ e / (Dn * ne)) if ne > 0 else 0.0
        s0 = stat(a_)
        nullv = np.array([stat(rng.permutation(a_)) for _ in range(n_perm)])
        rows.append(dict(lab=lab, stat=s0, null_mean=float(nullv.mean()), null_sd=float(nullv.std()), excess=s0 - float(nullv.mean()), n_early=len(ge), n_later=len(gl),
                         disp=float(Dn), ai_sd=float(a_.std()), ai_mean=float(a_.mean())))
        gain = (1 - Xe @ Li) - (1 - Xe @ cl)
        prow.append(pd.DataFrame(dict(lab=lab, k=ge['k'].to_numpy(), year=ge['year'].to_numpy(), ai=a_, w=ge['w'].to_numpy(), gain=gain, d_lab=1 - Xe @ Li,
                                       topic=ge['topic_id'].to_numpy(), llm=ge['llm'].to_numpy())))
    return pd.DataFrame(rows), (pd.concat(prow, ignore_index=True) if prow else pd.DataFrame())


def cmd_persist(a):
    sub, V = G.load_space('abs')
    pr = G.pairs(sub)
    rng = np.random.default_rng(G.SEED)
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    for label, early, later, pre_years, min_pre, ys in (('post', (2023, 2024), (2025, 2025), (2016, 2022), G.MIN_PRE, [2023, 2024]),
                                                        ('placebo', (2019, 2020), (2022, 2022), (2016, 2018), G.MIN_PRE_PLAC, [2019, 2020])):
        labt, pap = lab_follow(sub, V, pr, early, later, pre_years, min_pre, a.perm, rng, label)
        ex = labt['excess'].to_numpy()
        bs = np.array([ex[rng.integers(0, len(ex), len(ex))].mean() for _ in range(2000)])
        zs = (labt['stat'] - labt['null_mean']) / labt['null_sd'].clip(lower=1e-9)
        r = dict(labs=int(len(labt)), mean_excess=float(ex.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                 mean_stat=float(labt['stat'].mean()), mean_null=float(labt['null_mean'].mean()), share_labs_positive_excess=float((ex > 0).mean()),
                 mean_z=float(zs.mean()), share_z_gt_2=float((zs > 2).mean()), early=early, later=later)
        # gain regression: paper-level, lab + year FE, with and without own drift distance as a covariate
        p = pap.rename(columns={'ai': 'ai_share_main'}).assign(w=lambda x: x['w'])
        p['lab_'] = p['lab']
        r['gain_fit'] = LR.dose_fit(p, 'gain', ys)
        r['gain_fit_topic'] = LR.dose_fit(p[p['topic'].notna()], 'gain', ys, fe=('lab', 'topic'))
        # control for the paper's own distance to L: partial it out (residualise gain on d_lab within lab-year), then fit
        pp = p.copy()
        for col in ('gain', 'd_lab'):
            pp[col + '_r'] = pp[col] - pp.groupby(['lab', 'year'])[col].transform('mean')
        slope = np.average(pp['gain_r'] * pp['d_lab_r'], weights=pp['w']) / np.average(pp['d_lab_r'] ** 2, weights=pp['w'])
        pp['gain_adj'] = pp['gain'] - slope * pp['d_lab']
        r['gain_fit_given_drift'] = LR.dose_fit(pp, 'gain_adj', ys)
        r['gain_vs_drift_slope'] = float(slope)
        res[label] = r
        labt.to_parquet(G.OUT / f'b_persist_labs_{label}.parquet', index=False)
        log(persist=label, labs=len(labt), excess=r['mean_excess'], ci=[r['lo'], r['hi']], gain=r['gain_fit'] and r['gain_fit']['ai_per_10pts']['b'])
    (G.OUT / 'b_persist.json').write_text(json.dumps(res, indent=1, default=float))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'shapley', 'direction', 'persist'])
    ap.add_argument('--boot', type=int, default=200)
    ap.add_argument('--procs', type=int, default=16)
    ap.add_argument('--perm', type=int, default=100)
    ap.add_argument('--raw', action='store_true')
    ap.add_argument('--space', default='abs')
    a = ap.parse_args()
    G.OUT.mkdir(parents=True, exist_ok=True)
    {'build': cmd_build, 'shapley': cmd_shapley, 'direction': cmd_direction, 'persist': cmd_persist}[a.cmd](a)


if __name__ == '__main__':
    main()
