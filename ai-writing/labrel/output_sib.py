"""X7 part 2: sibling papers (the same idea published more than once inside a lab-year).
  pairs   all within-lab-year paper pairs with an abstract vector: SPECTER2-proximity abstract similarity, whole-paper SPECTER2 similarity, all-AI-rewritten abstract
          similarity; exact versions/duplicates (same DOI or normalised title) flagged -> output/pairs.parquet, output/pair_hist.json
  sample  40 non-duplicate pairs spread across the abstract-similarity range -> output/handcheck_sample.csv (the `same_idea` column is filled by hand)
  sib     calibration, sibling share, dose regressions (lab+year FE, topic FE, no-LLM titles, 2019-22 placebo, all-AI wording space), the E2 re-run -> output/siblings.json
"""
import json
import re
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd
import labrel as LR
from output import E32, LAST, OUT, log

SP_ABS, SP_FT, SP_ALLAI = 'abs:specter2_proximity', 'ft_specter2', 'abs:specter2_proximity__allai'
KEEP_FLOOR = 0.30


def norm_title(t):
    return re.sub(r'[^a-z0-9]+', ' ', str(t or '').lower()).strip()


def vec_pos(name, df):
    idx, V = LR.space(name, df)
    pos = np.full(len(df), -1, np.int64)
    pos[idx] = np.arange(len(idx))
    return pos, V


def cmd_pairs(a):
    df = LR.papers()
    assert len(df) > 250000, f'paper table too small ({len(df)}): wrong store?'
    lat = pd.read_parquet(E32 / 'papers_latest.parquet', columns=['k', 'doi'])
    doi = dict(zip(lat['k'], lat['doi'].fillna('').str.lower()))
    df['doi'] = df['k'].map(doi).fillna('')
    df['nt'] = df['title'].map(norm_title)
    spaces = {SP_ABS: vec_pos(SP_ABS, df), SP_FT: vec_pos(SP_FT, df), SP_ALLAI: vec_pos(SP_ALLAI, df)}
    ex = df[['labs', 'year']].reset_index().explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab', 'index': 'row'})
    rows, hist = [], {k: np.zeros(1000, np.int64) for k in spaces}
    edges = np.linspace(-1, 1, 1001)
    t0, ng = time.time(), 0
    pa, Va = spaces[SP_ABS]
    for (lab, year), g in ex.groupby(['lab', 'year'], sort=False):
        r = g['row'].to_numpy()
        r = r[pa[r] >= 0]
        if len(r) < 2:
            continue
        i, j = np.triu_indices(len(r), 1)
        sims = {}
        for nm, (pos, V) in spaces.items():
            p = pos[r]
            ok = p >= 0
            S = np.full((len(r), len(r)), np.nan, np.float32)
            if ok.sum() > 1:
                W = V[p[ok]]
                S[np.ix_(ok, ok)] = W @ W.T
            sims[nm] = S[i, j]
            v = sims[nm][~np.isnan(sims[nm])]
            hist[nm] += np.histogram(v, edges)[0]
        keep = (sims[SP_ABS] >= KEEP_FLOOR) | (np.nan_to_num(sims[SP_FT], nan=-1) >= KEEP_FLOOR) | (np.nan_to_num(sims[SP_ALLAI], nan=-1) >= KEEP_FLOOR)
        if keep.any():
            ri, rj = r[i[keep]], r[j[keep]]
            dd = ((df['doi'].to_numpy()[ri] == df['doi'].to_numpy()[rj]) & (df['doi'].to_numpy()[ri] != '')) | \
                 ((df['nt'].to_numpy()[ri] == df['nt'].to_numpy()[rj]) & (df['nt'].to_numpy()[ri] != ''))
            rows.append(pd.DataFrame(dict(lab=lab, year=year, ra=ri, rb=rj, s_abs=sims[SP_ABS][keep], s_ft=sims[SP_FT][keep], s_allai=sims[SP_ALLAI][keep], dup=dd)))
        ng += 1
        if ng % 5000 == 0:
            log(groups=ng, pairs=sum(len(x) for x in rows), minutes=round((time.time() - t0) / 60, 1))
    P_ = pd.concat(rows, ignore_index=True)
    P_['pa'] = df['paper_id'].to_numpy()[P_['ra']]
    P_['pb'] = df['paper_id'].to_numpy()[P_['rb']]
    P_.drop(columns=['ra', 'rb']).to_parquet(OUT / 'pairs.parquet', index=False)
    # lab-year sizes (papers with an abstract vector) for the normalisation
    sz = ex[pa[ex['row'].to_numpy()] >= 0].groupby(['lab', 'year']).size().rename('n_vec').reset_index()
    sz.to_parquet(OUT / 'labyear_vec_counts.parquet', index=False)
    json.dump({k: v.tolist() for k, v in hist.items()} | {'edges': [-1, 1, 1000]}, open(OUT / 'pair_hist.json', 'w'))
    log(done='pairs', pairs=len(P_), dup=int(P_['dup'].sum()), groups=ng)


def abstracts(pids):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'embeddings'))
    import ecommon as C
    db = sqlite3.connect(f'file:{C.TEXTS_DB}?mode=ro', uri=True, timeout=600)
    out = {}
    for p in pids:
        r = db.execute('select abstract from abstracts where paper_id=?', (p,)).fetchone()
        out[p] = (r[0] if r else '') or ''
    db.close()
    return out


def cmd_sample(a):
    P_ = pd.read_parquet(OUT / 'pairs.parquet')
    P_ = P_[~P_['dup'] & P_['s_abs'].notna()]
    df = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['paper_id', 'title'])
    tt = dict(zip(df['paper_id'], df['title']))
    edges = np.arange(0.40, 0.96, 0.05)             # 11 bins: 0.40-0.45 ... 0.90-0.95 and 0.95+
    rng = np.random.default_rng(20261201)
    take = []
    bins = list(zip(edges, list(edges[1:]) + [1.01]))
    per = [3] * len(bins)                           # 40 in all: three per band, the extra pairs in the middle bands where the decision falls
    for i in range(40 - sum(per)):
        per[3 + i % 6] += 1
    for (lo, hi), n in zip(bins, per):
        c = P_[(P_['s_abs'] >= lo) & (P_['s_abs'] < hi)]
        take.append(c.sample(min(n, len(c)), random_state=int(rng.integers(1 << 30))))
    S = pd.concat(take).reset_index(drop=True)
    ab = abstracts(list(S['pa']) + list(S['pb']))
    S['title_a'] = S['pa'].map(tt); S['title_b'] = S['pb'].map(tt)
    S['abstract_a'] = S['pa'].map(ab).str.slice(0, 700); S['abstract_b'] = S['pb'].map(ab).str.slice(0, 700)
    S['same_idea'] = ''
    S['note'] = ''
    S.insert(0, 'pair_id', np.arange(1, len(S) + 1))
    S.to_csv(OUT / 'handcheck_sample.csv', index=False)
    log(done='sample', n=len(S))


# ---------------------------------------------------------------- calibration and regressions
def calibrate(S):
    """Logistic same_idea ~ similarity in each space; threshold = similarity where P(same idea) = 0.5, and the smallest similarity with sample precision >= 0.8 above it."""
    from sklearn.linear_model import LogisticRegression
    out = {}
    for col in ('s_abs', 's_ft', 's_allai'):
        d = S.dropna(subset=[col])
        y = d['same_idea'].astype(int).to_numpy()
        x = d[col].to_numpy()[:, None]
        if len(d) < 10 or y.min() == y.max():
            out[col] = dict(n=len(d), tau_p50=None); continue
        m = LogisticRegression(C=1e4).fit(x, y)
        tau = float(-m.intercept_[0] / m.coef_[0, 0])
        grid = np.sort(x[:, 0])
        prec = {}
        for t in (tau, 0.75, 0.8, 0.85, 0.9):
            sel = x[:, 0] >= t
            prec[f'{t:.3f}'] = dict(n=int(sel.sum()), precision=float(y[sel].mean()) if sel.any() else None, recall=float(y[sel].sum() / max(y.sum(), 1)))
        out[col] = dict(n=int(len(d)), n_same=int(y.sum()), tau_p50=tau, slope=float(m.coef_[0, 0]), at_threshold=prec, auc=float(__import__('sklearn.metrics', fromlist=['x']).roc_auc_score(y, x[:, 0])))
    return out


def quantile_match(hist, src, dst, tau):
    """Threshold in space dst that leaves the same share of all within-lab-year pairs above it as tau does in space src."""
    h = json.load(open(hist))
    es = np.linspace(-1, 1, 1001)
    names = {'s_abs': SP_ABS, 's_ft': SP_FT, 's_allai': SP_ALLAI}
    cs, cd = np.array(h[names[src]], float), np.array(h[names[dst]], float)
    ss, sd = cs[::-1].cumsum()[::-1] / cs.sum(), cd[::-1].cumsum()[::-1] / cd.sum()   # share of pairs at or above each left edge
    target = float(np.interp(tau, es[:-1], ss))
    k = int(np.argmin(np.abs(sd - target)))
    return float(es[k]), target


def sibling_flags(P_, col, tau):
    """(paper_id, lab, year) -> has a non-duplicate partner at similarity >= tau in the same lab-year; also the partner count."""
    q = P_[~P_['dup'] & (P_[col] >= tau)]
    a = pd.concat([q[['lab', 'year', 'pa']].rename(columns={'pa': 'paper_id'}), q[['lab', 'year', 'pb']].rename(columns={'pb': 'paper_id'})])
    return a.groupby(['lab', 'year', 'paper_id']).size().rename('n_sib').reset_index()


def cmd_sib(a):
    S = pd.read_csv(OUT / 'handcheck_sample.csv')
    S = S[S['same_idea'].isin([0, 1, '0', '1'])].copy()
    S['same_idea'] = S['same_idea'].astype(int)
    P_ = pd.read_parquet(OUT / 'pairs.parquet')
    cal = calibrate(S)
    tau_abs = cal['s_abs']['tau_p50']
    tau_ft = cal['s_ft'].get('tau_p50')
    tau_allai, share = quantile_match(OUT / 'pair_hist.json', 's_abs', 's_allai', tau_abs)
    log(tau_abs=tau_abs, tau_ft=tau_ft, tau_allai_matched=tau_allai, pair_share=share)
    taus = dict(abs=tau_abs, ft=tau_ft, allai=tau_allai)
    df = LR.papers()
    lp0 = df[['paper_id', 'year', 'labs', 'ai_share_main', 'llm']].explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    sz = pd.read_parquet(OUT / 'labyear_vec_counts.parquet')
    lp0 = lp0.merge(sz, on=['lab', 'year'])
    lp0['w'] = 1.0 / lp0.groupby('paper_id')['lab'].transform('size')
    lp0['log_n'] = np.log(lp0['n_vec'])
    # topics: kmeans labels stored by labrel measures (papers of labs with enough pre papers)
    meas = pd.read_parquet(LR.OUT / 'measures_abs_specter2_proximity.parquet', columns=['paper_id', 'topic']).drop_duplicates('paper_id')
    lp0 = lp0.merge(meas, on='paper_id', how='left')
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), calibration=cal, thresholds=taus, pair_share_above_threshold=share,
               pairs=dict(total_kept=len(P_), duplicates_excluded=int(P_['dup'].sum())))
    post, placebo = range(LR.POST_FIRST, LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    fits = {}
    for nm, col in (('abstract', 's_abs'), ('whole_paper', 's_ft'), ('allai_abstract', 's_allai')):
        tau = taus['abs' if nm == 'abstract' else 'ft' if nm == 'whole_paper' else 'allai']
        if tau is None:
            continue
        fl = sibling_flags(P_, col, tau)
        lp = lp0.merge(fl, on=['lab', 'year', 'paper_id'], how='left')
        lp = lp[lp['n_vec'] >= 2].copy() if nm != 'whole_paper' else lp[lp['n_vec'] >= 2].copy()
        lp['has_sib'] = (lp['n_sib'].fillna(0) > 0).astype(float)
        lp['n_sib'] = lp['n_sib'].fillna(0)
        fits[nm] = {}
        lpd = lp.copy()
        for tag, yrs, kw in (('post_2023_2025', post, {}), ('placebo_2019_2022', placebo, {}), ('post_topic_fe', post, dict(fe=('lab', 'topic'))), ('post_no_llm_titles', post, dict(drop_llm=True))):
            try:
                fits[nm][tag] = LR.dose_fit(lpd[lpd['topic'].notna()] if 'fe' in kw else lpd, 'has_sib', yrs, **kw)
            except np.linalg.LinAlgError:
                fits[nm][tag] = None
        # size control: a lab-year with more papers has more chances of a pair
        lpd['has_sib_x'] = lpd['has_sib']
        lpd2 = lpd.copy()
        lpd2['has_sib'] = lpd2['has_sib'] - 0  # outcome unchanged; size control through within-lab-year size
        fits[nm]['post_size_matched_lab_years'] = LR.dose_fit(lpd[lpd['n_vec'].between(4, 30)], 'has_sib', post)
        fits[nm]['post_size_matched_placebo'] = LR.dose_fit(lpd[lpd['n_vec'].between(4, 30)], 'has_sib', placebo)
        # rates
        grp = lp.groupby('year').agg(share_with_sibling=('has_sib', 'mean'), papers=('has_sib', 'size')).reset_index()
        fits[nm]['rate_by_year'] = grp.to_dict('records')
        bands = pd.cut(lp.loc[lp['year'] >= 2023, 'ai_share_main'], [-1, 0, .1, .25, .5, 1.01], labels=['0', '<10%', '10-25%', '25-50%', '50%+'])
        fits[nm]['post_rate_by_ai_band'] = lp[lp['year'] >= 2023].assign(band=bands).groupby('band', observed=True)['has_sib'].agg(['mean', 'size']).reset_index().astype({'band': str}).to_dict('records')
        lp.to_parquet(OUT / f'sibling_flags_{nm}.parquet', index=False)
    res['dose'] = fits
    # lab-year level: sibling share and the split of output into distinct and extra papers
    lp = pd.read_parquet(OUT / 'sibling_flags_abstract.parquet')
    lyv = lp.groupby(['lab', 'year']).agg(n_vec=('has_sib', 'size'), n_sib=('has_sib', 'sum'), ai=('ai_share_main', 'mean'), n_ai=('ai_share_main', 'count')).reset_index()
    ly = pd.read_parquet(OUT / 'lab_year.parquet')[['lab', 'year', 'ai_mean', 'n_scored', 'n_papers', 'in_window']]
    lyv = lyv.merge(ly, on=['lab', 'year'])
    lyv = lyv[(lyv['n_scored'] >= 3) & (lyv['n_vec'] >= 3)].copy()
    lyv['share'] = lyv['n_sib'] / lyv['n_vec']
    lyv['n_distinct'] = lyv['n_vec'] - lyv['n_sib']
    from output import ppml
    lyv['ai10'] = lyv['ai_mean'] * 10
    lylevel = {}
    for tag, d in (('post_2016_2025', lyv), ('placebo_2016_2022', lyv[lyv['year'] <= 2022])):
        r = {}
        for y in ('n_vec', 'n_sib', 'n_distinct'):
            rr, n, _, _ = ppml(d.assign(yy=d[y].astype(float)), 'yy', ['ai10'], ['lab', 'year'], 'lab')
            r[y] = dict(n=n, **rr['ai10'])
        dd = d.assign(c=d['share'] - d.groupby('lab')['share'].transform('mean') - (d.groupby('year')['share'].transform('mean') - d['share'].mean()))
        r['share_ols_lab_year_fe'] = _ols(d, 'share', 'ai10')
        lylevel[tag] = r
    res['lab_year_level'] = lylevel
    res['sibling_share_by_year'] = lyv.groupby('year').apply(lambda g: float(g['n_sib'].sum() / g['n_vec'].sum()), include_groups=False).round(4).to_dict()
    (OUT / 'siblings.json').write_text(json.dumps(res, indent=1, default=float))
    log(done='sib_dose')
    e2_rerun(P_, taus, res)


def _ols(d, y, x):
    lp = d.assign(lab_=d['lab'], w_=d['n_vec'].astype(float))
    yd = pd.get_dummies(lp['year'], prefix='y', drop_first=True, dtype=float)
    lp = pd.concat([lp, yd], axis=1)
    xs = [x] + list(yd.columns)
    lp = LR.within(lp, [y] + xs, 'lab_')
    r, n = LR.ols_cluster(lp, y, xs, 'lab_', 'w_')
    return dict(n=n, **r[x])


def e2_rerun(P_, taus, res):
    """E2 (closer to other labs) dose coefficient with and without papers that have a within-lab sibling."""
    out = {}
    for sp, col, tk in (('abs_specter2_proximity', 's_abs', 'abs'), ('abs_specter2_proximity__allai', 's_allai', 'allai'), ('ft_specter2', 's_ft', 'ft')):
        f = LR.OUT / f'measures_{sp}.parquet'
        if not f.exists() or taus.get(tk) is None:
            continue
        lp = pd.read_parquet(f)
        fl = sibling_flags(P_, col, taus[tk]).groupby('paper_id')['n_sib'].sum()   # a sibling in any lab of the paper
        lp['has_sib'] = lp['paper_id'].isin(fl.index)
        post, placebo = range(LR.POST_FIRST, LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
        o = {}
        for outc in ('z_field_lab', 'rel', 'z_lab', 'z_nov_lab'):
            o[outc] = dict(all=LR.dose_fit(lp, outc, post), no_sibling=LR.dose_fit(lp[~lp['has_sib']], outc, post),
                           only_sibling=LR.dose_fit(lp[lp['has_sib']], outc, post), placebo_all=LR.dose_fit(lp, outc, placebo),
                           placebo_no_sibling=LR.dose_fit(lp[~lp['has_sib']], outc, placebo),
                           share_post_papers_with_sibling=float(lp.loc[lp['year'] >= 2023, 'has_sib'].mean()),
                           share_pre_papers_with_sibling=float(lp.loc[lp['year'] <= 2022, 'has_sib'].mean()))
        out[sp] = o
        log(e2=sp, all=o['z_field_lab']['all']['ai_per_10pts']['b'] if o['z_field_lab']['all'] else None)
    res['e2_rerun'] = out
    (OUT / 'siblings.json').write_text(json.dumps(res, indent=1, default=float))
    log(done='sib')
