"""X8 estimates (students.py fit): entry-cohort contrasts at matched career stage (cohorts.json) and the within-student panel (panel.json).

Outcomes per student paper: ai (detector AI share of the main body, ai_share_main), E1 z_lab (own-lab drift), E2 d_field_zy (distance to other labs,
year-standardised), sa (student-advisor similarity; lineage measure); the last three on the original abstracts, on the all-AI rewrites of the same
abstracts (`_allai`), and as the gap original - rewrite (wording carried by the text). Space = abs:specter2_proximity (the lineage abstract space).
Estimator: weighted least squares, student weight 1 (1 / the student's papers in the sample; panel: each student-period cell equal), lab
fixed effects by weighted demeaning (student fixed effects in the panel), cluster-robust CR1 intervals clustered on lab, t(G-1) 95%.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import labrel as LR  # noqa: E402
import students as S  # noqa: E402

OUT = S.OUT
SPACE = 'abs_specter2_proximity'
OUTCOMES = ['ai', 'z_lab', 'z_lab_allai', 'z_lab_gap', 'd_field_zy', 'd_field_zy_allai', 'd_field_zy_gap', 'sa', 'sa_allai', 'sa_gap']
LABEL = {'ai': 'AI share (main body)', 'z_lab': 'E1 own-lab drift (z_lab)', 'd_field_zy': 'E2 distance to other labs (d_field_zy)',
         'sa': 'student-advisor similarity (sa)'}
SA_FROM = 2019            # sa needs the full 3-year advisor window; the paper table starts in 2016


def load():
    L = pd.read_parquet(OUT / 'links.parquet')
    m = pd.read_parquet(LR.OUT / f'measures_{SPACE}.parquet', columns=['lab', 'paper_id', 'z_lab', 'd_field_zy'])
    ma = pd.read_parquet(LR.OUT / f'measures_{SPACE}__allai.parquet', columns=['lab', 'paper_id', 'z_lab', 'd_field_zy'])
    ma = ma.rename(columns={'z_lab': 'z_lab_allai', 'd_field_zy': 'd_field_zy_allai'})
    sa = pd.read_parquet(OUT / 'sa.parquet')[['lab', 'student', 'paper_id', 'sa_orig', 'sa_allai']].rename(columns={'sa_orig': 'sa'})
    d = L.merge(m, on=['lab', 'paper_id'], how='left').merge(ma, on=['lab', 'paper_id'], how='left').merge(sa, on=['lab', 'student', 'paper_id'], how='left')
    d['ai'] = d['ai_share_main']
    for c in ('z_lab', 'd_field_zy', 'sa'):
        d[c + '_gap'] = d[c] - d[c + '_allai']
    d.loc[d['year'] < SA_FROM, ['sa', 'sa_allai', 'sa_gap']] = np.nan
    d['unit'] = d['lab'] + '|' + d['student']
    d['pos12'] = d['pos'].le(1)
    d.loc[(d['basis'] == 'paper') & (d['start'].astype(float) <= 2016), 'start'] = pd.NA     # the paper table starts in 2016: a 2016 first paper is left-censored
    d['career'] = d['year'] - d['start'].astype(float) + 1
    d['cohort'] = d['start'].astype(float)
    return d


def wdemean(X, w, g):
    """weighted demeaning of the columns of X within groups g (single fixed effect: exact FWL)."""
    g = pd.factorize(g)[0]
    sw = np.bincount(g, w)
    out = np.empty_like(X, dtype=float)
    for j in range(X.shape[1]):
        out[:, j] = X[:, j] - (np.bincount(g, w * X[:, j]) / np.clip(sw, 1e-12, None))[g]
    return out


def fit(d, y, xs, fe, cl='lab', w='w', dummies=()):
    """y on xs (+ dummy sets) with one absorbed fixed effect `fe`, cluster `cl`; returns {x: {b, lo, hi, p}} and n/units/labs."""
    from scipy import stats
    d = d[d[y].notna() & d[w].notna()].copy()
    if len(d) < 30 or d[cl].nunique() < 8:
        return None
    cols = list(xs)
    parts = [d[cols].astype(float)]
    for dm in dummies:
        D = pd.get_dummies(d[dm], prefix=dm, drop_first=True, dtype=float)
        parts.append(D)
        cols += list(D.columns)
    X = pd.concat(parts, axis=1).to_numpy(float)
    Y = d[y].to_numpy(float)
    wt = d[w].to_numpy(float)
    Z = wdemean(np.column_stack([Y, X]), wt, d[fe].to_numpy())
    Yd, Xd = Z[:, 0], Z[:, 1:]
    keep = Xd.std(0) > 1e-10
    Xd, kcols = Xd[:, keep], [c for c, k in zip(cols, keep) if k]
    if not all(x in kcols for x in xs):
        return None
    XtW = Xd.T * wt
    A = np.linalg.pinv(XtW @ Xd)
    beta = A @ (XtW @ Yd)
    u = Yd - Xd @ beta
    gi = pd.factorize(d[cl])[0]
    sc = np.zeros((gi.max() + 1, Xd.shape[1]))
    np.add.at(sc, gi, Xd * (wt * u)[:, None])
    G, N, K = gi.max() + 1, len(Yd), Xd.shape[1]
    V = A @ (sc.T @ sc) @ A * (G / (G - 1)) * ((N - 1) / max(N - K, 1))
    se = np.sqrt(np.maximum(np.diag(V), 0))
    t = stats.t.ppf(0.975, G - 1)
    res = {}
    for x in xs:
        i = kcols.index(x)
        res[x] = dict(b=float(beta[i]), se=float(se[i]), lo=float(beta[i] - t * se[i]), hi=float(beta[i] + t * se[i]),
                      p=float(2 * stats.t.sf(abs(beta[i] / se[i]), G - 1)) if se[i] > 0 else None)
    res['_n'] = dict(rows=int(N), students=int(d['unit'].nunique()), labs=int(G), schools=int(d['school'].nunique()))
    return res


def student_weights(d, by=('unit',)):
    n = d.groupby(list(by))['unit'].transform('size')
    return 1.0 / n


def sample(d, role, basis, pos):
    s = d[d['start'].notna() & d['role'].isin(role)]
    if basis == 'roster':
        s = s[s['basis'].isin(['roster_span', 'roster_point'])]
    elif basis == 'paper':
        s = s[s['basis'] == 'paper']
    if pos == 'first_second':
        s = s[s['pos12']]
    return s


ROLES = {'phd': ['phd'], 'all_students': ['phd', 'masters', 'undergraduate', 'other_student']}


def cohort_contrast(s, pre_c, nat_c, outcome, cal_fe=False):
    """entry cohorts pre_c vs nat_c at career years 1-3; native=1 for nat_c. With cal_fe the sample is every cohort 2016-2024 (native = cohort >= 2023)."""
    if cal_fe:
        k = s[s['cohort'].between(2016, 2024) & s['career'].between(1, 3) & s['year'].between(2017, 2025)].copy()
        k['nat'] = (k['cohort'] >= 2023).astype(float)
    else:
        k = s[s['career'].between(1, 3) & (s['cohort'].isin(list(pre_c) + list(nat_c)))].copy()
        k['nat'] = k['cohort'].isin(list(nat_c)).astype(float)
        k = k[k['year'] <= 2025]
    if k.empty:
        return None
    k['w'] = student_weights(k)
    k['career_f'] = k['career'].astype(int).astype(str)
    k['year_f'] = k['year'].astype(str)
    r = fit(k, outcome, ['nat'], 'lab', dummies=['career_f'] + (['year_f'] if cal_fe else []))
    if r is None:
        return None
    base = k[(k['nat'] == 0) & k[outcome].notna()]
    r['_base_mean'] = float(np.average(base[outcome], weights=base['w'])) if len(base) else None
    r['_sd'] = float(k[outcome].std())
    return r


def panel_fit(s, outcome, brk, pre_years, post_years):
    """within-student change: student FE + career-year FE; post = post_years. Students need >= 1 first/second-author paper in each window."""
    k = s[s['pos12'] & s['year'].isin(list(pre_years) + list(post_years))].copy()
    k['post'] = k['year'].isin(list(post_years)).astype(float)
    ok = k.groupby('unit')['post'].agg(['min', 'max'])
    both = ok[(ok['min'] == 0) & (ok['max'] == 1)].index
    k = k[k['unit'].isin(both)].copy()
    if k.empty:
        return None, None
    k['w'] = 1.0 / k.groupby(['unit', 'post'])['unit'].transform('size') / 2
    k['career_f'] = k['career'].clip(1, 8).round().astype(int).astype(str)
    dose = k['ai'].fillna(0).where(k['post'] == 1, 0) * 10
    k['post_dose'] = dose
    k['hi'] = 0.0
    ps = k[k['post'] == 1].groupby('unit')['ai'].mean()
    med = ps[ps > 0].median() if (ps > 0).any() else np.nan
    k['hi_student'] = k['unit'].map(ps).ge(med).astype(float) if not np.isnan(med) else 0.0
    k['post_hi'] = k['post'] * k['hi_student']
    k['career_lin'] = k['career'].clip(1, 12)
    r1 = fit(k, outcome, ['post'], 'unit', dummies=['career_f'])
    rn = fit(k, outcome, ['post'], 'unit')
    rl = fit(k, outcome, ['post', 'career_lin'], 'unit')
    r2 = fit(k, outcome, ['post', 'post_dose'], 'unit', dummies=['career_f']) if outcome != 'ai' else None
    r3 = fit(k, outcome, ['post', 'post_hi'], 'unit', dummies=['career_f'])
    if r1 is not None:
        pre = k[(k['post'] == 0) & k[outcome].notna()]
        r1['_student_fe_only'] = rn
        r1['_linear_career'] = rl
        r1['_pre_mean'] = float(np.average(pre[outcome], weights=pre['w'])) if len(pre) else None
        r1['_median_post_ai_of_positive'] = None if np.isnan(med) else float(med)
    return r1, dict(dose=r2, hi=r3)


def coverage(d):
    st = pd.read_parquet(OUT / 'students.parquet')
    ok = st[st['start'].notna()]
    cov = {}
    cov['role_classes_roster'] = st['role'].value_counts().to_dict()
    L = d.drop_duplicates(['unit'])
    cov['linked_units_by_role'] = L['role'].value_counts().to_dict()
    cov['start_basis_linked_phd'] = L[L['role'] == 'phd']['basis'].value_counts().to_dict()
    cov['start_basis_linked_all_students'] = L[L['role'].isin(ROLES['all_students'])]['basis'].value_counts().to_dict()
    cov['start_year_hist_phd'] = {int(k): int(v) for k, v in L[(L['role'] == 'phd') & L['start'].notna()]['start'].astype(int).value_counts().sort_index().items() if 2010 <= k <= 2025}
    sc = []
    for sch, g in d[d['start'].notna() & d['role'].isin(ROLES['all_students'])].groupby('school'):
        u = g.drop_duplicates('unit')
        sc.append(dict(school=sch, units=int(len(u)), phd=int((u['role'] == 'phd').sum()), labs=int(u['lab'].nunique()),
                       roster_basis=int(u['basis'].isin(['roster_span', 'roster_point']).sum()), paper_basis=int((u['basis'] == 'paper').sum()),
                       pre_cohort_1920_phd=int(((u['role'] == 'phd') & u['cohort'].isin([2019, 2020])).sum()),
                       native_cohort_2324_phd=int(((u['role'] == 'phd') & u['cohort'].isin([2023, 2024])).sum()),
                       papers=int(len(g)), first_second=int(g['pos12'].sum())))
    cov['by_school'] = sc
    cov['position_known_share'] = float(d['pos'].notna().mean())
    cov['papers_with_ai'] = float(d['ai'].notna().mean())
    cov['papers_with_z_lab'] = float(d['z_lab'].notna().mean())
    cov['papers_with_sa'] = float(d['sa'].notna().mean())
    cov['link_status'] = d['status'].value_counts().to_dict()
    cov['students_json_rows'] = int(len(st))
    cov['students_with_start'] = int(len(ok))
    return cov


def main():
    d = load()
    cohorts = dict(coverage=coverage(d), design='entry cohorts, career years 1-3; native = cohort 2023-24 vs pre = 2019-20; placebo 2016-17 vs 2019-20', specs={})
    panel = dict(design='within-student: student FE + career-year FE; post 2023-25 vs pre 2019-22; placebo 2020-22 vs 2017-19', specs={})
    for rname, role in ROLES.items():
        for basis in ('any', 'roster', 'paper'):
            for pos in ('all', 'first_second'):
                s = sample(d, role, basis, pos)
                key = f'{rname}|basis={basis}|pos={pos}'
                cohorts['specs'][key] = {}
                panel['specs'][key] = {}
                for o in OUTCOMES:
                    cohorts['specs'][key][o] = dict(
                        main=cohort_contrast(s, (2019, 2020), (2023, 2024), o),
                        placebo=cohort_contrast(s, (2016, 2017), (2019, 2020), o),
                        placebo_1718=cohort_contrast(s, (2017, 2018), (2019, 2020), o),
                        calendar_fe=cohort_contrast(s, None, None, o, cal_fe=True))
                    r1, r23 = panel_fit(s, o, 2023, range(2019, 2023), range(2023, 2026))
                    p1, _ = panel_fit(s, o, 2020, range(2017, 2020), range(2020, 2023))
                    panel['specs'][key][o] = dict(main=r1, moderated=r23, placebo=p1)
                log_ = key
                print(log_, flush=True)
    json.dump(cohorts, open(OUT / 'cohorts.json', 'w'), indent=1, default=float)
    json.dump(panel, open(OUT / 'panel.json', 'w'), indent=1, default=float)
    print('wrote cohorts.json panel.json', flush=True)


if __name__ == '__main__':
    main()
