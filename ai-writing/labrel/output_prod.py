"""X7 part 1: productivity. Lab-year and student-year panels 2016-2025; PPML with lab (student) + year fixed effects, lab-clustered intervals; a dose-by-year event study
with a pre-trend test; staggered-adoption event studies (Sun-Abraham interaction-weighted PPML, Callaway-Sant'Anna with a lab bootstrap); coverage and IPW checks.
Reads output/lab_year.parquet, students_x7.parquet, student_papers_x7.parquet (output.py panel); writes output/productivity.json."""
import json
import time

import numpy as np
import pandas as pd
from output import FIRST, LAST, OUT, log, ppml, wald_joint

YEARS = list(range(FIRST, LAST + 1))
PRE_MAX = 2022
MIN_SC = 3          # scored papers a lab-year needs for its mean AI share to count


def pct(r):
    return dict(pct=100 * (np.exp(r['b']) - 1), pct_lo=100 * (np.exp(r['lo']) - 1), pct_hi=100 * (np.exp(r['hi']) - 1), **r)


def lab_frame():
    ly = pd.read_parquet(OUT / 'lab_year.parquet')
    ly = ly[ly['in_window'] & ly['year'].between(FIRST, LAST)].copy()
    ly['ai10'] = ly['ai_mean'] * 10
    ly['ai10_ipw'] = ly['ai_mean_ipw'] * 10
    ly['ai_ok'] = ly['n_scored'] >= MIN_SC
    pre = ly[ly['year'] <= 2021].groupby('lab')['n_papers'].mean()
    q = pd.qcut(pre.rank(method='first'), 4, labels=False)   # pre-period size quartile (labs with no 2016-21 year form their own group)
    ly['sizeq'] = ly['lab'].map(q).fillna(4).astype(int).astype(str)
    ly['size_year'] = ly['sizeq'] + '_' + ly['year'].astype(str)
    return ly


def contemporaneous(ly):
    res = {}
    base = ly[ly['ai_ok'] & (ly['school'] != 'gatech')].copy()
    base['y'] = base['n_papers'].astype(float)

    def run(name, d, y, xs, fes=('lab', 'year')):
        if d['lab'].nunique() < 30:
            return
        r, n, V, b = ppml(d, y, xs, list(fes), 'lab')
        res[name] = dict(n=n, labs=int(d['lab'].nunique()), **{x: pct(r[x]) for x in xs})
        log(spec=name, **{x: round(r[x]['b'], 4) for x in xs[:1]}, n=n)
    run('main_2016_2025', base, 'y', ['ai10'])
    run('post_2019_2025', base[base['year'] >= 2019], 'y', ['ai10'])
    run('placebo_2016_2022', base[base['year'] <= PRE_MAX], 'y', ['ai10'])
    run('placebo_2019_2022', base[base['year'].between(2019, PRE_MAX)], 'y', ['ai10'])
    run('with_coverage_rate', base.dropna(subset=['cov_rate']), 'y', ['ai10', 'cov_rate'])
    b2 = base.assign(school_year=base['school'] + '_' + base['year'].astype(str))
    run('school_by_year_fe', b2, 'y', ['ai10'], ('lab', 'school_year'))
    run('size_quartile_by_year_fe', base, 'y', ['ai10'], ('lab', 'size_year'))
    run('size_by_year_and_school_by_year_fe', b2.assign(sy2=b2['school_year'] + b2['size_year']), 'y', ['ai10'], ('lab', 'sy2'))
    run('min10_scored', base[base['n_scored'] >= 10], 'y', ['ai10'])
    run('pi_first_author_papers', base.assign(y=base['n_first'].astype(float)), 'y', ['ai10'])
    run('pi_last_author_papers', base.assign(y=base['n_last'].astype(float)), 'y', ['ai10'])
    run('outcome_corpus_papers_only', base.assign(y=base['n_corpus'].astype(float)), 'y', ['ai10'])
    ip = base.dropna(subset=['ai10_ipw'])
    run('ipw_exposure_9_schools', ip, 'y', ['ai10_ipw'])
    run('unweighted_exposure_same_9_schools', ip, 'y', ['ai10'])
    # lagged exposure (does last year's AI use predict this year's output?)
    lg = base.set_index(['lab', 'year'])['ai10']
    base2 = base.copy(); base2['ai10_lag1'] = [lg.get((l, y - 1), np.nan) for l, y in zip(base2['lab'], base2['year'])]
    run('lag1_exposure', base2.dropna(subset=['ai10_lag1']), 'y', ['ai10_lag1'])
    return res


def lab_dose(ly):
    """Lab dose = mean AI share over the lab's 2024-25 scored papers (>= MIN_SC), interacted with year dummies (base 2022): a continuous-treatment event study."""
    ps = pd.read_parquet(OUT / 'lab_year.parquet')
    dz = ps[(ps['year'] >= 2024) & ps['ai_mean'].notna() & (ps['n_scored'] >= 1)].assign(wa=lambda d: d['ai_mean'] * d['n_scored']).groupby('lab').agg(
        swa=('wa', 'sum'), sn=('n_scored', 'sum'))
    dz = dz[dz['sn'] >= MIN_SC]
    dz['dose10'] = dz['swa'] / dz['sn'] * 10
    d = ly[(ly['school'] != 'gatech')].merge(dz[['dose10']], left_on='lab', right_index=True)
    d['y'] = d['n_papers'].astype(float)
    xs = []
    for y in YEARS:
        if y == PRE_MAX:
            continue
        d[f'd{y}'] = d['dose10'] * (d['year'] == y)
        xs.append(f'd{y}')
    pre = [i for i, x in enumerate(xs) if int(x[1:]) < PRE_MAX]
    post = [i for i, x in enumerate(xs) if int(x[1:]) > PRE_MAX]
    d['post_dose'] = d['dose10'] * (d['year'] > PRE_MAX)
    d['dose_trend'] = d['dose10'] * (d['year'] - PRE_MAX)   # a lab-dose linear trend over 2016-22
    out = dict(labs=int(d['lab'].nunique()), mean_dose_pts=float(dz['dose10'].mean() * 10))
    for tag, fes in (('lab_year_fe', ['lab', 'year']), ('lab_and_size_quartile_by_year_fe', ['lab', 'size_year'])):
        r, n, V, b = ppml(d, 'y', xs, fes, 'lab')
        r2, _, V2, b2 = ppml(d, 'y', ['post_dose'], fes, 'lab')
        r3, _, _, _ = ppml(d, 'y', ['post_dose', 'dose_trend'], fes, 'lab')
        out[tag] = dict(n=n, by_year={x: pct(r[x]) for x in xs}, pretrend_joint_2016_2021=wald_joint(b, V, pre), post_joint=wald_joint(b, V, post),
                        pooled_post=pct(r2['post_dose']), pooled_post_with_dose_trend=dict(post=pct(r3['post_dose']), trend=pct(r3['dose_trend'])))
    return out


# -------------------------------------------------------------- staggered adoption
def adoption_table(ly, thr, sustain=True):
    """Adoption year = first year (2016-2025) with lab mean AI share > thr (lab-year needs >= MIN_SC scored papers) that is sustained in the next measured year.
    never = measured at least once in 2023-25 and never above thr; others (unsustained, 2025-only, unmeasured) are left out."""
    d = ly[ly['ai_ok'] & (ly['school'] != 'gatech')].sort_values(['lab', 'year'])
    out = {}
    for lab, g in d.groupby('lab'):
        yr, m = g['year'].to_numpy(), g['ai_mean'].to_numpy()
        above = m > thr
        if not above.any():
            out[lab] = ('never', np.nan) if (yr >= 2023).any() else ('unmeasured', np.nan)
            continue
        i = int(np.argmax(above))
        nxt = list(range(i + 1, len(yr)))     # the next MEASURED year (a lab-year with >= MIN_SC scored papers)
        if not sustain or (nxt and above[nxt[0]]):
            out[lab] = ('adopt', float(yr[i]))
        elif yr[i] == LAST:
            out[lab] = ('censored', np.nan)
        else:
            out[lab] = ('unsustained', np.nan)
    t = pd.DataFrame(out, index=['kind', 'g']).T
    t['g'] = t['g'].astype(float)
    return t


def sun_abraham(ly, tab, emin=-7, emax=2, fes=('lab', 'year')):
    d = ly[(ly['school'] != 'gatech') & ly['ai_ok']].merge(tab[tab['kind'].isin(['adopt', 'never'])], left_on='lab', right_index=True)
    d['g'] = d['g'].where(d['kind'] == 'adopt')
    d['g'] = d['g'].clip(lower=2023)       # the handful of pre-2023 adoptions are detector noise: pooled into the first cohort
    d['y'] = d['n_papers'].astype(float)
    cols, meta = [], []
    for g in sorted(d['g'].dropna().unique()):
        for e in range(emin, emax + 1):
            if e == -1 or not ((d['g'] == g) & (d['year'] - d['g'] == e)).any():
                continue
            c = f'g{int(g)}_e{e}'
            d[c] = ((d['g'] == g) & (d['year'] - d['g'] == e)).astype(float)
            cols.append(c); meta.append((int(g), e))
    r, n, V, b = ppml(d, 'y', cols, list(fes), 'lab')
    # interaction-weighted aggregation: weights = treated labs in cohort (observed at that e)
    nlab = d[d['g'].notna()].groupby('g')['lab'].nunique()
    es = sorted({e for _, e in meta})
    agg, K = {}, np.zeros((len(es), len(cols)))
    for i, e in enumerate(es):
        idx = [j for j, (g, ee) in enumerate(meta) if ee == e]
        w = np.array([nlab[meta[j][0]] for j in idx], float); w /= w.sum()
        K[i, idx] = w
    est = K @ b; Vk = K @ V @ K.T
    for i, e in enumerate(es):
        se = np.sqrt(Vk[i, i])
        agg[e] = pct(dict(b=float(est[i]), se=float(se), lo=float(est[i] - 1.96 * se), hi=float(est[i] + 1.96 * se), p=None))
    pre_i = [i for i, e in enumerate(es) if -5 <= e <= -2]
    post_i = [i for i, e in enumerate(es) if e >= 0]
    wv = np.zeros(len(es)); wv[post_i] = 1.0 / len(post_i)
    ov = float(wv @ est); ose = float(np.sqrt(wv @ Vk @ wv))
    # trend-adjusted: a line through e = -1 (zero) fitted to the leads e <= -2, extrapolated and subtracted from e >= 0 (linear in the estimates -> delta interval)
    lead = [i for i, e in enumerate(es) if e <= -2]
    t = np.array([es[i] + 1 for i in lead], float)
    sl = np.zeros(len(es)); sl[lead] = t / (t @ t)      # slope = sum (e+1) est_e / sum (e+1)^2
    adj = wv.copy()
    for i in post_i:
        adj = adj - wv[i] * (es[i] + 1) * sl
    av = float(adj @ est); ase = float(np.sqrt(adj @ Vk @ adj))
    slope = float(sl @ est); sse = float(np.sqrt(sl @ Vk @ sl))
    return dict(att_post_trend_adjusted=pct(dict(b=av, se=ase, lo=av - 1.96 * ase, hi=av + 1.96 * ase, p=None)),
                lead_slope_per_year=pct(dict(b=slope, se=sse, lo=slope - 1.96 * sse, hi=slope + 1.96 * sse, p=None)), **dict(labs_treated=int(d[d['g'].notna()]['lab'].nunique()), labs_never=int(d[d['g'].isna()]['lab'].nunique()), cohorts={int(k): int(v) for k, v in nlab.items()},
                by_event_time=agg, pretrend_joint_e_m5_m2=wald_joint(est, Vk, pre_i), att_post_mean=pct(dict(b=ov, se=ose, lo=ov - 1.96 * ose, hi=ov + 1.96 * ose, p=None))))


def callaway_santanna(ly, tab, outcome, B=300, seed=0):
    d = ly[(ly['school'] != 'gatech') & ly['ai_ok']].merge(tab[tab['kind'].isin(['adopt', 'never'])], left_on='lab', right_index=True)
    d['g'] = d['g'].where(d['kind'] == 'adopt').clip(lower=2023)
    d['y'] = np.log1p(d['n_papers']) if outcome == 'log1p' else d['n_papers'].astype(float)
    Y = d.pivot(index='lab', columns='year', values='y').reindex(columns=YEARS)
    G = d.groupby('lab')['g'].first().reindex(Y.index)
    Ym = Y.to_numpy(); gv = G.to_numpy(); obs = ~np.isnan(Ym)
    Y0 = np.where(obs, Ym, 0.0)
    cohorts = sorted(set(gv[~np.isnan(gv)]))
    ctrl = np.isnan(gv)

    def est(wt):
        out = {}
        for g in cohorts:
            tr = gv == g
            b = YEARS.index(int(g) - 1)
            for ti, t in enumerate(YEARS):
                if t == g - 1:
                    continue
                ok = obs[:, ti] & obs[:, b]
                wt_t, wt_c = wt * (tr & ok), wt * (ctrl & ok)
                if wt_t.sum() == 0 or wt_c.sum() == 0:
                    continue
                dt = ((Y0[:, ti] - Y0[:, b]) * wt_t).sum() / wt_t.sum()
                dc = ((Y0[:, ti] - Y0[:, b]) * wt_c).sum() / wt_c.sum()
                out[(g, t)] = (dt - dc, wt_t.sum())
        agg = {}
        for e in range(-7, 3):
            cells = [(v, w) for (g, t), (v, w) in out.items() if t - g == e]
            if cells:
                agg[e] = sum(v * w for v, w in cells) / sum(w for _, w in cells)
        return agg
    pt = est(np.ones(len(Y)))
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, len(Y), len(Y)), minlength=len(Y)).astype(float)
        bs.append(est(cnt))
    es = sorted(pt)
    M = np.array([[x.get(e, np.nan) for e in es] for x in bs])
    se = np.nanstd(M, axis=0)
    res = {e: dict(b=float(pt[e]), se=float(s), lo=float(np.nanpercentile(M[:, i], 2.5)), hi=float(np.nanpercentile(M[:, i], 97.5))) for i, (e, s) in enumerate(zip(es, se))}
    pre_i = [i for i, e in enumerate(es) if -5 <= e <= -2]
    pm = M[:, pre_i]; pm = pm[~np.isnan(pm).any(1)]
    pre_b = np.array([pt[es[i]] for i in pre_i])
    pre_test = wald_joint(np.array(pre_b), np.cov(pm.T), list(range(len(pre_i)))) if len(pm) > 20 else None
    post_i = [i for i, e in enumerate(es) if e >= 0]
    post_m = np.nanmean(M[:, post_i], 1)
    ov = float(np.mean([pt[es[i]] for i in post_i]))
    return dict(outcome=outcome, by_event_time=res, pretrend_joint_e_m5_m2=pre_test,
                att_post_mean=dict(b=ov, lo=float(np.percentile(post_m, 2.5)), hi=float(np.percentile(post_m, 97.5))),
                control_mean=float(np.nanmean(Ym[ctrl])), treated_pre_mean=float(np.nanmean(Ym[~ctrl][:, :6])))


def adoption_block(ly):
    res = {}
    for thr, sus in ((0.05, True), (0.10, True), (0.20, True), (0.10, False)):
        tab = adoption_table(ly, thr, sus)
        key = f'thr{thr}_{"sustained" if sus else "one_year"}'
        res[key] = dict(counts=tab['kind'].value_counts().to_dict(), cohorts={int(k): int(v) for k, v in tab.loc[tab['kind'] == 'adopt', 'g'].value_counts().items()})
        if thr in (0.05, 0.10):
            res[key]['sun_abraham_ppml'] = sun_abraham(ly, tab)
            res[key]['sun_abraham_ppml_size_by_year_fe'] = sun_abraham(ly, tab, fes=('lab', 'size_year'))
            res[key]['callaway_santanna_log1p'] = callaway_santanna(ly, tab, 'log1p')
            res[key]['callaway_santanna_level'] = callaway_santanna(ly, tab, 'level')
        log(adoption=key, **res[key]['counts'])
    return res


# -------------------------------------------------------------- students
def student_panel(ly):
    st = pd.read_parquet(OUT / 'students_x7.parquet')
    sp = pd.read_parquet(OUT / 'student_papers_x7.parquet')
    st = st[st['role'].isin(['phd', 'student']) & st['y0'].notna()].copy()
    st['y1'] = st['y1'].fillna(st['y0']).clip(upper=LAST)
    st['y0'] = st['y0'].clip(lower=FIRST)
    st = st[st['y0'] <= st['y1']]
    rows = [(r.lab, r.student, r.role, y) for r in st.itertuples() for y in range(int(r.y0), int(r.y1) + 1)]
    sy = pd.DataFrame(rows, columns=['lab', 'student', 'role', 'year'])
    out = {}
    for tag, spx in (('all_links', sp), ('verified_only', sp[sp['status'] == 'verified'])):
        c = spx.groupby(['student', 'year']).agg(n=('work', 'nunique'), nf=('is_first', 'sum')).reset_index()
        out[tag] = sy.merge(c, on=['student', 'year'], how='left').fillna({'n': 0, 'nf': 0})
    lyx = ly[['lab', 'year', 'ai10', 'ai_ok', 'ai10_ipw', 'cov_rate']].copy()
    res = {}
    for tag, d in out.items():
        d = d.merge(lyx, on=['lab', 'year'], how='inner')
        d = d[d['ai_ok'] & ~d['lab'].str.startswith('gatech')].copy()
        d['person'] = d['student']
        base = d
        for name, dd, y in (('papers_per_student_year', base, 'n'), ('first_author_per_student_year', base, 'nf'),
                            ('papers_phd_only', base[base['role'] == 'phd'], 'n'), ('papers_placebo_2016_2022', base[base['year'] <= PRE_MAX], 'n'),
                            ('papers_2019_2025', base[base['year'] >= 2019], 'n')):
            if dd['student'].nunique() < 50:
                continue
            r, n, V, b = ppml(dd.assign(yy=dd[y].astype(float)), 'yy', ['ai10'], ['student', 'year'], 'lab')
            res[f'{tag}:{name}'] = dict(n=n, students=int(dd['student'].nunique()), labs=int(dd['lab'].nunique()), mean_y=float(dd[y].mean()), ai10=pct(r['ai10']))
            log(spec=f'{tag}:{name}', b=round(r['ai10']['b'], 4), n=n)
        dd = base.assign(yy=base['n'].astype(float))
        r, n, V, b = ppml(dd.dropna(subset=['cov_rate']), 'yy', ['ai10', 'cov_rate'], ['student', 'year'], 'lab')
        res[f'{tag}:with_coverage_rate'] = dict(n=n, ai10=pct(r['ai10']))
    # student-years in the panel before the AI era, for context
    res['panel'] = dict(students=int(st['student'].nunique()), student_years=len(sy), roles=st['role'].value_counts().to_dict())
    return res


def descriptives(ly):
    d = ly[ly['school'] != 'gatech']
    t = d.groupby('year').agg(labs=('lab', 'nunique'), papers=('n_papers', 'sum'), mean_per_lab=('n_papers', 'mean'), scored=('n_scored', 'sum')).reset_index()
    t['coverage_scored_share'] = t['scored'] / t['papers']
    adopt = adoption_table(ly, 0.10, True)['kind']
    d = d.merge(adopt.rename('kind'), left_on='lab', right_index=True, how='left')
    g = d[d['kind'].isin(['adopt', 'never'])].groupby(['kind', 'year'])['n_papers'].mean().unstack(0)
    return dict(by_year=t.round(4).to_dict('records'), mean_papers_by_adoption_group_thr0p10=g.round(3).reset_index().to_dict('records'))


def cmd_prod(a):
    t0 = time.time()
    ly = lab_frame()
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), min_scored_per_lab_year=MIN_SC,
               note='coefficients are log-scale PPML per +10 points of lab mean AI share; pct = 100*(exp(b)-1); intervals 95%, clustered on lab')
    res['descriptives'] = descriptives(ly)
    res['lab_year_contemporaneous'] = contemporaneous(ly)
    res['lab_dose_event_study'] = lab_dose(ly)
    res['adoption'] = adoption_block(ly)
    res['students'] = student_panel(ly)
    res['seconds'] = round(time.time() - t0)
    (OUT / 'productivity.json').write_text(json.dumps(res, indent=1, default=float))
    log(done='prod', seconds=res['seconds'])
