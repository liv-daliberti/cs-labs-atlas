"""Deep dive on "converging" in the paper-features and Wikipedia spaces (owner 2026-12-01: "not sure about the converging paper features /
wikipedia ... do a deeper dive"). E2 found no convergence there, unlike the prose spaces. Before reading that as substance, four checks:

  validity     does each space carry similarity at all? (a) same-lab vs different-lab cosine for sampled paper pairs (AUC); (b) agreement of
               pairwise cosines across spaces (Spearman on the same pairs); (c) how saturated the E2 neighbour distance is (spread of d_field).
  sensitivity  E2 again in the sparse spaces with k = 5 / 10 / 25 neighbours, on the raw token sets (Jaccard, no SVD), and standardised by
               year instead of by lab.
  conventional the plain-terms test: per paper, how common its benchmarks / methods / Wikipedia articles are among that year's papers (mean
               log share; share of its items in the year's top 100), on AI share within lab and year (+ topic FE, placebo); and benchmark
               concentration (HHI over equal-size draws) by AI band and year.
  extraction   is the extraction biased by AI writing? counts of extracted benchmarks / methods / keywords and the share of generic keywords,
               on AI share within lab and year.
  deepdive.py run -> OUT/deepdive/deepdive.json (+ printed summary)
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import features as FE  # noqa: E402

OUT = LR.OUT / 'deepdive'
SPACES = ['abs:specter2_proximity', 'cites', 'npz:features', 'npz:wiki']
rng = np.random.default_rng(20261201)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def tokens():
    """{paper_id: {'bench': set, 'method': set, 'kw': set, 'n': dict}} from the merged features table (normalised names, as the space uses)."""
    db = sqlite3.connect(f'file:{FE.OUT / "features.sqlite"}?mode=ro', uri=True)
    out = {}
    for p, j in db.execute('select paper_id, json from feats where ok = 1'):
        j = json.loads(j)
        b = {FE.norm_name(x) for x in j.get('benchmarks_datasets', []) if FE.norm_name(x)}
        m = {FE.norm_name(x) for x in j.get('methods_models', []) if FE.norm_name(x)}
        k = {FE.norm_name(x) for x in j.get('keywords', []) if FE.norm_name(x)}
        out[p] = dict(bench=b, method=m, kw=k, n=dict(bench=len(j.get('benchmarks_datasets', [])), method=len(j.get('methods_models', [])), kw=len(j.get('keywords', []))))
    return out


def wiki_sets():
    m = pd.read_parquet(LR.OUT / 'wiki' / 'match.parquet', columns=['paper_id', 'art', 'rank'])
    return m.groupby('paper_id')['art'].apply(set).to_dict()


# ------------------------------------------------------------------ 1 validity
def validity(df):
    res = {}
    pairs = None
    vecs = {}
    for sp in SPACES:
        idx, V = LR.space(sp, df)
        vecs[sp] = (pd.Series(np.arange(len(idx)), index=df['paper_id'].iloc[idx].to_numpy()), V)
    common = set.intersection(*[set(v[0].index) for v in vecs.values()])
    sub = df[df['paper_id'].isin(common)].copy()
    sub['lab0'] = sub['labs'].map(lambda l: l[0] if l else None)
    sub = sub.dropna(subset=['lab0']).reset_index(drop=True)
    # same-lab pairs: two papers of one lab; different-lab pairs: random, same year +-1 to keep time constant
    g = sub.groupby('lab0').indices
    same = []
    for lab, ix in g.items():
        if len(ix) >= 2:
            for _ in range(min(20, len(ix))):
                a, b = rng.choice(ix, 2, replace=False); same.append((a, b))
    same = np.array(same)
    diff = np.c_[rng.integers(0, len(sub), len(same) * 2), rng.integers(0, len(sub), len(same) * 2)]
    diff = diff[sub['lab0'].to_numpy()[diff[:, 0]] != sub['lab0'].to_numpy()[diff[:, 1]]][:len(same)]
    pid = sub['paper_id'].to_numpy()
    cos = {}
    for sp, (pos, V) in vecs.items():
        def c(P):
            return np.einsum('ij,ij->i', V[pos[pid[P[:, 0]]].to_numpy()], V[pos[pid[P[:, 1]]].to_numpy()])
        cs, cd = c(same), c(diff)
        # AUC: P(cos same-lab pair > cos different-lab pair)
        allv = np.r_[cs, cd]; rk = pd.Series(allv).rank().to_numpy()
        auc = (rk[:len(cs)].sum() - len(cs) * (len(cs) + 1) / 2) / (len(cs) * len(cd))
        res[sp] = dict(same_lab_mean=float(cs.mean()), diff_lab_mean=float(cd.mean()), auc_same_vs_diff_lab=float(auc), pairs=int(len(cs)))
        cos[sp] = cd
        log(validity=sp, auc=round(float(auc), 3))
    agree = {}
    for i, a in enumerate(SPACES):
        for b in SPACES[i + 1:]:
            agree[f'{a} ~ {b}'] = float(pd.Series(cos[a]).corr(pd.Series(cos[b]), method='spearman'))
    return dict(lab_signal=res, cross_space_spearman_on_random_pairs=agree, papers_in_all_spaces=len(sub))


def saturation():
    out = {}
    for sp in SPACES:
        lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(sp)}.parquet', columns=['k', 'year', 'd_field', 'd_lab'])
        x = lp.drop_duplicates('k')
        out[sp] = dict(d_field_mean=float(x['d_field'].mean()), d_field_sd=float(x['d_field'].std()), d_field_p05=float(x['d_field'].quantile(.05)),
                       d_field_p95=float(x['d_field'].quantile(.95)), share_d_field_over_0p95=float((x['d_field'] > 0.95).mean()),
                       d_lab_mean=float(lp['d_lab'].mean()))
    return out


# ------------------------------------------------------------------ 2 sensitivity
def jaccard_field(sets, sub, ks=(5, 10, 25), cap=2000):
    """Per paper and k in ks: mean Jaccard DISTANCE to its k most similar same-year papers of other labs (one pass, top max(ks) kept), on raw token sets. Exact, via a sparse binary
    paper x token matrix per year (intersections = X X^T); tokens used by more than `cap` papers that year are dropped (they carry little)."""
    import scipy.sparse as sp
    out = {k: {} for k in ks}
    K = max(ks)
    for y, g in sub.groupby('year'):
        ids = [p for p in g['paper_id'] if sets.get(p)]
        if len(ids) < K + 2:
            continue
        labs = g.set_index('paper_id')['labs'].reindex(ids).tolist()
        vocab, r, c = {}, [], []
        for i, p in enumerate(ids):
            for t in sets[p]:
                c.append(vocab.setdefault(t, len(vocab))); r.append(i)
        X = sp.csr_matrix((np.ones(len(r), np.float32), (r, c)), shape=(len(ids), len(vocab)))
        df_ = np.asarray(X.sum(0)).ravel(); X = X[:, np.nonzero(df_ <= cap)[0]].tocsr()
        size = np.array([len(sets[p]) for p in ids], np.float32)       # Jaccard denominators use the full sets
        lab_of = {}
        for i, l in enumerate(labs):
            for x in l:
                lab_of.setdefault(x, []).append(i)
        for s0 in range(0, len(ids), 2000):
            I = (X[s0:s0 + 2000] @ X.T).toarray()
            J = I / (size[s0:s0 + 2000, None] + size[None, :] - I)
            for row in range(J.shape[0]):
                i = s0 + row
                J[row, i] = -1
                for x in labs[i]:
                    J[row, lab_of[x]] = -1          # same-lab papers are not "other labs"
            top = -np.sort(np.partition(-J, K - 1, axis=1)[:, :K], axis=1)   # the K largest similarities, descending
            top = np.clip(top, 0, None)
            for k in ks:
                m = top[:, :k].mean(1)
                for row in range(J.shape[0]):
                    out[k][ids[s0 + row]] = 1.0 - float(m[row])
        log(jaccard_year=int(y), papers=len(ids))
    return out


def sensitivity(df, toks, wsets):
    res = {}
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    sub = df[['paper_id', 'k', 'year', 'labs']].copy()
    feat_sets = {p: {'b:' + x for x in v['bench']} | {'m:' + x for x in v['method']} | {'k:' + x for x in v['kw']} for p, v in toks.items()}
    for name, sets, space in (('features_jaccard', feat_sets, 'npz:features'), ('wiki_jaccard', wsets, 'npz:wiki')):
        lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space)}.parquet')
        jds = jaccard_field(sets, sub[sub['paper_id'].isin(sets.keys())])
        for k in (5, 10, 25):
            lp[f'jd{k}'] = lp['paper_id'].map(jds[k])
            lp[f'z_jd{k}'] = LR.standardise_within_lab(lp, f'jd{k}', lp['pre'], LR.MIN_PRE)
            g = lp.drop_duplicates('k').groupby('year')[f'jd{k}']
            lp[f'zy_jd{k}'] = (lp[f'jd{k}'] - lp['year'].map(g.mean())) / lp['year'].map(g.std())
            res[f'{name}_k{k}'] = dict(lab_sd=LR.dose_fit(lp, f'z_jd{k}', post), lab_sd_topic_fe=LR.dose_fit(lp, f'z_jd{k}', post, fe=('lab', 'topic')),
                                     year_sd=LR.dose_fit(lp, f'zy_jd{k}', post), placebo=LR.dose_fit(lp, f'z_jd{k}', plac),
                                     shift_pre_post=[float(lp.loc[lp['pre'], f'jd{k}'].mean()), float(lp.loc[lp['year'] >= LR.POST_FIRST, f'jd{k}'].mean())])
            log(sens=name, k=k, lab=res[f'{name}_k{k}']['lab_sd'] and round(res[f'{name}_k{k}']['lab_sd']['ai_per_10pts']['b'], 4))
    for sp in ('npz:features', 'npz:wiki', 'abs:specter2_proximity', 'cites'):     # the SVD spaces standardised by year, same as above
        lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(sp)}.parquet')
        res[f'{sp}_svd_year_sd'] = LR.dose_fit(lp, 'd_field_zy', post)
    return res


# ------------------------------------------------------------------ 3 conventionality
def conventional(df, toks, wsets):
    """Per paper and item kind: mean log share of that year's papers using the item, and the share of its items in the year's top 100."""
    meta = df.set_index('paper_id')['year']
    rows = []
    kinds = {'bench': {p: v['bench'] for p, v in toks.items()}, 'method': {p: v['method'] for p, v in toks.items()}, 'wiki': wsets}
    for kind, sets in kinds.items():
        by_year = {}
        for p, s in sets.items():
            y = meta.get(p)
            if y is None or not s:
                continue
            by_year.setdefault(int(y), []).append((p, s))
        for y, items in by_year.items():
            cnt = {}
            for _, s in items:
                for t in s:
                    cnt[t] = cnt.get(t, 0) + 1
            n = len(items); top = set(sorted(cnt, key=cnt.get, reverse=True)[:100])
            for p, s in items:
                rows.append(dict(paper_id=p, kind=kind, logshare=float(np.mean([np.log(cnt[t] / n) for t in s])), top100=float(np.mean([t in top for t in s]))))
    cv = pd.DataFrame(rows).pivot_table(index='paper_id', columns='kind', values=['logshare', 'top100'])
    cv.columns = [f'{a}_{b}' for a, b in cv.columns]
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe("npz:features")}.parquet', columns=['r', 'lab', 'k', 'paper_id', 'year', 'pre', 'ai_share_main', 'w', 'topic'])
    lp = lp.merge(cv.reset_index(), on='paper_id', how='left')
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    fits = {}
    for c in cv.columns:
        sd = lp.loc[lp['pre'], c].std()
        lp[c + '_sd'] = lp[c] / sd if sd and sd > 0 else np.nan     # in SDs of the 2016-2022 spread, so the kinds compare
        fits[c] = dict(post=LR.dose_fit(lp, c + '_sd', post), topic_fe=LR.dose_fit(lp, c + '_sd', post, fe=('lab', 'topic')), placebo=LR.dose_fit(lp, c + '_sd', plac))
        log(conv=c, b=fits[c]['post'] and round(fits[c]['post']['ai_per_10pts']['b'], 4))
    # benchmark concentration: HHI of benchmark use within AI bands, equal draws of 1,000 papers with a benchmark, post years
    edges = [b[0] for b in LR.BANDS] + [LR.BANDS[-1][1]]
    d = lp.drop_duplicates('paper_id')[['paper_id', 'year', 'ai_share_main']].dropna()
    d['band'] = pd.cut(d['ai_share_main'], edges, labels=[b[2] for b in LR.BANDS])
    hhi = []
    for (y, band), g in d[d['year'] >= LR.POST_FIRST].groupby(['year', 'band'], observed=True):
        ps = [p for p in g['paper_id'] if toks.get(p, {}).get('bench')]
        if len(ps) < 300:
            continue
        vals = []
        for _ in range(100):
            draw = rng.choice(ps, 300, replace=False)
            c = {}
            for p in draw:
                for t in toks[p]['bench']:
                    c[t] = c.get(t, 0) + 1
            s = np.array(list(c.values()), float); s /= s.sum(); vals.append(float((s ** 2).sum()))
        hhi.append(dict(year=int(y), band=str(band), papers_with_benchmark=len(ps), hhi=float(np.mean(vals)), lo=float(np.percentile(vals, 2.5)), hi=float(np.percentile(vals, 97.5))))
    return dict(fits=fits, benchmark_hhi_by_band=hhi)


# ------------------------------------------------------------------ 4 extraction bias
def extraction(toks):
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe("npz:features")}.parquet', columns=['r', 'lab', 'k', 'paper_id', 'year', 'pre', 'ai_share_main', 'w', 'topic'])
    generic = {'machinelearning', 'deeplearning', 'artificialintelligence', 'optimization', 'algorithm', 'algorithms', 'performance', 'efficiency',
               'framework', 'evaluation', 'analysis', 'model', 'models', 'data', 'learning', 'neuralnetworks', 'neuralnetwork', 'ai'}
    t = pd.DataFrame([dict(paper_id=p, n_bench=v['n']['bench'], n_method=v['n']['method'], n_kw=v['n']['kw'],
                           generic_kw=(len(v['kw'] & generic) / len(v['kw'])) if v['kw'] else np.nan) for p, v in toks.items()])
    lp = lp.merge(t, on='paper_id', how='left')
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    return {c: dict(post=LR.dose_fit(lp, c, post), placebo=LR.dose_fit(lp, c, plac), mean_post=float(lp.loc[lp['year'] >= LR.POST_FIRST, c].mean()))
            for c in ('n_bench', 'n_method', 'n_kw', 'generic_kw')}


def cmd_cites(a):
    """The citation space was built with the same TF-IDF + SVD step: E2 on raw reference sets too (Jaccard, k = 5 / 10 / 25), as sensitivity()."""
    df = LR.papers()
    refs = pd.concat([pd.read_parquet(f) for f in sorted((LR.OUT / 'refs').glob('refs-*.parquet'))]).drop_duplicates('w')
    k2p = df.set_index('k')['paper_id']
    sets = {}
    for w, r in zip(refs['w'], refs['refs']):
        p = k2p.get(f'W{w}')
        if p is not None and r is not None and len(r) >= 5:
            sets[p] = set(int(x) for x in r)
    log(cite_sets=len(sets))
    lp = pd.read_parquet(LR.OUT / 'measures_cites.parquet')
    sub = df[['paper_id', 'k', 'year', 'labs']]
    jds = jaccard_field(sets, sub[sub['paper_id'].isin(sets.keys())])
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    res = {}
    for k in (5, 10, 25):
        lp[f'jd{k}'] = lp['paper_id'].map(jds[k])
        lp[f'z_jd{k}'] = LR.standardise_within_lab(lp, f'jd{k}', lp['pre'], LR.MIN_PRE)
        res[f'cites_jaccard_k{k}'] = dict(lab_sd=LR.dose_fit(lp, f'z_jd{k}', post), lab_sd_topic_fe=LR.dose_fit(lp, f'z_jd{k}', post, fe=('lab', 'topic')),
                                          placebo=LR.dose_fit(lp, f'z_jd{k}', plac),
                                          shift_pre_post=[float(lp.loc[lp['pre'], f'jd{k}'].mean()), float(lp.loc[lp['year'] >= LR.POST_FIRST, f'jd{k}'].mean())])
        log(cites_k=k, lab=res[f'cites_jaccard_k{k}']['lab_sd'] and res[f'cites_jaccard_k{k}']['lab_sd']['ai_per_10pts'])
    (OUT / 'deepdive_cites.json').write_text(json.dumps(res, indent=1, default=float))


def cmd_run(a):
    OUT.mkdir(parents=True, exist_ok=True)
    df = LR.papers()
    toks, wsets = tokens(), wiki_sets()
    log(features=len(toks), wiki=len(wsets))
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    res['saturation'] = saturation(); log(stage='saturation')
    res['validity'] = validity(df); log(stage='validity')
    res['extraction'] = extraction(toks); log(stage='extraction')
    res['conventional'] = conventional(df, toks, wsets); log(stage='conventional')
    res['sensitivity'] = sensitivity(df, toks, wsets); log(stage='sensitivity')
    (OUT / 'deepdive.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=str(OUT / 'deepdive.json'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'cites'])
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
