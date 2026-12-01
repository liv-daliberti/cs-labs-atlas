"""Follow-up experiments on the Distinct-or-converging analyses (owner 2026-12-01: N5, B3, B5, C1, C2/C3, C4, I1). Cosine throughout; paper-lab rows
weighted 1/n_labs; standard errors cluster on lab; post = 2023-2025, placebo = 2019-2022. Every command writes OUT/extras/<cmd>.json.

  n5   E1/E2 inside each OpenAlex subfield (the 'si_by_subfield' block withintopic.py already writes), collected into one table
  b3   why the citation space's 2019-2022 E2 estimate is nonzero: by year, any-flag vs share, reference count, reviews/surveys, topic FE,
       year-standardised instead of lab-standardised distance, and the flagged pre-period papers themselves
  b5   E1/E2 by school and by OpenAlex field (lab + year FE inside each group), with the inverse-variance pooled value and I^2
  c1   expected citations: a lab's core = works cited by >= CORE_MIN of its 2016-2022 papers (leave-one-out for those papers); per paper the
       share of its references in the core, in SDs of the lab's pre papers; on AI share (lab + year FE; + OpenAlex topic FE; placebo)
  c2   the citation shift by year: E1/E2 in the citation space and core share fitted for 2023, 2024, 2025 separately, and band means per year
  c3   concentration of what is cited: per paper the corpus popularity of its cited works (mean log number of citing corpus papers) on AI share;
       per (year, AI band) equal-size draws of papers -> effective number of cited works and the top-1% share
  c4   AI-flagged works among what is cited: of a paper's references to 2023+ works that carry a detector score (our full-text share >= 0.25,
       or the field-300 abstract flag), the flagged share, on the citing paper's AI share; by the cited work's venue type
  i1   can the lab be told from the text? per year, 50 random labs x 6 single-lab papers, nearest leave-one-out lab centroid: top-1 accuracy
       (20 draws); and per paper the identification margin on AI share (lab + year FE). Original and AI-rewritten abstracts, whole paper, citations
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'extras'
META = LR.OUT / 'appendix' / 'meta40.parquet'
F300 = LR.STUDY / 'snapshots' / 'field300-2026-11-08'
P_V1 = 1.2460367611311106e-06          # the study's abstract-detector threshold
HEAVY = 0.25
CORE_MIN = 2
POST, PLAC = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
SPACES = ['abs:specter2_proximity', 'abs:specter2_proximity__allai', 'ft_specter2', 'cites']
REVIEW_RX = re.compile(r'\b(survey|review|overview|tutorial|systematic|perspective|primer|a decade of|state of the art)\b', re.I)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.json').write_text(json.dumps(obj, indent=1, default=float))
    log(wrote=str(OUT / f'{name}.json'))


def fit(d, y, years, fe=('lab',), extra=(), min_rows=300, min_labs=30):
    """y ~ AI share (per 10 points) + year dummies + extra covariates, fixed effects `fe` (within transform), weights w, SE on lab."""
    x = d[d['year'].isin(years) & d[y].notna() & d['ai_share_main'].notna()].copy()
    for f in list(fe) + list(extra):
        x = x[x[f].notna()]
    if len(x) < min_rows or x['lab'].nunique() < min_labs:
        return None
    x['ai10'] = x['ai_share_main'] * 10
    yd = pd.get_dummies(x['year'], prefix='y', drop_first=True, dtype=float)
    x = pd.concat([x, yd], axis=1)
    xs = ['ai10'] + list(extra) + [c for c in yd.columns if x[c].std() > 0]
    for c in [y] + xs:
        x[c] = x[c].astype(float)
    x = LR.within(x, [y] + xs, list(fe) if len(fe) > 1 else fe[0])
    xs = [c for c in xs if x[c].abs().sum() > 1e-9]
    if 'ai10' not in xs:
        return None
    res, n = LR.ols_cluster(x, y, xs, 'lab', 'w')
    return dict(ai_per_10pts=res['ai10'], n=n, labs=int(x['lab'].nunique()), fe=list(fe), extra={k: res[k] for k in extra if k in res})


def b(f):
    return None if f is None else round(f['ai_per_10pts']['b'], 4)


def meta():
    return pd.read_parquet(META, columns=['k', 'venue_type', 'subfield', 'field', 'topic_id'])


def measures(space):
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space)}.parquet')
    return lp.merge(meta(), on='k', how='left')


# ------------------------------------------------------------------ inputs for the citation experiments
def refs():
    """paper key k -> list of referenced OpenAlex work ids (int), for lab papers with an OpenAlex id (labrel refs stage)."""
    r = pd.concat([pd.read_parquet(f) for f in sorted((LR.OUT / 'refs').glob('refs-*.parquet'))]).drop_duplicates('w')
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'oa'])
    sc = sc[sc['oa'].fillna('').str.match(r'^W\d+$')]
    sc['w'] = sc['oa'].str[1:].astype('int64')
    r = r.merge(sc[['k', 'w']], on='w')
    r['refs'] = r['refs'].map(lambda v: np.asarray(v, dtype=np.int64))
    return r[['k', 'w', 'refs']]


def paper_labs():
    """One row per (paper, lab): k, paper_id, year, lab, w = 1/n_labs, pre, ai_share_main, title, + OpenAlex meta."""
    df = LR.papers()
    pl = df[['k', 'paper_id', 'year', 'labs', 'ai_share_main', 'title', 'llm']].explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    pl['w'] = 1.0 / pl['k'].map(df.set_index('k')['labs'].map(len))
    pl['pre'] = pl['year'] <= LR.PRE_LAST
    return pl.merge(meta(), on='k', how='left').reset_index(drop=True)


# ------------------------------------------------------------------ N5
def cmd_n5(a):
    rows = []
    for sp in SPACES:
        f = LR.OUT / f'withintopic_{LR.safe(sp)}.json'
        if not f.exists():
            continue
        for sf, r in json.loads(f.read_text())['si_by_subfield'].items():
            for o in ('z_lab', 'z_field_lab'):
                e = r.get(o)
                if e:
                    x = e['ai_per_10pts']
                    rows.append(dict(space=sp, subfield=sf, outcome=o, b=x['b'], lo=x['lo'], hi=x['hi'], n=e['n'], labs=e['labs'], rows_post=r['rows_post']))
    t = pd.DataFrame(rows)
    summ = {}
    for (sp, o), g in t.groupby(['space', 'outcome']):
        summ[f'{sp}|{o}'] = dict(subfields=len(g), positive_sig=int((g['lo'] > 0).sum()), negative_sig=int((g['hi'] < 0).sum()),
                                 same_sign_as_pooled=int((np.sign(g['b']) == (1 if o == 'z_lab' else -1)).sum()))
    save('n5', dict(rows=t.round(4).to_dict('records'), summary=summ))
    print(t.pivot_table(index=['subfield'], columns=['space', 'outcome'], values='b').round(3).to_string())


# ------------------------------------------------------------------ B3
def cmd_b3(a):
    lp = measures('cites')
    r = refs()
    lp['n_refs'] = lp['k'].map(r.set_index('k')['refs'].map(len))
    lp['log_refs'] = np.log1p(lp['n_refs'])
    lp['review'] = lp['k'].map(LR.papers().set_index('k')['title'].fillna('').str.contains(REVIEW_RX)).astype(float)
    lp['flag_any'] = (lp['ai_share_main'] > 0).astype(float)
    res = dict(main=fit(lp, 'z_field_lab', PLAC), post=fit(lp, 'z_field_lab', POST))
    res['by_year'] = {str(y): fit(lp, 'z_field_lab', [y]) for y in PLAC}
    res['ref_count_control'] = fit(lp, 'z_field_lab', PLAC, extra=('log_refs',))
    res['no_reviews'] = fit(lp[lp['review'] == 0], 'z_field_lab', PLAC)
    res['review_control'] = fit(lp, 'z_field_lab', PLAC, extra=('review',))
    res['topic_fe_kmeans'] = fit(lp, 'z_field_lab', PLAC, fe=('lab', 'topic'))
    res['topic_fe_openalex'] = fit(lp, 'z_field_lab', PLAC, fe=('lab', 'topic_id'))
    res['year_standardised'] = fit(lp, 'd_field_zy', PLAC)
    res['raw_distance'] = fit(lp, 'd_field', PLAC)
    res['flagged_only_share'] = fit(lp[lp['ai_share_main'] > 0], 'z_field_lab', PLAC, min_labs=20)
    pre = lp[lp['year'].isin(PLAC) & lp['ai_share_main'].notna()].drop_duplicates('k')
    fl = pre[pre['ai_share_main'] > 0]
    res['describe'] = dict(papers=len(pre), flagged=len(fl), flagged_share=len(fl) / max(len(pre), 1),
                           refs_flagged=float(fl['n_refs'].median()), refs_unflagged=float(pre.loc[pre['ai_share_main'] == 0, 'n_refs'].median()),
                           review_share_flagged=float(fl['review'].mean()), review_share_unflagged=float(pre.loc[pre['ai_share_main'] == 0, 'review'].mean()),
                           mean_share_flagged=float(fl['ai_share_main'].mean()))
    # the same diagnostics for the text spaces' placebo, for comparison
    res['text_space_placebo'] = {sp: b(fit(measures(sp), 'z_field_lab', PLAC)) for sp in SPACES[:3]}
    tl = LR.papers().set_index('k')['title']
    res['top_flagged_pre_titles'] = [dict(year=int(x.year), share=round(float(x.ai_share_main), 3), title=str(tl.get(x.k, ''))[:140])
                                     for x in fl.sort_values('ai_share_main', ascending=False).head(25).itertuples()]
    save('b3', res)
    log(**{k: b(v) for k, v in res.items() if isinstance(v, dict) and 'ai_per_10pts' in v})


# ------------------------------------------------------------------ B5
def pooled(rows):
    t = pd.DataFrame([r for r in rows if r.get('se')])
    if len(t) < 2:
        return None
    w = 1 / t['se'] ** 2
    m = float((w * t['b']).sum() / w.sum())
    Q = float((w * (t['b'] - m) ** 2).sum())
    k = len(t)
    return dict(pooled=m, se=float(np.sqrt(1 / w.sum())), Q=Q, df=k - 1, I2=max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0, groups=k)


def cmd_b5(a):
    out = {}
    for sp in SPACES:
        lp = measures(sp)
        lp['school'] = lp['lab'].str.split('::').str[0]
        res = {}
        for by in ('school', 'field'):
            res[by] = {}
            for o in ('z_lab', 'z_field_lab'):
                rows = []
                for g, x in lp.groupby(by):
                    f = fit(x, o, POST, min_rows=200, min_labs=15)
                    if f:
                        e = f['ai_per_10pts']
                        rows.append(dict(group=g, b=e['b'], se=e['se'], lo=e['lo'], hi=e['hi'], n=f['n'], labs=f['labs']))
                res[by][o] = dict(rows=rows, pooled=pooled(rows), sig_neg=sum(r['hi'] < 0 for r in rows), sig_pos=sum(r['lo'] > 0 for r in rows))
        out[sp] = res
        log(space=sp, **{f'{by}_{o}': (res[by][o]['pooled'] or {}).get('I2') for by in res for o in res[by]})
    save('b5', out)


# ------------------------------------------------------------------ C1 / C2
def core_shares(pl, r):
    """Per (paper, lab) row: share of the paper's references that are in its lab's 2016-2022 core (works cited by >= CORE_MIN pre papers;
    for a pre paper its own citation is removed first)."""
    rk = r.set_index('k')['refs']
    pl = pl[pl['k'].isin(rk.index)].copy()
    pl['n_refs'] = pl['k'].map(rk.map(len))
    pl = pl[pl['n_refs'] >= 5]
    share = np.full(len(pl), np.nan)
    pos = {i: j for j, i in enumerate(pl.index)}
    for lab, g in pl.groupby('lab', sort=False):
        pre = g[g['pre']]
        if len(pre) < LR.MIN_PRE:
            continue
        allr = np.concatenate([rk[k] for k in pre['k']])
        u, c = np.unique(allr, return_counts=True)
        cnt = dict(zip(u.tolist(), c.tolist()))
        for i, k, isp in zip(g.index, g['k'], g['pre']):
            rs = np.unique(rk[k])
            hits = sum(1 for x in rs.tolist() if cnt.get(x, 0) - (1 if isp else 0) >= CORE_MIN)
            share[pos[i]] = hits / len(rs)
    pl['core_share'] = share
    pl['z_core_lab'] = LR.standardise_within_lab(pl, 'core_share', pl['pre'], LR.MIN_PRE)
    return pl


def band_means(d, y, years):
    rows = []
    edges = [x[0] for x in LR.BANDS] + [LR.BANDS[-1][1]]
    for yr in years:
        x = d[(d['year'] == yr) & d[y].notna() & d['ai_share_main'].notna()].copy()
        x[y] = x[y] - x.groupby('lab')[y].transform('mean') + x[y].mean()     # within lab
        x['band'] = pd.cut(x['ai_share_main'], edges, labels=[b_[2] for b_ in LR.BANDS])
        for band, g in x.groupby('band', observed=True):
            if len(g) >= 50:
                rows.append(dict(year=yr, band=str(band), mean=float(np.average(g[y], weights=g['w'])), n=int(len(g))))
    return rows


def cmd_c1(a):
    pl = core_shares(paper_labs(), refs())
    log(rows=int(pl['core_share'].notna().sum()), labs=int(pl.loc[pl['core_share'].notna(), 'lab'].nunique()))
    res = {}
    for o in ('core_share', 'z_core_lab'):
        res[o] = dict(post=fit(pl, o, POST), topic_fe=fit(pl, o, POST, fe=('lab', 'topic_id')), placebo=fit(pl, o, PLAC),
                      no_llm_titles=fit(pl[~pl['llm'].astype(bool)], o, POST), ref_count_control=fit(pl.assign(log_refs=np.log1p(pl['n_refs'])), o, POST, extra=('log_refs',)))
    pre = pl[pl['pre'] & pl['core_share'].notna()]
    res['describe'] = dict(pre_mean_core_share=float(np.average(pre['core_share'], weights=pre['w'])),
                           by_year={str(y): float(np.average(g['core_share'], weights=g['w'])) for y, g in pl[pl['core_share'].notna()].groupby('year')})
    res['bands_by_year'] = band_means(pl, 'core_share', POST)
    pl[['k', 'lab', 'year', 'w', 'ai_share_main', 'core_share', 'z_core_lab', 'n_refs', 'topic_id']].to_parquet(OUT / 'c1_core.parquet', index=False) if OUT.exists() else None
    save('c1', res)
    log(post=b(res['z_core_lab']['post']), topic=b(res['z_core_lab']['topic_fe']), placebo=b(res['z_core_lab']['placebo']))


def cmd_c2(a):
    lp = measures('cites')
    res = dict(cites={o: {str(y): fit(lp, o, [y]) for y in POST} for o in ('z_lab', 'z_field_lab')},
               cites_bands={o: band_means(lp, o, POST) for o in ('z_lab', 'z_field_lab')})
    cf = OUT / 'c1_core.parquet'
    if cf.exists():
        c = pd.read_parquet(cf)
        res['core'] = {str(y): fit(c, 'z_core_lab', [y]) for y in POST}
    ca = LR.OUT / 'citeage.json'
    if ca.exists():
        res['citeage_by_year'] = json.loads(ca.read_text())['by_year']
    # per-year text-space comparison
    res['abstract'] = {o: {str(y): fit(measures('abs:specter2_proximity'), o, [y]) for y in POST} for o in ('z_lab', 'z_field_lab')}
    save('c2', res)
    log(**{f'{o}_{y}': b(res['cites'][o][y]) for o in res['cites'] for y in res['cites'][o]})


# ------------------------------------------------------------------ C3
def cmd_c3(a):
    r = refs()
    pl = paper_labs()
    yk = pl.drop_duplicates('k').set_index('k')['year']
    r = r[r['k'].isin(yk.index)]
    ex = r[['k', 'refs']].explode('refs').dropna()
    ex['refs'] = ex['refs'].astype('int64')
    ex = ex.drop_duplicates()
    pop = ex.groupby('refs').size()                    # number of corpus papers citing the work
    ex['pop'] = ex['refs'].map(pop) - 1               # without the citing paper itself
    per = ex.groupby('k')['pop'].agg(lambda v: float(np.mean(np.log1p(v)))).rename('cite_pop')
    nref = ex.groupby('k').size()
    pl['cite_pop'] = pl['k'].map(per)
    pl.loc[pl['k'].map(nref).fillna(0) < 5, 'cite_pop'] = np.nan
    pl['z_pop_lab'] = LR.standardise_within_lab(pl, 'cite_pop', pl['pre'], LR.MIN_PRE)
    res = {o: dict(post=fit(pl, o, POST), topic_fe=fit(pl, o, POST, fe=('lab', 'topic_id')), placebo=fit(pl, o, PLAC)) for o in ('cite_pop', 'z_pop_lab')}
    res['bands_by_year'] = band_means(pl, 'cite_pop', POST)
    # concentration: equal-size draws of papers per (year, band)
    rng = np.random.default_rng(20261201)
    pp = pl.drop_duplicates('k')[['k', 'year', 'ai_share_main']].dropna()
    pp = pp[pp['k'].isin(nref[nref >= 5].index)]
    edges = [0, 1e-9, 0.10, 0.25, 1.01]; labels = ['0', '<10%', '10-25%', '25%+']
    pp['band'] = pd.cut(pp['ai_share_main'], edges, labels=labels, include_lowest=True, right=False)
    refk = ex.groupby('k')['refs'].apply(np.asarray)
    N, D = 400, 30
    conc = []
    for (y, band), g in pp.groupby(['year', 'band'], observed=True):
        if len(g) < N:
            continue
        effs, tops = [], []
        for _ in range(D):
            ks = rng.choice(g['k'].to_numpy(), N, replace=False)
            allr = np.concatenate([refk[k] for k in ks])
            _, c = np.unique(allr, return_counts=True)
            p = c / c.sum()
            effs.append(float(np.exp(-(p * np.log(p)).sum()) / c.sum()))       # effective number of cited works per citation
            cs = np.sort(c)[::-1]
            tops.append(float(cs[:max(1, len(cs) // 100)].sum() / c.sum()))  # share of citations to the top 1% of cited works
        conc.append(dict(year=int(y), band=str(band), papers=int(len(g)), eff_per_cite=float(np.mean(effs)), eff_lo=float(np.percentile(effs, 2.5)),
                         eff_hi=float(np.percentile(effs, 97.5)), top1_share=float(np.mean(tops)), top1_lo=float(np.percentile(tops, 2.5)), top1_hi=float(np.percentile(tops, 97.5))))
    res['concentration'] = dict(draw_papers=N, draws=D, rows=conc)
    save('c3', res)
    log(pop_post=b(res['z_pop_lab']['post']), topic=b(res['z_pop_lab']['topic_fe']), placebo=b(res['z_pop_lab']['placebo']))


# ------------------------------------------------------------------ C4
def cmd_c4(a):
    r = refs()
    pl = paper_labs()
    # scores of citable 2023+ works: our corpus (full-text share), the field-300 abstract flag
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['oa', 'year', 'ai_share_main'])
    sc = sc[sc['oa'].fillna('').str.match(r'^W\d+$') & sc['ai_share_main'].notna() & (sc['year'] >= LR.POST_FIRST)]
    ours = pd.Series((sc['ai_share_main'] >= HEAVY).astype(float).to_numpy(), index=sc['oa'].str[1:].astype('int64')).groupby(level=0).max()
    fp = pd.read_parquet(F300 / 'tables' / 'papers.parquet', columns=['work', 'year'])
    fp = fp[fp['year'] >= LR.POST_FIRST]
    ab = pd.read_parquet(F300 / 'ai' / 'abstract_scores.parquet', columns=['paper_id', 'p_v1'])
    ab = ab[ab['paper_id'].fillna('').str.match(r'^W\d+$')]
    ab['work'] = ab['paper_id'].str[1:].astype('int64')
    f3 = fp.merge(ab[['work', 'p_v1']], on='work')
    f300 = pd.Series((f3['p_v1'] >= P_V1).astype(float).to_numpy(), index=f3['work'].to_numpy()).groupby(level=0).max()
    srcf = LR.OUT / 'gini' / 'field300_sources.parquet'
    stype = pd.read_parquet(srcf).set_index('work')['source_type'] if srcf.exists() else pd.Series(dtype=object)
    ex = r[['k', 'refs']].explode('refs').dropna()
    ex['refs'] = ex['refs'].astype('int64')
    # own-lab citations: a cited work that is a paper of one of the citing paper's labs (labs cite themselves and share a writing style)
    lab_rows = LR.papers()[['k', 'labs']]
    sc2 = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'oa'])
    sc2 = sc2[sc2['oa'].fillna('').str.match(r'^W\d+$')].merge(lab_rows, on='k')
    cited_labs = pd.Series(sc2['labs'].map(set).to_numpy(), index=sc2['oa'].str[1:].astype('int64')).groupby(level=0).agg(lambda v: set().union(*v))
    citing_labs = lab_rows.set_index('k')['labs'].map(set)
    res = dict(base={})
    variants = []
    for name, s in (('ours_fulltext', ours), ('field300_abstract', f300)):
        e = ex[ex['refs'].isin(s.index)].copy()
        e['flag'] = e['refs'].map(s)
        cl = e['refs'].map(cited_labs)
        own = [bool(c) and isinstance(c, set) and bool(c & citing_labs.get(k, set())) for k, c in zip(e['k'], cl)]
        e['own_lab'] = own
        res['base'][name + '_own_lab_citation_share'] = float(np.mean(own))
        for tag, ee in (('', e), ('_no_own_lab', e[~e['own_lab']])):
            variants.append((name + tag, ee))
    for name, e in variants:
        s = ours if name.startswith('ours') else f300
        per = e.groupby('k')['flag'].agg(['mean', 'size'])
        col = f'cited_flag_{name}'
        pl[col] = pl['k'].map(per['mean'].where(per['size'] >= 2))
        res['base'][name] = dict(cited_works=int(e['refs'].nunique()), citations=int(len(e)), flagged_share_of_citations=float(e['flag'].mean()),
                                 flagged_share_of_works=float(s.mean()), citing_papers=int(per.index.nunique()))
        res[name] = dict(post=fit(pl, col, POST), topic_fe=fit(pl, col, POST, fe=('lab', 'topic_id')), no_llm_titles=fit(pl[~pl['llm'].astype(bool)], col, POST),
                         by_citing_venue={vt: fit(pl[pl['venue_type'] == vt], col, POST, min_labs=20) for vt in ('journal', 'conference', 'repository')},
                         bands_by_year=band_means(pl, col, POST))
        if name == 'field300_abstract' and len(stype):
            e['stype'] = e['refs'].map(stype)
            res['flagged_share_by_cited_source_type'] = {str(t): dict(citations=int(len(g)), flagged=float(g['flag'].mean())) for t, g in e.groupby('stype') if len(g) >= 200}
        log(source=name, post=b(res[name]['post']), topic=b(res[name]['topic_fe']))
    save('c4', res)


# ------------------------------------------------------------------ I1
def cmd_i1(a):
    rng = np.random.default_rng(20261201)
    df = LR.papers()
    out = {}
    for sp in a.space or SPACES:
        idx, V = LR.space(sp, df)
        sub = df.iloc[idx][['k', 'year', 'labs', 'ai_share_main']].reset_index(drop=True)
        sub['r'] = np.arange(len(sub))
        sub = sub[sub['labs'].map(len) == 1].copy()
        sub['lab'] = sub['labs'].map(lambda v: v[0])
        acc, margins = {}, []
        for y in range(LR.FIRST, LR.LAST + 1):
            g = sub[sub['year'] == y]
            cnt = g.groupby('lab').size()
            elig = cnt[cnt >= 6].index.to_numpy()
            if len(elig) < 60:
                continue
            # fixed-size task: 50 labs x 6 papers, leave-one-out nearest centroid
            draws = []
            for _ in range(20):
                labs = rng.choice(elig, 50, replace=False)
                rows = np.stack([rng.choice(g.loc[g['lab'] == l, 'r'].to_numpy(), 6, replace=False) for l in labs])   # 50 x 6
                X = V[rows]                                                     # 50 x 6 x d
                S = X.sum(1)                                                    # 50 x d
                C = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
                ok = 0
                for li in range(50):
                    for j in range(6):
                        x = X[li, j]
                        own = S[li] - x; own /= max(np.linalg.norm(own), 1e-12)
                        sims = C @ x; sims[li] = own @ x
                        ok += int(np.argmax(sims) == li)
                draws.append(ok / 300)
            acc[str(y)] = dict(top1=float(np.mean(draws)), lo=float(np.percentile(draws, 2.5)), hi=float(np.percentile(draws, 97.5)), eligible_labs=int(len(elig)), chance=0.02)
            # identification margin for every paper of an eligible lab: sim to own LOO centroid - best other eligible-lab centroid
            ge = g[g['lab'].isin(elig)]
            li, labs = pd.factorize(ge['lab'])
            X = V[ge['r'].to_numpy()]
            S = np.zeros((len(labs), V.shape[1]), np.float32); np.add.at(S, li, X)
            C = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
            own = S[li] - X; own /= np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-12)
            so = (own * X).sum(1)
            SS = X @ C.T; SS[np.arange(len(X)), li] = -9
            margins.append(pd.DataFrame(dict(k=ge['k'].to_numpy(), lab=ge['lab'].to_numpy(), year=y, ai_share_main=ge['ai_share_main'].to_numpy(),
                                             margin=so - SS.max(1), correct=(so > SS.max(1)).astype(float), w=1.0)))
            log(space=sp, year=y, top1=acc[str(y)]['top1'], eligible=len(elig))
        m = pd.concat(margins, ignore_index=True)
        m['z_margin_year'] = (m['margin'] - m.groupby('year')['margin'].transform('mean')) / m.groupby('year')['margin'].transform('std')
        out[sp] = dict(accuracy_by_year=acc,
                       margin=dict(post=fit(m, 'z_margin_year', POST), placebo=fit(m, 'z_margin_year', PLAC)),
                       correct=dict(post=fit(m, 'correct', POST), placebo=fit(m, 'correct', PLAC)))
        log(space=sp, margin_post=b(out[sp]['margin']['post']), placebo=b(out[sp]['margin']['placebo']))
    save('i1' + ('_' + '_'.join(LR.safe(s) for s in a.space) if a.space else ''), out)


# ------------------------------------------------------------------ page data: the Citations page (owner 2026-12-01: "a separate citation page / citation story")
def _pool_block():
    """The narrower-pool check within topic (ladder.py pool): per year, AI-heavy vs unflagged pools of equal size, topic-matched and raw, with
    lab-bootstrap intervals for the gaps and for the topic part of the raw gap. None until ladder.py pool has run with the bootstrap."""
    f = LR.OUT / 'ladder' / 'pool.json'
    if not f.exists():
        return None
    p = json.loads(f.read_text())
    if 'gaps' not in p:
        return None
    r4 = lambda v: None if v is None else (round(v, 4) if not isinstance(v, list) else [round(x, 4) for x in v])
    return dict(heavy_cut=p['heavy'], draws=p['draws'], jackknife_groups=p.get('jackknife_groups'),
                rows=[{k: (r4(v) if isinstance(v, (float, list)) else v) for k, v in g.items()} for g in p['gaps']])


def cmd_site(a):
    """OUT/extras/citations.json: the citation story in one file. Estimates are per 10 percentage points of the paper's AI share (2023-2025, lab +
    year fixed effects unless named), with 95% intervals; z_ outcomes are in SDs of the lab's own 2016-2022 papers."""
    def est(f):
        if not f:
            return None
        x = f['ai_per_10pts']
        return dict(b=round(x['b'], 5), lo=round(x['lo'], 5), hi=round(x['hi'], 5), n=f['n'], labs=f['labs'])
    def three(d, post='post', topic='topic_fe', plac='placebo'):
        return dict(post=est(d.get(post)), topic_fe=est(d.get(topic)), placebo=est(d.get(plac)))
    J = lambda n: json.loads((OUT / f'{n}.json').read_text())
    fc = json.loads((LR.OUT / 'fit_cites.json').read_text())
    c1, c2, c3, c4, b3, b5 = J('c1'), J('c2'), J('c3'), J('c4'), J('b3'), J('b5')
    ca = json.loads((LR.OUT / 'citeage.json').read_text())
    cov = pd.read_csv(LR.OUT / 'cites_coverage.csv', index_col=0).iloc[:, 0]
    i1 = J('i1_cites').get('cites', {}) if (OUT / 'i1_cites.json').exists() else {}
    out = dict(
        generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), years=[LR.FIRST, LR.LAST], post=[LR.POST_FIRST, LR.LAST],
        coverage=dict(citation_vector_share_by_year={str(k): round(float(v), 4) for k, v in cov.items() if LR.FIRST <= int(k) <= LR.LAST},
                      citeage_coverage=round(ca['coverage'], 4)),
        headline=dict(
            own_lab_space=three(fc['E1'], 'post', 'post_topic_fe', 'placebo_2019_2022'),
            core=dict(three(c1['z_core_lab']), no_llm_titles=est(c1['z_core_lab']['no_llm_titles']), ref_count_control=est(c1['z_core_lab']['ref_count_control'])),
            other_labs_space=three(fc['E2']['z_field_lab'], 'post', 'post_topic_fe', 'placebo_2019_2022'),
            popularity=three(c3['z_pop_lab']),
            cite_age=three(ca['fits']['cite_age'], 'post', 'post_topic_fe', 'placebo_2019_2022')),
        core=dict(pre_mean_share=round(c1['describe']['pre_mean_core_share'], 4), share_by_year={k: round(v, 4) for k, v in c1['describe']['by_year'].items()},
                  share_per_10pts=three(c1['core_share']), core_min=CORE_MIN,
                  bands_by_year=[dict(r, mean=round(r['mean'], 5)) for r in c1['bands_by_year']]),
        by_year=dict(own_lab_space={y: est(f) for y, f in c2['cites']['z_lab'].items()}, other_labs_space={y: est(f) for y, f in c2['cites']['z_field_lab'].items()},
                     core={y: est(f) for y, f in c2.get('core', {}).items()}, abstract_other_labs={y: est(f) for y, f in c2['abstract']['z_field_lab'].items()}),
        cite_age=dict(pre_mean=round(ca['pre_mean'], 3), by_year=ca['by_year']),
        concentration=c3['concentration'],
        concentration_within_topic=_pool_block(),
        ai_cited=dict(base={k: v for k, v in c4['base'].items()},
                      fits={k: dict(post=est(c4[k]['post']), topic_fe=est(c4[k]['topic_fe']), no_llm_titles=est(c4[k]['no_llm_titles']),
                                    by_citing_venue={vt: est(f) for vt, f in c4[k]['by_citing_venue'].items()})
                            for k in ('ours_fulltext', 'ours_fulltext_no_own_lab', 'field300_abstract', 'field300_abstract_no_own_lab') if k in c4},
                      bands_by_year=c4['field300_abstract_no_own_lab']['bands_by_year'],
                      by_cited_source_type=c4.get('flagged_share_by_cited_source_type'), heavy_cut=HEAVY),
        placebo_check=dict(main=est(b3['main']), by_year={y: est(f) for y, f in b3['by_year'].items()},
                           checks={k: est(b3[k]) for k in ('ref_count_control', 'no_reviews', 'topic_fe_openalex', 'year_standardised', 'flagged_only_share')},
                           describe=b3['describe'], text_space_placebo=b3['text_space_placebo']),
        schools=dict(own_lab=dict(pooled=b5['cites']['school']['z_lab']['pooled'], sig_pos=b5['cites']['school']['z_lab']['sig_pos'], sig_neg=b5['cites']['school']['z_lab']['sig_neg'],
                                  groups=len(b5['cites']['school']['z_lab']['rows'])),
                     other_labs=dict(pooled=b5['cites']['school']['z_field_lab']['pooled'], sig_pos=b5['cites']['school']['z_field_lab']['sig_pos'],
                                     sig_neg=b5['cites']['school']['z_field_lab']['sig_neg'], groups=len(b5['cites']['school']['z_field_lab']['rows']))),
        identifiability={y: dict(top1=round(v['top1'], 4), lo=round(v['lo'], 4), hi=round(v['hi'], 4)) for y, v in i1.get('accuracy_by_year', {}).items()})
    kf = LR.OUT / 'k1' / 'k1.json'
    if kf.exists():   # K1: labs in AI-heavy fields vs the rest, half-year event study (labrel/k1.py)
        k = json.loads(kf.read_text())
        out['fields_after_2022'] = dict(labs=k['labs'], exposed_subfields=k['exposed_subfields'],
                                        half_year={o: dict(ref=r['half_year']['ref'], rows=r['dated_rows'], betas={p: {q: round(v, 5) for q, v in e.items()} for p, e in r['half_year']['betas'].items()})
                                                   for o, r in k['results'].items() if 'half_year' in r},
                                        did={o: {q: round(v, 5) if isinstance(v, float) else v for q, v in r['did'].items()} for o, r in k['results'].items()})
    txt = json.dumps(out, separators=(',', ':'), default=float)
    assert '2026' not in re.sub(r'"generated":"[^"]*"', '', txt), 'no 2026 in the page data (owner rule)'
    (OUT / 'citations.json').write_text(txt)
    log(wrote=str(OUT / 'citations.json'), bytes=len(txt))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['n5', 'b3', 'b5', 'c1', 'c2', 'c3', 'c4', 'i1', 'site'])
    ap.add_argument('--space', nargs='*', default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
