"""N4 for the Distinct-or-converging measures: is anything an artefact of fitting the space on post-ChatGPT papers? labrel.py centres every space on
the mean of ALL papers (2016-2025), fits the 100 k-means topics (topic fixed effects) on all papers, and the citation space's TF-IDF + SVD on all
papers. Here every one of those is fitted on 2016-2022 papers only and applied to every paper; E1 / E2 / novelty are then recomputed exactly as
labrel.py measures does and fitted as labrel.py fit does (post, topic FE, placebo).

  n4space.py run --space S   -> OUT/n4/fit_<S>.json   (S: abs:<model>[__allai], ft_specter2, cites)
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

OUT = LR.OUT / 'n4'


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def raw_space(name, df):
    """(row index into df, raw float32 vectors, pre mask over those rows) with nothing fitted on the corpus yet (cites: fitted on pre here)."""
    if name == 'ft_specter2':
        X = np.load(LR.E32 / 'X_specter2_base.npy', mmap_mode='r')
        m = df['has_emb'].fillna(False).to_numpy() & df['emb_row'].notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(X[df.loc[m, 'emb_row'].astype(int).to_numpy()], dtype=np.float32)
    elif name.startswith('abs:'):
        sys.path.insert(0, str(HERE.parent / 'embeddings'))
        import emb_load as L
        ids, M, _ = L.vectors(name[4:], 'abstract')
        pos = {p: i for i, p in enumerate(ids)}
        rows = df['paper_id'].map(pos)
        m = rows.notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(M[rows[m].astype(int).to_numpy()], dtype=np.float32)
    elif name == 'cites':
        import scipy.sparse as sp
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfTransformer
        r = pd.concat([pd.read_parquet(f) for f in sorted((LR.OUT / 'refs').glob('refs-*.parquet'))]).drop_duplicates('w')
        key = pd.Series(df.index.to_numpy(), index=df['k'])
        sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'oa'])
        sc = sc[sc['oa'].fillna('').str.match(r'^W\d+$') & sc['k'].isin(key.index)]
        sc['w'] = sc['oa'].str[1:].astype('int64')
        r = r.merge(sc[['k', 'w']], on='w')
        ex = r[['k', 'refs']].explode('refs').dropna()
        ex['refs'] = ex['refs'].astype('int64')
        dfc = ex.groupby('refs').size()
        ex = ex[ex['refs'].isin(dfc[dfc >= LR.MIN_DF].index)]
        n = ex.groupby('k').size()
        ex = ex[ex['k'].isin(n[n >= LR.MIN_REFS].index)]
        pi, pk = pd.factorize(ex['k']); ci, _ = pd.factorize(ex['refs'])
        M = sp.csr_matrix((np.ones(len(ex), np.float32), (pi, ci)), shape=(len(pk), ci.max() + 1)); M.data[:] = 1.0
        rowpos = key.reindex(pk).to_numpy().astype(np.int64)
        pre = df['year'].to_numpy()[rowpos] <= LR.PRE_LAST
        tf = TfidfTransformer(sublinear_tf=True).fit(M[pre])
        svd = TruncatedSVD(LR.LSA_DIM, random_state=20261130).fit(tf.transform(M[pre]))
        V = svd.transform(tf.transform(M)).astype(np.float32)
        order = np.argsort(rowpos)
        idx, V = rowpos[order], V[order]
    else:
        raise SystemExit(f'unknown space {name}')
    return idx, V


def cmd_run(a):
    OUT.mkdir(parents=True, exist_ok=True)
    df = LR.papers()
    idx, V = raw_space(a.space, df)
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    pre = (sub['year'] <= LR.PRE_LAST).to_numpy()
    V -= V[pre].mean(0, keepdims=True)                     # centred on the 2016-2022 papers only
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    log(space=a.space, papers=len(sub), pre=int(pre.sum()))
    lp = LR.lab_distances(sub, V)
    from sklearn.cluster import MiniBatchKMeans
    sub['topic'] = MiniBatchKMeans(LR.N_TOPICS, random_state=20261130, batch_size=8192, n_init=3).fit(V[pre]).predict(V)   # topics from 2016-2022
    d_field, nov = LR.field_and_novelty(sub, V)
    sub['d_field'] = d_field; sub['nov'] = nov
    lp = lp.merge(sub[['r', 'k', 'paper_id', 'year', 'ai_share_main', 'd_field', 'nov', 'labs', 'topic', 'llm']], on='r')
    lp['w'] = 1.0 / lp['labs'].map(len)
    lp['z_lab'] = LR.standardise_within_lab(lp, 'd_lab', lp['pre'], LR.MIN_PRE)
    lp['z_field_lab'] = LR.standardise_within_lab(lp, 'd_field', lp['pre'], LR.MIN_PRE)
    lp['z_nov_lab'] = LR.standardise_within_lab(lp, 'nov', lp['year'].between(LR.NOV_FIRST, LR.PRE_LAST), LR.MIN_PRE_NOV)
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    res = dict(space=a.space, fitted_on='2016-2022 papers (centring, k-means topics' + (', TF-IDF + SVD' if a.space == 'cites' else '') + ')')
    for o in ('z_lab', 'z_field_lab', 'z_nov_lab'):
        res[o] = dict(post=LR.dose_fit(lp, o, post), topic_fe=LR.dose_fit(lp, o, post, fe=('lab', 'topic')),
                      placebo=LR.dose_fit(lp, o, plac) if o != 'z_nov_lab' else None)
    base = LR.OUT / f'fit_{LR.safe(a.space)}.json'
    if base.exists():
        b = json.loads(base.read_text())
        res['baseline_all_years'] = dict(z_lab=b['E1']['post'], z_field_lab=b['E2']['z_field_lab']['post'], z_nov_lab=b['E2']['z_nov_lab']['post'],
                                         z_field_lab_topic_fe=b['E2']['z_field_lab'].get('post_topic_fe'))
    (OUT / f'fit_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1, default=float))
    log(space=a.space, **{o: round(res[o]['post']['ai_per_10pts']['b'], 4) for o in ('z_lab', 'z_field_lab', 'z_nov_lab') if res[o]['post']})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--space', required=True)
    a = ap.parse_args()
    cmd_run(a)


if __name__ == '__main__':
    main()
