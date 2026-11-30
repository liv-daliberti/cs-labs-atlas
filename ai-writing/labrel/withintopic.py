"""Within-topic analyses (owner notes 2026-11-30: "within topic <- AI-heavy use; de-meaning procedure; within-topic mean citations; variance around
the mean; a within-topic fixed effect model; topics in the SI"). OpenAlex primary topic / subfield of every lab paper (appendix.py meta40). Cosine.

  withintopic.py run --space S      -> OUT/withintopic_<S>.json
    si          E1 (own-lab distance) and E2 (distance to other labs) estimated separately inside each OpenAlex subfield with enough rows
    topic_fe    E1 / E2 with OpenAlex-topic fixed effects (instead of the k-means topics of labrel.py)
    centre      cosine distance of a paper to its (topic, year) centroid, leaving itself out, in SDs of that topic-year's distances; regressed on AI
                share with topic-year and lab fixed effects: do AI-heavy papers sit nearer the middle of their topic?
    citations   log(1 + citations) de-meaned within (topic, year): the mean deviation (cited more or less than topic peers) and the absolute
                deviation (spread around the topic mean, the variance question), each on AI share with topic-year and lab fixed effects
Weights 1/n_labs per paper-lab row; standard errors cluster on lab. Post = 2023-2025; placebo = 2019-2022.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

META = LR.OUT / 'appendix' / 'meta40.parquet'
MIN_SI_ROWS, MIN_TY = 1500, 10


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def fit(d, y, years, fe):
    x = d[d['year'].isin(years) & d[y].notna() & d['ai_share_main'].notna()].copy()
    for f in fe:
        x = x[x[f].notna()]
    if len(x) < 300 or x['lab'].nunique() < 30:
        return None
    x['ai10'] = x['ai_share_main'] * 10
    yd = pd.get_dummies(x['year'], prefix='y', drop_first=True, dtype=float)
    x = pd.concat([x, yd], axis=1)
    xs = ['ai10'] + [c for c in yd.columns if x[c].std() > 0]
    x[y] = x[y].astype(float)
    x = LR.within(x, [y] + xs, list(fe) if len(fe) > 1 else fe[0])
    xs = [c for c in xs if x[c].abs().sum() > 1e-9]
    if 'ai10' not in xs:
        return None
    res, n = LR.ols_cluster(x, y, xs, 'lab', 'w')
    return dict(ai_per_10pts=res['ai10'], n=n, labs=int(x['lab'].nunique()), fe=list(fe))


def centre_distance(df, V, idx):
    """Per paper: cosine distance to its (topic, year) centroid without itself, z-scored within the topic-year."""
    sub = df.iloc[idx][['k', 'year', 'topic_id']].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    out = np.full(len(sub), np.nan)
    for (t, y), g in sub.dropna(subset=['topic_id']).groupby(['topic_id', 'year']):
        if len(g) < MIN_TY:
            continue
        r = g['r'].to_numpy(); X = V[r]; S = X.sum(0)
        C = S[None, :] - X
        C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-12)
        d = 1.0 - (X * C).sum(1)
        sd = d.std()
        if sd > 0:
            out[r] = (d - d.mean()) / sd
    sub['z_centre'] = out
    return sub[['k', 'z_centre']]


def cmd_run(a):
    meta = pd.read_parquet(META, columns=['k', 'topic_id', 'subfield', 'cited_by'])
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(a.space)}.parquet')
    lp = lp.merge(meta, on='k', how='left')
    lp['ty'] = lp['topic_id'].astype(str) + ':' + lp['year'].astype(str)
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), topic_coverage=float(lp['topic_id'].notna().mean()))
    # topic_fe: OpenAlex topics as fixed effects
    res['topic_fe'] = {o: dict(post=fit(lp, o, post, ('lab', 'topic_id')), placebo=fit(lp, o, plac, ('lab', 'topic_id'))) for o in ('z_lab', 'z_field_lab')}
    # si: per subfield
    si = {}
    for sf, g in lp[lp['year'].isin(post)].groupby('subfield'):
        if len(g) < MIN_SI_ROWS:
            continue
        si[sf] = {o: fit(lp[lp['subfield'] == sf], o, post, ('lab',)) for o in ('z_lab', 'z_field_lab')}
        si[sf]['rows_post'] = int(len(g))
    res['si_by_subfield'] = si
    log(si_subfields=len(si))
    # centre: distance to the topic-year centre in this space
    df = LR.papers().merge(meta[['k', 'topic_id']], on='k', how='left')
    idx, V = LR.space(a.space, df)
    zc = centre_distance(df, V, idx)
    lp = lp.merge(zc, on='k', how='left')
    res['centre'] = dict(post=fit(lp, 'z_centre', post, ('lab', 'ty')), placebo=fit(lp, 'z_centre', plac, ('lab', 'ty')))
    # citations within topic-year
    lp['lc'] = np.log1p(lp['cited_by'].astype(float))
    pp = lp.drop_duplicates('k')[['k', 'ty', 'lc']].copy()     # de-mean once per paper (a paper in several labs is one paper)
    pp['dev'] = pp['lc'] - pp.groupby('ty')['lc'].transform('mean')
    lp['cite_dev'] = lp['k'].map(pp.set_index('k')['dev'])
    lp['cite_absdev'] = lp['cite_dev'].abs()
    res['citations'] = {o: dict(post=fit(lp, o, post, ('lab', 'ty')), placebo=fit(lp, o, plac, ('lab', 'ty'))) for o in ('cite_dev', 'cite_absdev')}
    out = LR.OUT / f'withintopic_{LR.safe(a.space)}.json'
    out.write_text(json.dumps(res, indent=1))
    log(wrote=str(out), centre=res['centre']['post'] and res['centre']['post']['ai_per_10pts'], cites=res['citations']['cite_absdev']['post'] and res['citations']['cite_absdev']['post']['ai_per_10pts'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--space', default='ft_specter2')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
