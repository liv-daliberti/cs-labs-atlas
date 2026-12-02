"""X4 "seed vs stray" (owner experiment 2026-12-01): does an AI-heavy paper's drift from its own lab's 2016-22 centroid lead anywhere?

SEED = the lab later follows (its later papers land near the drifted paper; the lab centroid moves toward it). SCATTER = one-offs (the lab's spread grows).
Cosine throughout, spaces as labrel.py (centred, L2-normalised); paper-lab rows weighted 1/n_labs; lab-clustered SEs; lab + year fixed effects.

  seed.py authors_chunk <i>   one OpenAlex snapshot chunk -> OUT/authors/authors-<i>.parquet (work id, author ids in order), no API
  seed.py authors_merge       -> OUT/authors.parquet (paper key k -> author id list; first author = element 0)
  seed.py follow --space S    per (paper, lab) follow-on score -> OUT/follow_<S>.parquet
  seed.py fit    --space S    regressions on the follow-on table -> OUT/fit_<S>.json
  seed.py lab    --space S    lab-level displacement vs scatter, direction test -> OUT/lab_<S>.json
  seed.py run    --space S    follow + fit + lab

Follow-on of paper p in lab L: F = L's papers dated 6-18 months (182-548 days) after p, minus p's versions (same normalised title or cosine > 0.98 in
the space) ; follow = mean of the 3 largest cosine similarities between p and F (needs >= 3 papers); baseline = the same quantity for a random other
lab paper q of p's calendar year, scored against the SAME window F (minus q's own versions), averaged over R draws; fz = (follow - baseline) / the lab's
SD of pre-paper distances (so one unit is one lab SD, as z_lab). Variants: a = any later lab paper; b = later papers whose FIRST author differs from p's
(for the baseline: from q's); c = later papers sharing no author at all with p (q). Dates: OpenAlex publication_date (k1/dates.parquet), mid-year when missing.
Far = top quartile of z_lab within (lab, year), lab-years with >= 4 scored papers. far_prior = the same with the distance taken to the centroid of
the lab's papers dated BEFORE p (>= 8 of them), so a paper's farness never depends on its own follow-ons.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'seed'
DATES = LR.OUT / 'k1' / 'dates.parquet'
LO_DAYS, HI_DAYS, TOPK, R_BASE, DUP_COS = 182, 548, 3, 5, 0.98
SEED_FIRST, SEED_LAST = pd.Timestamp('2016-07-01'), pd.Timestamp('2024-06-30')     # window end = 2025-12-31 at the latest
POST = (pd.Timestamp('2023-01-01'), pd.Timestamp('2024-07-01'))                   # seeds 2023-01 .. 2024-06
PLAC = (pd.Timestamp('2019-01-01'), pd.Timestamp('2021-07-01'))                   # seeds 2019-01 .. 2021-06: follow-ons end 2022-12
PRE = (pd.Timestamp('2017-01-01'), pd.Timestamp('2021-07-01'))
SPACES = ['abs:specter2_proximity', 'abs:specter2_proximity__allai', 'ft_specter2', 'cites']
VARIANTS = ['a', 'b', 'c']


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


# ------------------------------------------------------------------ authors (one snapshot pass, like k1.py dates)
def cmd_authors_chunk(a):
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    d = OUT / 'authors'
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f'authors-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    lat = pd.read_parquet(LR.E32 / 'papers_latest.parquet', columns=['oa'])
    want = {int(x[1:]) for x in lat['oa'].dropna() if re.match(r'^W\d+$', x)}
    idrx = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
    rows, t0 = [], time.time()
    for url, size, _ in AF.chunks()[a.i]:
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = idrx.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    w = json.loads(line)
                    ids = [((x.get('author') or {}).get('id') or '').rsplit('/', 1)[-1] for x in (w.get('authorships') or [])]
                    pr.append((int(m.group(1)), [i for i in ids if i]))
                break
            except Exception as e:  # noqa: BLE001  network or gzip error: the part restarts
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['w', 'authors']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, papers=len(rows), minutes=round((time.time() - t0) / 60, 1))


def cmd_authors_merge(a):
    fs = sorted((OUT / 'authors').glob('authors-*.parquet'))
    t = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates('w')
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'oa'])
    sc = sc[sc['oa'].fillna('').str.match(r'^W\d+$')]
    sc['w'] = sc['oa'].str[1:].astype('int64')
    t = sc.merge(t, on='w')[['k', 'authors']]
    t['authors'] = t['authors'].map(list)
    t.to_parquet(OUT / 'authors.parquet', index=False)
    log(chunks=len(fs), papers=len(t), with_authors=int((t['authors'].map(len) > 0).sum()))


# ------------------------------------------------------------------ inputs
def norm_title(s):
    return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower()).strip()


def load(space):
    """sub (papers the space covers), V, lp (paper-lab rows with z_lab) + dates, authors, titles; labs with a baseline only."""
    df = LR.papers()
    idx, V = LR.space(space, df)
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    if space.startswith('abs:'):
        assert len(sub) > 200000, f'{space}: only {len(sub)} papers; CS_ATLAS_EMBEDDINGS points at the old 9-school store'
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space)}.parquet')
    lp = lp[lp['z_lab'].notna()].copy()
    # the measures were written from the same df/space call: r must line up with this sub
    chk = sub.set_index('r')['k']
    assert (lp['k'].to_numpy() == chk.reindex(lp['r']).to_numpy()).all(), 'measures r does not match the space rows'
    dt = pd.read_parquet(DATES).set_index('k')['date']
    d = pd.to_datetime(lp['k'].map(dt), errors='coerce')
    miss = d.isna()
    lp['date_missing'] = miss
    lp['date'] = d.where(~miss, pd.to_datetime(lp['year'].astype(str) + '-07-01'))
    au = pd.read_parquet(OUT / 'authors.parquet').set_index('k')['authors']
    lp['authors'] = lp['k'].map(au)
    lp['title_n'] = lp['k'].map(sub.set_index('k')['title'].map(norm_title))
    sd = lp[lp['pre']].groupby('lab')['d_lab'].std()
    lp['sd_lab'] = lp['lab'].map(sd)
    lp = lp[lp['sd_lab'] > 0].copy()
    if os.environ.get('SEED_MAX_LABS'):          # smoke test only
        keep = lp.groupby('lab').size().sort_values(ascending=False).index[:int(os.environ['SEED_MAX_LABS'])]
        lp = lp[lp['lab'].isin(keep)].copy()
    return sub, V, lp


# ------------------------------------------------------------------ follow-on
def top3(sims, mask):
    c = np.flatnonzero(mask)
    if len(c) < TOPK:
        return np.nan
    s = sims[c]
    return float(np.partition(s, -TOPK)[-TOPK:].mean())


def lab_follow(g, V, rng):
    """Follow-on table for one lab (g: rows of lp for the lab, sorted by date). Returns per row follow/base for variants a, b, c + counts + far_prior distance."""
    n = len(g)
    X = V[g['r'].to_numpy()]
    S = X @ X.T
    t = g['date'].to_numpy('datetime64[D]').astype('int64')
    dd = t[None, :] - t[:, None]                                  # [i, j] days from i to j
    win = (dd >= LO_DAYS) & (dd <= HI_DAYS)
    tn = g['title_n'].to_numpy()
    same_t = (tn[:, None] == tn[None, :]) & (tn[:, None] != '')
    dup = same_t | (S > DUP_COS)
    np.fill_diagonal(dup, True)
    au = g['authors'].tolist()
    fa = np.array([(x[0] if isinstance(x, (list, np.ndarray)) and len(x) else '') for x in au], dtype=object)
    fa_ok = fa != ''
    same_fa = (fa[:, None] == fa[None, :]) | ~fa_ok[:, None] | ~fa_ok[None, :]   # unknown first author: not usable for variant b
    sets = [set(x) if isinstance(x, (list, np.ndarray)) else set() for x in au]
    known = np.array([len(s) > 0 for s in sets])
    share = np.zeros((n, n), bool)
    ids = {}
    for i, s in enumerate(sets):
        for a_ in s:
            ids.setdefault(a_, []).append(i)
    for lst in ids.values():
        if len(lst) > 1:
            ix = np.array(lst)
            share[np.ix_(ix, ix)] = True
    share |= ~known[:, None] | ~known[None, :]
    yr = g['year'].to_numpy()
    seeds = np.flatnonzero((g['date'] >= SEED_FIRST).to_numpy() & (g['date'] <= SEED_LAST).to_numpy())
    res = np.full((n, 3, 2), np.nan)       # [row, variant, follow/base]
    cnt = np.zeros((n, 3), int)
    for i in seeds:
        same_year = np.flatnonzero((yr == yr[i]) & (np.arange(n) != i))
        qs = rng.choice(same_year, size=min(R_BASE, len(same_year)), replace=False) if len(same_year) else np.array([], int)
        for v, bad in enumerate((None, same_fa, share)):
            m = win[i] & ~dup[i]
            if bad is not None:
                m = m & ~bad[i]
            cnt[i, v] = m.sum()
            f = top3(S[i], m)
            if np.isnan(f):
                continue
            bs = []
            for q in qs:
                mq = win[i] & ~dup[q]
                mq[q] = False
                if bad is not None:
                    mq = mq & ~bad[q]
                x = top3(S[q], mq)
                if not np.isnan(x):
                    bs.append(x)
            if bs:
                res[i, v] = (f, float(np.mean(bs)))
    # far_prior: distance to the centroid of the lab's papers dated strictly before p (>= 8 of them)
    order_t = t
    cs = np.cumsum(X, axis=0)       # rows are in date order (g sorted by date)
    first_ix = np.searchsorted(order_t, order_t, side='left')      # number of papers strictly earlier (sorted)
    dprior = np.full(n, np.nan)
    ok = first_ix >= 8
    Cs = cs[np.maximum(first_ix - 1, 0)]
    Cn = Cs / np.maximum(np.linalg.norm(Cs, axis=1, keepdims=True), 1e-12)
    dprior[ok] = 1.0 - (X[ok] * Cn[ok]).sum(1)
    out = pd.DataFrame(dict(r=g['r'].to_numpy(), lab=g['lab'].to_numpy(), dprior=dprior))
    for v, nm in enumerate(VARIANTS):
        out['f_' + nm] = res[:, v, 0]; out['b_' + nm] = res[:, v, 1]; out['n_' + nm] = cnt[:, v]
    return out


def cmd_follow(a):
    OUT.mkdir(parents=True, exist_ok=True)
    sub, V, lp = load(a.space)
    lp = lp.sort_values(['lab', 'date'], kind='stable')
    parts = []
    rng = np.random.default_rng(20261201)
    t0 = time.time()
    for n_, (lab, g) in enumerate(lp.groupby('lab', sort=False)):
        parts.append(lab_follow(g, V, rng))
        if n_ % 100 == 0:
            log(labs_done=n_, minutes=round((time.time() - t0) / 60, 1))
    f = pd.concat(parts, ignore_index=True)
    lp2 = lp.drop(columns=['authors', 'title_n']).merge(f, on=['r', 'lab'])
    for nm in VARIANTS:
        lp2['fz_' + nm] = (lp2['f_' + nm] - lp2['b_' + nm]) / lp2['sd_lab']
    # far flags
    lp2['ly'] = lp2['lab'] + '|' + lp2['year'].astype(str)
    size = lp2.groupby('ly')['z_lab'].transform('size')
    lp2['far'] = ((lp2.groupby('ly')['z_lab'].rank(pct=True, method='average') > 0.75) & (size >= 4)).astype(float).where(size >= 4)
    lp2['zprior'] = lp2['dprior'] / lp2['sd_lab']
    ok = lp2['zprior'].notna()
    rk = lp2[ok].groupby('ly')['zprior'].rank(pct=True, method='average')
    sz = lp2[ok].groupby('ly')['zprior'].transform('size')
    lp2['far_prior'] = np.nan
    lp2.loc[ok, 'far_prior'] = ((rk > 0.75) & (sz >= 4)).astype(float).where(sz >= 4)
    lp2.to_parquet(OUT / f'follow_{LR.safe(a.space)}.parquet', index=False)
    s = lp2[(lp2['date'] >= SEED_FIRST) & (lp2['date'] <= SEED_LAST)]
    log(wrote=a.space, rows=len(lp2), seeds=len(s), seeds_with_followon={nm: int(s['fz_' + nm].notna().sum()) for nm in VARIANTS},
        date_missing_share=float(lp2['date_missing'].mean()), authors_missing_share=float(lp2['f_b'].isna().mean()))


# ------------------------------------------------------------------ regressions
def sel(t, win):
    return t[(t['date'] >= win[0]) & (t['date'] < win[1])]


def dose(t, y, win, far=1.0, farcol='far', **kw):
    d = sel(t, win)
    if far is not None:
        d = d[d[farcol] == far]
    return LR.dose_fit(d, y, sorted(d['year'].unique()), **kw)


def interact(t, y, win):
    """y ~ ai10 + far + ai10 x far (+ year dummies), lab FE, all seeds with a far flag."""
    d = sel(t, win)
    d = d[d[y].notna() & d['far'].notna() & d['ai_share_main'].notna()].copy()
    d['ai10'] = d['ai_share_main'] * 10
    d['ai10_far'] = d['ai10'] * d['far']
    yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
    d = pd.concat([d, yd], axis=1)
    xs = ['ai10', 'far', 'ai10_far'] + list(yd.columns)
    d = LR.within(d, [y] + xs, 'lab')
    res, n = LR.ols_cluster(d, y, xs, 'lab', 'w')
    return dict(ai10=res['ai10'], far=res['far'], ai10_x_far=res['ai10_far'], n=n, labs=int(d['lab'].nunique()))


def premium(t, y, farcol):
    """far - not far in y (lab + year FE), post seeds vs pre seeds, and their difference (stacked, lab + period FE)."""
    out = {}
    for nm, win in (('post', POST), ('pre', PRE), ('placebo', PLAC)):
        d = sel(t, win)
        d = d[d[y].notna() & d[farcol].notna()].copy()
        yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
        d = pd.concat([d, yd], axis=1)
        xs = [farcol] + list(yd.columns)
        d = LR.within(d, [y] + xs, 'lab')
        res, n = LR.ols_cluster(d, y, xs, 'lab', 'w')
        out[nm] = dict(res[farcol], n=n)
    d = pd.concat([sel(t, POST).assign(post=1.0), sel(t, PRE).assign(post=0.0)])
    d = d[d[y].notna() & d[farcol].notna()].copy()
    d['far_post'] = d[farcol] * d['post']
    d['period'] = d['post'].astype(int).astype(str) + '_' + d['year'].astype(str)
    yd = pd.get_dummies(d['period'], prefix='p', drop_first=True, dtype=float)
    d = pd.concat([d, yd], axis=1)
    xs = [farcol, 'far_post'] + list(yd.columns)
    d = LR.within(d, [y] + xs, 'lab')
    res, n = LR.ols_cluster(d, y, xs, 'lab', 'w')
    out['post_minus_pre'] = dict(res['far_post'], n=n)
    return out


def cmd_fit(a):
    t = pd.read_parquet(OUT / f'follow_{LR.safe(a.space)}.parquet')
    s = t[(t['date'] >= SEED_FIRST) & (t['date'] <= SEED_LAST)]
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               windows=dict(post=[str(POST[0].date()), str(POST[1].date())], placebo=[str(PLAC[0].date()), str(PLAC[1].date())], pre=[str(PRE[0].date()), str(PRE[1].date())]),
               coverage=dict(rows_seed_era=len(s), date_missing_share=float(t['date_missing'].mean()),
                             follow_a_share=float(s['fz_a'].notna().mean()), follow_b_share=float(s['fz_b'].notna().mean()), follow_c_share=float(s['fz_c'].notna().mean()),
                             first_author_known_share=float(s['n_b'].gt(0).mean()),
                             post_far_seeds={nm: int(sel(t, POST).query('far == 1')['fz_' + nm].notna().sum()) for nm in VARIANTS},
                             labs=int(t['lab'].nunique())),
               means=dict(), dose_far={}, dose_far_prior={}, dose_all={}, interaction={}, premium={})
    for nm in VARIANTS:
        y = 'fz_' + nm
        res['means'][nm] = {k: dict(far=float(np.average(d[d['far'] == 1][y].dropna(), weights=d[(d['far'] == 1) & d[y].notna()]['w'])),
                                    notfar=float(np.average(d[d['far'] == 0][y].dropna(), weights=d[(d['far'] == 0) & d[y].notna()]['w'])))
                            for k, d in (('post', sel(t, POST)), ('placebo', sel(t, PLAC)))}
        for tag, farcol, store in (('far', 'far', res['dose_far']), ('far_prior', 'far_prior', res['dose_far_prior'])):
            store[nm] = dict(post=dose(t, y, POST, farcol=farcol), placebo=dose(t, y, PLAC, farcol=farcol),
                             post_topic_fe=dose(t, y, POST, farcol=farcol, fe=('lab', 'topic')),
                             post_no_llm=dose(t, y, POST, farcol=farcol, drop_llm=True),
                             placebo_topic_fe=dose(t, y, PLAC, farcol=farcol, fe=('lab', 'topic')))
        res['dose_all'][nm] = dict(post=dose(t, y, POST, far=None), placebo=dose(t, y, PLAC, far=None))
        res['interaction'][nm] = dict(post=interact(t, y, POST), placebo=interact(t, y, PLAC))
        res['premium'][nm] = dict(far=premium(t, y, 'far'), far_prior=premium(t, y, 'far_prior'))
        log(fit=a.space, variant=nm)
    # half-year profile of the far premium and of the AI slope among far seeds (descriptive)
    t = t[t['date'].between(SEED_FIRST, SEED_LAST)].copy()
    t['half'] = t['date'].dt.year.astype(str) + 'H' + ((t['date'].dt.month > 6) + 1).astype(str)
    prof = []
    for h, d in t.groupby('half'):
        r = dict(half=h, n=int(len(d)))
        for nm in VARIANTS:
            y = 'fz_' + nm
            f, nf = d[(d['far'] == 1) & d[y].notna()], d[(d['far'] == 0) & d[y].notna()]
            if len(f) > 20 and len(nf) > 20:
                r['far_' + nm] = float(np.average(f[y], weights=f['w'])); r['notfar_' + nm] = float(np.average(nf[y], weights=nf['w']))
        prof.append(r)
    res['profile_half_year'] = prof
    (OUT / f'fit_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote='fit', space=a.space)


# ------------------------------------------------------------------ lab level
def disp(X):
    """(mean vector, unbiased mean squared deviation about it) of unit vectors."""
    n = len(X)
    m = X.mean(0)
    return m, float(n / (n - 1) * (1.0 - m @ m))


def lab_stats(lp, V, p0, p1, ref_years, seed_year, rng, B_perm, minn=5):
    """Per lab: displacement m(p1)-m(p0), its bias-corrected squared norm, change in dispersion, change in AI share, direction cosines to the seed year's
    far-paper / AI-heavy offset and their within-lab permutation draws (random same-size subsets of that year's papers)."""
    rows, cosd = [], []
    for lab, g in lp.groupby('lab', sort=False):
        y = g['year'].to_numpy()
        i0, i1 = np.flatnonzero(np.isin(y, p0)), np.flatnonzero(np.isin(y, p1))
        if len(i0) < minn or len(i1) < minn:
            continue
        X = V[g['r'].to_numpy()]
        m0, s0 = disp(X[i0]); m1, s1 = disp(X[i1])
        ref = np.flatnonzero(np.isin(y, ref_years))
        _, sref = disp(X[ref])
        u = m1 - m0
        d2raw = float(u @ u)
        d2 = d2raw - s0 / len(i0) - s1 / len(i1)
        ai = g['ai_share_main'].to_numpy()
        r = dict(lab=lab, school=lab.split('::')[0], n0=len(i0), n1=len(i1), n_ref=len(ref), disp_ref=sref, disp0=s0, disp1=s1,
                 d2raw=d2raw, d2=d2, ddisp=s1 - s0, dai=float(np.nanmean(ai[i1]) - np.nanmean(ai[i0])), ai0=float(np.nanmean(ai[i0])), ai1=float(np.nanmean(ai[i1])))
        # direction: the seed year's far papers (z_lab top quartile) and AI-heavy papers (ai share top quartile), offsets from the p0 centroid
        isd = np.flatnonzero(y == seed_year)
        if len(isd) >= 4 and np.linalg.norm(u) > 0:
            z = g['z_lab'].to_numpy()[isd]
            a_ = ai[isd]
            for nm, key in (('far', z), ('ai', a_)):
                ok = ~np.isnan(key)
                if ok.sum() < 4:
                    continue
                k = int(np.ceil(ok.sum() / 4))
                top = isd[ok][np.argsort(-key[ok], kind='stable')[:k]]
                allm = X[isd[ok]].mean(0)
                for rel in (False, True):      # rel: the offset of the subset from the seed year's own mean (removes the common 2023 direction)
                    ref0 = allm if rel else m0
                    v = X[top].mean(0) - ref0
                    name = nm + ('_rel' if rel else '')
                    r['cos_' + name] = float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)))
                    perm = np.empty(B_perm)
                    for b in range(B_perm):
                        pick = rng.choice(isd[ok], size=k, replace=False)
                        w_ = X[pick].mean(0) - ref0
                        perm[b] = u @ w_ / (np.linalg.norm(u) * np.linalg.norm(w_))
                    cosd.append((name, lab, perm))
        rows.append(r)
    return pd.DataFrame(rows), cosd


def slope_boot(t, x, y, cl, B, rng):
    """OLS of y on x (+ constant), cluster bootstrap over `cl` groups (multinomial re-weighting). Returns slope, 95% interval, n, groups."""
    d = t[[x, y, cl]].dropna()
    g, gi = pd.factorize(d[cl])
    xv, yv = d[x].to_numpy(float), d[y].to_numpy(float)
    G = g.max() + 1
    sums = np.zeros((G, 5))
    for j, arr in enumerate((np.ones(len(d)), xv, yv, xv * xv, xv * yv)):
        np.add.at(sums[:, j], g, arr)
    cnt = rng.multinomial(G, np.full(G, 1.0 / G), size=B).astype(float)
    T = np.vstack([sums.sum(0), cnt @ sums])
    n, sx, sy, sxx, sxy = T.T
    b = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    return dict(slope=float(b[0]), lo=float(np.nanpercentile(b[1:], 2.5)), hi=float(np.nanpercentile(b[1:], 97.5)), n=int(len(d)), groups=int(G))


def mean_boot(t, y, cl, B, rng):
    d = t[[y, cl]].dropna()
    g, _ = pd.factorize(d[cl])
    G = g.max() + 1
    s = np.bincount(g, d[y].to_numpy(float), G); c = np.bincount(g, minlength=G).astype(float)
    cnt = rng.multinomial(G, np.full(G, 1.0 / G), size=B).astype(float)
    est = (cnt @ s) / (cnt @ c)
    return dict(mean=float(s.sum() / c.sum()), lo=float(np.percentile(est, 2.5)), hi=float(np.percentile(est, 97.5)), n=int(len(d)))


def analyse(lt, cosd, B, rng, tag):
    lt = lt.copy()
    lt['d2n'] = lt['d2'] / lt['disp_ref']
    lt['ddispn'] = lt['ddisp'] / lt['disp_ref']
    lt['d2rawn'] = lt['d2raw'] / lt['disp_ref']
    lt['dai10'] = lt['dai'] * 10
    out = dict(tag=tag, labs=int(len(lt)), schools=int(lt['school'].nunique()), mean_dai_points=float(lt['dai'].mean() * 100),
               means={c: {'lab': mean_boot(lt, c, 'lab', B, rng), 'school': mean_boot(lt, c, 'school', B, rng)} for c in ('d2n', 'ddispn', 'd2rawn')},
               slopes={})
    for c in ('d2n', 'ddispn'):
        out['slopes'][c] = dict(lab=slope_boot(lt, 'dai10', c, 'lab', B, rng), school=slope_boot(lt, 'dai10', c, 'school', B, rng))
    lt['tert'] = pd.qcut(lt['dai'], 3, labels=['low', 'mid', 'high'], duplicates='drop')
    out['by_dai_tertile'] = {str(k): dict(labs=int(len(g)), dai_points=float(g['dai'].mean() * 100), d2n=float(g['d2n'].mean()), ddispn=float(g['ddispn'].mean()))
                             for k, g in lt.groupby('tert', observed=True)}
    # direction test: mean over labs of cos(displacement, offset of the seed-year far papers) vs the same under random same-size subsets of that year's papers
    dr = {}
    for nm in ('far', 'ai', 'far_rel', 'ai_rel'):
        col = 'cos_' + nm
        if col not in lt:
            continue
        labs = lt.loc[lt[col].notna(), 'lab'].tolist()
        perms = {l: p for (k, l, p) in cosd if k == nm and l in set(labs)}
        P = np.vstack([perms[l] for l in labs])
        null = P.mean(0)
        obs = float(lt.loc[lt['lab'].isin(labs), col].mean())
        dr[nm] = dict(labs=len(labs), obs_mean_cos=obs, null_mean=float(null.mean()), null_sd=float(null.std()),
                      z=float((obs - null.mean()) / null.std()), p_one_sided=float((1 + (null >= obs).sum()) / (1 + len(null))),
                      obs_minus_null=obs - float(null.mean()), lab_boot=mean_boot(lt.assign(x=lt[col] - lt['lab'].map({l: perms[l].mean() for l in labs})), 'x', 'lab', B, rng))
    out['direction'] = dr
    return out, lt


def cmd_lab(a):
    sub, V, lp = load(a.space)
    rng = np.random.default_rng(20261202)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    # main: 2022 -> 2024/25, seeds = 2023 papers; placebo: 2018 -> 2020/21, seeds = 2019 papers
    for tag, p0, p1, sy in (('main_2022_to_2024_25', [2022], [2024, 2025], 2023), ('placebo_2018_to_2020_21', [2018], [2020, 2021], 2019)):
        lt, cosd = lab_stats(lp, V, p0, p1, list(range(2016, 2023)), sy, rng, B_perm=200)
        out, lt = analyse(lt, cosd, 2000, rng, tag)
        res[tag] = out
        lt.to_parquet(OUT / f'lab_{LR.safe(a.space)}_{tag}.parquet', index=False)
        log(lab=a.space, tag=tag, labs=len(lt))
    (OUT / f'lab_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1, default=float))


def cmd_run(a):
    cmd_follow(a); cmd_fit(a); cmd_lab(a)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    for c, f in (('authors_chunk', cmd_authors_chunk), ('authors_merge', cmd_authors_merge), ('follow', cmd_follow), ('fit', cmd_fit), ('lab', cmd_lab), ('run', cmd_run)):
        p = sp.add_parser(c)
        if c == 'authors_chunk':
            p.add_argument('i', type=int)
        elif c != 'authors_merge':
            p.add_argument('--space', default=SPACES[0])
        p.set_defaults(f=f)
    a = ap.parse_args()
    a.f(a)
