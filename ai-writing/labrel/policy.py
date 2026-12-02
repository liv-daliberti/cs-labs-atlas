"""X2 (2026-12-01): policy / access shocks that move AI WRITING but not the field.

  policy.py run   Design B (China/HK schools vs the rest: monthly AI-share curve, K1-style half-year event studies of AI share and the
                  citation / abstract own-lab distances with group x period terms, school-level ML exposure x period control, pre-2022 flag
                  rates) and Design A as a descriptive venue-year table (title-matched lab papers; no IV, no reduced form).
Writing date: arXiv v1 `created` (revision.sqlite matches, exact DOI/title pairing) where the paper has one, else OpenAlex publication_date
(k1/dates.parquet). Outputs -> OUT/policy.json.
"""
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import k1 as K1  # noqa: E402
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'policy'
REVDB = Path('/n/fs/resemble/homogenizing-science/code/ai-writing/data/revision/revision.sqlite')
MAINLAND = ['tsinghua', 'pku', 'sjtu', 'zju', 'ustc', 'hit', 'seu', 'uestc', 'whu']
HK = ['cuhk', 'hkust']
CNHK = MAINLAND + HK
SPACES = {'cites': 'cites|z_lab', 'abs': 'abs:specter2_proximity|z_lab'}


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def writing_dates():
    p = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'paper_id'])
    db = sqlite3.connect(f'file:{REVDB}?mode=ro', uri=True)
    m = pd.read_sql('select paper_id, created from matches where created is not null and created != ""', db)
    a = p.merge(m, on='paper_id')[['k', 'created']].rename(columns={'created': 'arxiv'})
    o = pd.read_parquet(K1.OUT / 'dates.parquet').rename(columns={'date': 'oa'})
    d = p[['k']].merge(a.drop_duplicates('k'), on='k', how='left').merge(o.drop_duplicates('k'), on='k', how='left')
    d['t_arxiv'] = pd.to_datetime(d['arxiv'], errors='coerce')
    d['t_oa'] = pd.to_datetime(d['oa'], errors='coerce')
    d['t'] = d['t_arxiv'].fillna(d['t_oa'])
    d['src'] = np.where(d['t_arxiv'].notna(), 'arxiv_v1', np.where(d['t_oa'].notna(), 'openalex', 'none'))
    return d[['k', 't', 'src']]


def rows():
    df = LR.papers()[['k', 'year', 'labs', 'ai_share_main']]
    n = df['labs'].map(len)
    pl = df.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    pl['w'] = 1.0 / pl['k'].map(df.set_index('k')['labs'].map(len))
    pl['school'] = pl['lab'].str.split('::').str[0]
    pl['ai_pts'] = 100 * pl['ai_share_main']
    pl['cn'] = pl['school'].isin(CNHK).astype(float)
    del n
    return pl


def wmean(g, y):
    g = g[g[y].notna()]
    return float(np.average(g[y], weights=g['w'])) if len(g) and g['w'].sum() > 0 else None


def boot_ci(g, y, B=300, seed=0):
    """paper-lab rows; resample labs (cluster) for the group mean."""
    g = g[g[y].notna()]
    labs = g['lab'].unique()
    if len(g) < 5:
        return None
    rng = np.random.default_rng(seed)
    by = {l: x for l, x in g.groupby('lab')}
    out = []
    for _ in range(B):
        s = pd.concat([by[l] for l in rng.choice(labs, len(labs))])
        out.append(np.average(s[y], weights=s['w']))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def event_group(d, y, period, ref, expo):
    """y = sum_t b_t [period_t x CN/HK] + sum_t c_t [period_t x exposure_z] + lab FE + period FE; SE on lab. exposure z-scored lab share."""
    x = d[d[y].notna() & d[period].notna() & d['expo'].notna()].copy()
    ps = sorted(p for p in x[period].unique() if p != ref)
    cols = []
    for p in ps:
        x[f'g_{p}'] = ((x[period] == p) & (x['cn'] == 1)).astype(float); cols.append(f'g_{p}')
    ctl = []
    if expo:
        for p in ps:
            x[f'e_{p}'] = (x[period] == p) * x['expo']; ctl.append(f'e_{p}')
    x[y] = x[y].astype(float)
    x = LR.within(x, [y] + cols + ctl, ['lab', period])
    res, n = LR.ols_cluster(x, y, cols + ctl, 'lab', 'w')
    return dict(n=n, labs=int(x['lab'].nunique()), cn_labs=int(x.loc[x['cn'] == 1, 'lab'].nunique()),
                betas={c[2:]: dict(b=res[c]['b'], lo=res[c]['lo'], hi=res[c]['hi']) for c in cols})


def cmd_run():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    e, hi, lo = K1.exposure()
    ez = ((e - e.mean()) / e.std()).rename('expo')
    pl = rows().merge(writing_dates(), on='k', how='left')
    pl = pl.merge(ez, left_on='lab', right_index=True, how='left')
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), groups=dict(mainland=MAINLAND, hk=HK))
    out['dating'] = {g: pl[pl['cn'] == v].groupby('src')['w'].sum().div(pl[pl['cn'] == v]['w'].sum()).round(3).to_dict() for g, v in (('cnhk', 1.0), ('other', 0.0))}
    out['dating_by_year'] = pl[pl['year'].between(2021, 2025)].groupby(['year', 'src'])['w'].sum().unstack().div(
        pl[pl['year'].between(2021, 2025)].groupby('year')['w'].sum(), axis=0).round(3).to_dict('index')
    out['labs'] = dict(cnhk=int(pl.loc[pl['cn'] == 1, 'lab'].nunique()), other=int(pl.loc[pl['cn'] == 0, 'lab'].nunique()),
                       cnhk_with_exposure=int(pl.loc[(pl['cn'] == 1) & pl['expo'].notna(), 'lab'].nunique()))
    out['exposure_mean'] = dict(cnhk=float(e[[l for l in e.index if l.split('::')[0] in CNHK]].mean()), other=float(e[[l for l in e.index if l.split('::')[0] not in CNHK]].mean()))
    # (a) pre-2022 flag rates (points) and school-level
    pre = pl[pl['year'].between(2016, 2021)]
    out['pre2022_flag_pts'] = dict(cnhk=wmean(pre[pre['cn'] == 1], 'ai_pts'), other=wmean(pre[pre['cn'] == 0], 'ai_pts'),
                                   by_school={s: wmean(g, 'ai_pts') for s, g in pre[pre['school'].isin(CNHK)].groupby('school')},
                                   cnhk_ci=boot_ci(pre[pre['cn'] == 1], 'ai_pts'), other_ci=boot_ci(pre[pre['cn'] == 0], 'ai_pts'))
    # monthly and quarterly AI-share curves 2022-07..2025-12
    d = pl[pl['t'].notna() & (pl['t'] >= '2022-07-01') & (pl['t'] < '2026-01-01')].copy()
    d['month'] = d['t'].dt.to_period('M').astype(str)
    d['quarter'] = d['t'].dt.to_period('Q').astype(str)
    for key in ('month', 'quarter'):
        out[f'curve_{key}'] = {g: {m: dict(mean=wmean(x, 'ai_pts'), n=int(len(x))) for m, x in d[d['cn'] == v].groupby(key)} for g, v in (('cnhk', 1.0), ('other', 0.0))}
    for sub, name in ((d['school'].isin(MAINLAND), 'mainland'), (d['school'].isin(HK), 'hk')):
        out[f'curve_quarter_{name}'] = {m: dict(mean=wmean(x, 'ai_pts'), n=int(len(x))) for m, x in d[sub].groupby('quarter')}
    # (b,d) event studies by half-year with group x period and exposure x period
    allp = pl[pl['t'].notna() & (pl['t'].dt.year.between(2019, 2025))].copy()
    allp['half'] = allp['t'].dt.year.astype(str) + 'H' + np.where(allp['t'].dt.month <= 6, '1', '2')
    allp['qtr'] = allp['t'].dt.to_period('Q').astype(str)
    res = {}
    sets = {'ai_share': allp, 'cites': None, 'abs': None}
    for nm, sp in (('cites', 'cites'), ('abs', 'abs:specter2_proximity')):
        m = pd.read_parquet(LR.OUT / f'measures_{LR.safe(sp)}.parquet', columns=['k', 'lab', 'z_lab'])
        sets[nm] = allp.merge(m, on=['k', 'lab'], how='inner')
    for nm, x in sets.items():
        y = 'ai_pts' if nm == 'ai_share' else 'z_lab'
        res[nm] = {}
        for per, ref in (('half', '2022H2'), ('qtr', '2022Q3')):
            for ctl in (False, True):
                res[nm][f'{per}|exposure_ctl={ctl}'] = event_group(x, y, per, ref, ctl)
        log(done=nm, s=round(time.time() - t0))
    out['event'] = res
    # lab-pair-free exposure tertile cut: raw half-year means by group x exposure tertile for ai share
    allp['tert'] = np.where(allp['lab'].map(hi) == True, 'high', np.where(allp['lab'].map(lo) == True, 'low', 'mid'))  # noqa: E712
    out['half_means_ai_by_group_tertile'] = {f'{g}|{t}': {h: wmean(x, 'ai_pts') for h, x in s.groupby('half')} for (g, t), s in allp.assign(g=np.where(allp['cn'] == 1, 'cnhk', 'other')).groupby(['g', 'tert'])}
    out['design_a'] = design_a(pl)
    (OUT / 'policy.json').write_text(json.dumps(out, indent=1, default=float))
    log(wrote=str(OUT / 'policy.json'), s=round(time.time() - t0))


DEADLINES = {('icml', 2023): '2023-01-26', ('neurips', 2023): '2023-05-17', ('iclr', 2024): '2023-09-28', ('icml', 2024): '2024-02-01', ('icml', 2025): '2025-01-30', ('iclr', 2025): '2024-10-01'}


def design_a(pl):
    """Lab papers title-matched to the field venue lists; descriptive AI share by venue-year (venue-year = field list's year label)."""
    p = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'title', 'ai_share_main', 'usable'])
    f = pd.read_parquet(LR.E32.parent / 'entropy32-20261123-field' / 'papers.parquet', columns=['title', 'year', 'v'])
    nt = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower())  # noqa: E731
    f['t'] = f['title'].map(nt); p['t'] = p['title'].map(nt)
    f = f[f['v'].isin(['icml', 'neurips', 'iclr', 'iclr-or', 'iclr-arxiv', 'neurips25-arxiv'])].copy()
    f['v'] = f['v'].str.replace(r'-or|-arxiv|25', '', regex=True)
    f = f.drop_duplicates('t')
    x = p.merge(f[['t', 'v', 'year']].rename(columns={'year': 'vy'}), on='t')
    x = x[x['usable'] & x['vy'].between(2021, 2025)]
    x['pts'] = 100 * x['ai_share_main']
    rows_ = {}
    for (v, y), g in x.groupby(['v', 'vy']):
        r = np.random.default_rng(0)
        bs = [r.choice(g['pts'].to_numpy(), len(g)).mean() for _ in range(500)]
        rows_[f'{v}{y}'] = dict(n=int(len(g)), mean_pts=float(g['pts'].mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                                deadline=DEADLINES.get((v, y)))
    lab = pl[['k', 'lab']].merge(x[['k', 'v', 'vy']], on='k')
    multi = lab[lab['vy'] == 2023].groupby('lab')['v'].nunique()
    return dict(venue_year=rows_, labs_with_2_or_more_venues_in_2023=int((multi >= 2).sum()), labs_with_2023_papers=int(len(multi)))


if __name__ == '__main__':
    if sys.argv[1:] == ['run']:
        cmd_run()
    else:
        raise SystemExit(__doc__)
