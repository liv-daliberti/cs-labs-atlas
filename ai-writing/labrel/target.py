"""X3: what are labs converging toward? E2 (AI-heavy papers sit closer to OTHER labs' same-year papers) against four candidate attractors.

  target.py pulls --space S      per paper: similarity to each attractor set -> OUT/target/pulls_<S>.parquet
  target.py fit --space S        regressions on AI share (lab + year FE; + topic FE; placebo 2019-22) and mediation of E2 -> OUT/target/fit_<S>.json
  target.py llm --space S        (d): 2025 papers against LLM proposals (own lab / generic), lab FE, within 2025 -> OUT/target/llm_<S>.json
Attractors (a) year centroid of all papers; (b) company-affiliated CS works (public OpenAlex dump; abstract spaces only), all and the big five
(OpenAI, Google/DeepMind, Meta, Microsoft, Anthropic); (c) labs at the GRAS top-10 schools among the 40, and labs in the top decile of pre-2023 citations;
(d) LLM proposals. Similarity = mean of the 10 nearest cosines (same year; previous year) and cosine to the set's centroid, in the space of labrel.space
(centred on the corpus mean, unit length). 'pull' = similarity to the set minus similarity to a random size-matched set of corpus papers
(same year, same exclusions), so a bigger set does not look more attractive. Papers sharing a lab with the query are never neighbours.
Outcomes are standardised within lab (pre-2023 mean and SD, as E2's z_field_lab); AI share per +10 points; weights 1/n_labs; SEs cluster on lab.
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

T = LR.OUT / 'target'
TOP10 = ['mit', 'tsinghua', 'stanford', 'berkeley', 'sjtu', 'hkust', 'princeton', 'cmu', 'zju', 'ntu']   # GRAS 2025 CS&E ranks 1-10 among our 40
K = 10
SEED = 20261201
BIG5 = {'OpenAI', 'Google/DeepMind', 'Meta', 'Microsoft', 'Anthropic'}


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def space_raw(name, df):
    """As labrel.space for the abstract spaces, but also returns the raw corpus mean (needed to put outside vectors in the same space)."""
    if name.startswith('abs:'):
        sys.path.insert(0, str(LR.HERE.parent / 'embeddings'))
        import emb_load as L
        ids, M, _ = L.vectors(name.split(':', 1)[1], 'abstract')
        assert len(ids) > 150000, f'abstract store has {len(ids)} papers: CS_ATLAS_EMBEDDINGS must be the 40-school store (ai40-20261130/emb)'
        pos = {p: i for i, p in enumerate(ids)}
        rows = df['paper_id'].map(pos)
        m = rows.notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(M[rows[m].astype(int).to_numpy()], dtype=np.float32)
    else:
        idx, V = LR.space(name, df)
        return idx, V, None
    mean = V.mean(0, keepdims=True)
    V -= mean
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    log(space=name, papers=len(idx), dim=V.shape[1])
    return idx, V, mean


def to_space(X, mean):
    X = np.asarray(X, dtype=np.float32) - mean
    return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)


def load_npz(path, key_filter=None):
    Z = np.load(path, allow_pickle=True)
    return Z['keys'], Z['X'].astype(np.float32)


def knn_pull(Q, B, lq, lb, k=K):
    """Mean top-k cosine of each row of Q against B, skipping B rows that share a lab with the query (lq, lb: lists of frozensets or None)."""
    if len(B) < k + 2:
        return np.full(len(Q), np.nan, np.float32)
    ex = None
    if lq is not None and lb is not None:
        def ex(qi, cand):
            return np.array([bool(lq[qi] & lb[c]) for c in cand])
    return LR.topk_mean_sim(Q, B, k, exclude=ex)


def cmd_pulls(a):
    df = LR.papers()
    idx, V, mean = space_raw(a.space, df)
    sub = df.iloc[idx].reset_index(drop=True)
    labsets = [frozenset(x) for x in sub['labs']]
    years = sub['year'].to_numpy()
    rng = np.random.default_rng(SEED)
    meta = pd.read_parquet(LR.OUT / 'appendix' / 'meta40.parquet', columns=['k', 'cited_by'])
    sub = sub.merge(meta.drop_duplicates('k'), on='k', how='left')
    # lab groups
    m = pd.read_parquet(LR.OUT / f'measures_{LR.safe(a.space)}.parquet', columns=['lab', 'pre', 'n_pre', 'paper_id', 'k'])
    m = m.merge(meta.drop_duplicates('k'), on='k', how='left')
    pre = m[m['pre']]
    lc = pre.assign(lc=np.log1p(pre['cited_by'].astype(float))).groupby('lab')['lc'].mean()
    cut = lc.quantile(0.9)
    cite_labs = set(lc[lc >= cut].index)
    top_labs = {l for l in m['lab'].unique() if l.split('::')[0] in TOP10}
    log(top10_labs=len(top_labs), topcite_labs=len(cite_labs), cite_cut=float(cut))
    in_top = np.array([bool(s & top_labs) for s in labsets]); in_cite = np.array([bool(s & cite_labs) for s in labsets])
    sets = {'top10': in_top, 'topcite': in_cite}
    out = pd.DataFrame(dict(paper_id=sub['paper_id'], year=years))
    # industry vectors (abstract spaces only)
    ind = None
    suffix = {'abs:specter2_proximity': 'orig', 'abs:specter2_proximity__allai': 'allai'}.get(a.space)
    if suffix and (T / f'emb_industry_{suffix}.npz').exists():
        keys, X = load_npz(T / f'emb_industry_{suffix}.npz')
        s = pd.read_parquet(T / 'industry_sample.parquet').set_index('w')
        s.index = s.index.astype(str)
        s = s.loc[keys]
        ind = dict(V=to_space(X, mean), year=s['year'].to_numpy(), big=np.array([bool(set(json.loads(b)) & BIG5) for b in s['big']]),
                   lead=s['first_or_last_company'].to_numpy(bool))
        log(industry=len(keys), big=int(ind['big'].sum()))
    # year centroid (a)
    cent = np.zeros(len(sub), np.float32)
    for y in range(LR.FIRST, LR.LAST + 1):
        iy = np.nonzero(years == y)[0]
        c = V[iy].mean(0); c /= np.linalg.norm(c)
        cent[iy] = V[iy] @ c
    out['field_cent'] = cent

    def run_set(name, Bsel_fn, ext=None):
        """Bsel_fn(y) -> (B vectors, B labsets or None) for the set in year y; the random baseline has the same size, drawn from the corpus."""
        cols = {f'{name}_knn': np.full(len(sub), np.nan, np.float32), f'{name}_knn_prev': np.full(len(sub), np.nan, np.float32),
                f'{name}_cent': np.full(len(sub), np.nan, np.float32), f'{name}_rknn': np.full(len(sub), np.nan, np.float32),
                f'{name}_rknn_prev': np.full(len(sub), np.nan, np.float32), f'{name}_rcent': np.full(len(sub), np.nan, np.float32)}
        for y in range(LR.FIRST, LR.LAST + 1):
            iy = np.nonzero(years == y)[0]
            Q = V[iy]; lq = [labsets[i] for i in iy]
            for lag, suf in ((0, ''), (1, '_prev')):
                if y - lag < LR.FIRST or (lag and y == LR.FIRST):
                    continue
                B, lb = Bsel_fn(y - lag)
                if B is None or len(B) < K + 2:
                    continue
                ic = np.nonzero(years == y - lag)[0]
                rs = rng.choice(len(ic), size=min(len(B), len(ic)), replace=False)
                R = V[ic[rs]]; lr_ = [labsets[i] for i in ic[rs]]
                cols[f'{name}_knn{suf}'][iy] = knn_pull(Q, B, lq if lb is not None else None, lb)
                cols[f'{name}_rknn{suf}'][iy] = knn_pull(Q, R, lq, lr_)
                if lag == 0:
                    cb = B.mean(0); cb /= np.linalg.norm(cb); cr = R.mean(0); cr /= np.linalg.norm(cr)
                    cols[f'{name}_cent'][iy] = Q @ cb; cols[f'{name}_rcent'][iy] = Q @ cr
            log(set=name, year=y, n=len(iy))
        for c, v in cols.items():
            out[c] = v

    for nm, sel in sets.items():
        def fn(y, sel=sel):
            ii = np.nonzero((years == y) & sel)[0]
            return V[ii], [labsets[i] for i in ii]
        run_set(nm, fn)
    if ind is not None:
        for nm, mask in (('ind', np.ones(len(ind['V']), bool)), ('big5', ind['big']), ('indlead', ind['lead'])):
            def fn(y, mask=mask):
                ii = np.nonzero((ind['year'] == y) & mask)[0]
                return ind['V'][ii], None
            run_set(nm, fn)
    out.to_parquet(T / f'pulls_{LR.safe(a.space)}.parquet', index=False)
    log(wrote=f'pulls_{LR.safe(a.space)}.parquet', cols=len(out.columns))


# ------------------------------------------------------------------ fits
def build_lp(space):
    lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(space)}.parquet')
    pl = pd.read_parquet(T / f'pulls_{LR.safe(space)}.parquet').drop(columns=['year']).drop_duplicates('paper_id')
    lp = lp.merge(pl, on='paper_id', how='left')
    outs = []
    for A in ('top10', 'topcite', 'ind', 'big5', 'indlead'):
        if f'{A}_knn' not in lp:
            continue
        lp[f'{A}_pull'] = lp[f'{A}_knn'] - lp[f'{A}_rknn']
        lp[f'{A}_pull_prev'] = lp[f'{A}_knn_prev'] - lp[f'{A}_rknn_prev']
        lp[f'{A}_pullc'] = lp[f'{A}_cent'] - lp[f'{A}_rcent']
        lp[f'{A}_rand'] = lp[f'{A}_rknn']                      # the size-matched random set's own similarity: the mechanical benchmark
        outs += [f'{A}_pull', f'{A}_pull_prev', f'{A}_pullc', f'{A}_rand', f'{A}_knn', f'{A}_knn_prev', f'{A}_cent']
    outs += ['field_cent']
    for c in outs:
        lp['z_' + c] = LR.standardise_within_lab(lp, c, lp['pre'], LR.MIN_PRE)
    return lp, ['z_' + c for c in outs]


def mediation(lp, y, controls, fe=('lab', 'topic'), B=300, seed=1):
    """Share of the AI coefficient on y that goes away when the controls are added (post 2023-25); lab-bootstrap interval."""
    cols = [y] + controls
    d = lp[lp['year'].between(LR.POST_FIRST, LR.LAST) & lp['ai_share_main'].notna()].dropna(subset=cols).copy()
    d['ai10'] = d['ai_share_main'] * 10
    yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
    d = pd.concat([d, yd], axis=1)
    xs0 = ['ai10'] + list(yd.columns)
    d = LR.within(d, [y] + controls + xs0, list(fe))
    li = pd.factorize(d['lab'])[0]; G = li.max() + 1
    w = d['w'].to_numpy(float); Y = d[y].to_numpy(float)
    X0 = d[xs0].to_numpy(float); X1 = d[xs0 + controls].to_numpy(float)

    def beta(X, W):
        XtW = X.T * W
        return np.linalg.solve(XtW @ X + 1e-9 * np.eye(X.shape[1]), XtW @ Y)[0]
    b0, b1 = beta(X0, w), beta(X1, w)
    rng = np.random.default_rng(seed)
    sh, bb0, bb1 = [], [], []
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, G, G), minlength=G)[li]
        W = w * cnt
        c0, c1 = beta(X0, W), beta(X1, W)
        bb0.append(c0); bb1.append(c1); sh.append(1 - c1 / c0 if abs(c0) > 1e-9 else np.nan)
    q = lambda v: [float(x) for x in np.nanpercentile(v, [2.5, 97.5])]  # noqa: E731
    return dict(b_without=float(b0), b_with=float(b1), b_without_ci=q(bb0), b_with_ci=q(bb1), share_removed=float(1 - b1 / b0), share_ci=q(sh), n=int(len(d)),
                labs=int(G), controls=controls)


def cmd_fit(a):
    lp, zs = build_lp(a.space)
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), unit='lab SD (pre-2023 SD of the outcome within lab) per +10 pts AI share',
               coverage={z: float(lp.loc[lp['year'] >= 2023, z].notna().mean()) for z in zs}, E2_reference={}, attractors={}, mediation={})
    for o in ('z_field_lab',):
        res['E2_reference'][o] = dict(post=LR.dose_fit(lp, o, post), post_topic_fe=LR.dose_fit(lp, o, post, fe=('lab', 'topic')),
                                      placebo=LR.dose_fit(lp, o, plac), placebo_topic_fe=LR.dose_fit(lp, o, plac, fe=('lab', 'topic')))
    for z in zs:
        res['attractors'][z] = dict(post_topic_fe=LR.dose_fit(lp, z, post, fe=('lab', 'topic')), post=LR.dose_fit(lp, z, post),
                                    post_topic_fe_no_llm=LR.dose_fit(lp, z, post, fe=('lab', 'topic'), drop_llm=True),
                                    placebo_topic_fe=LR.dose_fit(lp, z, plac, fe=('lab', 'topic')), placebo=LR.dose_fit(lp, z, plac))
        log(fit=z, topic_fe=(res['attractors'][z]['post_topic_fe'] or {}).get('ai_per_10pts', {}).get('b'))
    # mediation of E2 (z_field_lab); the random-set similarity is the mechanical benchmark
    groups = {}
    for A in ('top10', 'topcite', 'ind', 'big5', 'indlead'):
        if f'z_{A}_pull' in zs:
            groups[A] = [f'z_{A}_pull']
            groups[A + '_cent'] = [f'z_{A}_pullc']
            groups[A + '_rand_benchmark'] = [f'z_{A}_rand']
            groups[A + '_raw_knn'] = [f'z_{A}_knn']
    groups['field_centroid'] = ['z_field_cent']
    allp = [f'z_{A}_pull' for A in ('top10', 'topcite', 'ind') if f'z_{A}_pull' in zs]
    groups['all_pulls_jointly'] = allp + ['z_field_cent']
    for g, cs in groups.items():
        for fe, tag in (( ('lab', 'topic'), 'topic_fe'), (('lab',), 'lab_fe')):
            res['mediation'][f'{g}|{tag}'] = mediation(lp, 'z_field_lab', cs, fe=fe, B=a.boot)
        log(mediation=g, share=res['mediation'][f'{g}|topic_fe']['share_removed'])
    (T / f'fit_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1))
    log(wrote=f'fit_{LR.safe(a.space)}.json')


# ------------------------------------------------------------------ (d) LLM proposals
def ctrl_fit(d, y, controls, fe):
    """2025 rows: y ~ AI share (per 10 pts) + controls, fixed effects fe, weights w, lab-clustered SE."""
    x = d.dropna(subset=[y, 'ai_share_main'] + controls).copy()
    x['ai10'] = x['ai_share_main'] * 10
    x = LR.within(x, [y, 'ai10'] + controls, list(fe) if len(fe) > 1 else fe[0])
    res, n = LR.ols_cluster(x, y, ['ai10'] + controls, 'lab', 'w')
    return dict(ai_per_10pts=res['ai10'], control_coef=res[controls[0]]['b'], n=n)


def cmd_llm(a):
    df = LR.papers()
    idx, V, mean = space_raw(a.space, df)
    sub = df.iloc[idx].reset_index(drop=True)
    row = {p: i for i, p in enumerate(sub['paper_id'])}
    meas = pd.read_parquet(LR.OUT / f'measures_{LR.safe(a.space)}.parquet')
    lp = meas[meas['year'] == 2025].copy()
    inputs = json.loads((T / 'proposal_inputs.json').read_text())
    lp = lp[lp['lab'].isin(inputs)].copy()
    lp['row'] = lp['paper_id'].map(row)
    lp = lp.dropna(subset=['row', 'ai_share_main'])
    Q = V[lp['row'].astype(int).to_numpy()]
    y25 = np.nonzero(sub['year'].to_numpy() == 2025)[0]
    c25 = V[y25].mean(0); c25 /= np.linalg.norm(c25)
    lp['cent25'] = Q @ c25
    rngb = np.random.default_rng(SEED + 2)
    res = dict(space=a.space, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), rows=int(len(lp)), labs=int(lp['lab'].nunique()), modes={})
    for mode in ('cond', 'generic'):
        f = T / f'emb_props_{mode}.npz'
        if not f.exists():
            continue
        keys, X = load_npz(f)
        P = to_space(X, mean)
        pk = np.array([k.rsplit('##', 1)[0] for k in keys])
        ukeys = sorted(set(pk))
        S = Q @ P.T
        Mx = np.full((len(Q), len(ukeys)), np.nan, np.float32)
        Mr = np.full((len(Q), len(ukeys)), np.nan, np.float32)   # same-size random sets of real 2025 papers
        for j, uk in enumerate(ukeys):
            cols = np.nonzero(pk == uk)[0]
            sj = S[:, cols]
            kk = min(3, sj.shape[1])
            Mx[:, j] = np.partition(-sj, kk - 1, axis=1)[:, :kk].mean(1) * -1 if kk > 0 else np.nan
            sr = Q @ V[rngb.choice(y25, size=len(cols), replace=False)].T
            Mr[:, j] = np.partition(-sr, kk - 1, axis=1)[:, :kk].mean(1) * -1
        kpos = {k: j for j, k in enumerate(ukeys)}
        lab_key = {lab: (lab if mode == 'cond' else f"{v['subfield']} || {v['topic']}") for lab, v in inputs.items() if (mode == 'cond' or (v['subfield'] and v['topic']))}
        ok = lp['lab'].map(lab_key).map(kpos)
        m = ok.notna().to_numpy()
        j = ok[m].astype(int).to_numpy()
        own = np.full(len(lp), np.nan); oth = np.full(len(lp), np.nan); mis = np.full(len(lp), np.nan)
        ii = np.nonzero(m)[0]
        own[ii] = Mx[ii, j]
        tot = np.nansum(Mx[ii], axis=1)
        oth[ii] = (tot - own[ii]) / (Mx.shape[1] - 1)
        # mismatched control: a fixed pseudo-random other key per lab
        rng = np.random.default_rng(SEED)
        perm = {k: ukeys[(kpos[k] + 1 + rng.integers(0, len(ukeys) - 1)) % len(ukeys)] for k in ukeys}
        mis[ii] = Mx[ii, [kpos[perm[ukeys[x]]] for x in j]]
        d = lp.iloc[ii].copy()
        d['own'], d['other_mean'], d['mismatch'] = own[ii], oth[ii], mis[ii]
        d['spec'] = d['own'] - d['other_mean']; d['spec_mis'] = d['own'] - d['mismatch']
        ro = np.nansum(Mr[ii], axis=1)
        d['other_excess'] = d['other_mean'] - (ro - Mr[ii, j]) / (Mr.shape[1] - 1)   # net of a random set of real 2025 papers of the same size
        d['own_excess'] = d['own'] - Mr[ii, j]
        d['cent_z'] = (d['cent25'] - d['cent25'].mean()) / d['cent25'].std()
        for c in ('own', 'other_mean', 'spec', 'spec_mis', 'other_excess', 'own_excess'):
            d['z_' + c] = (d[c] - d[c].mean()) / d[c].std()
        out = dict(n_keys=len(ukeys), n_props=int(len(keys)), rows=int(len(d)), labs=int(d['lab'].nunique()), fits={})
        for c in ('own', 'other_mean', 'spec', 'spec_mis', 'other_excess', 'own_excess'):
            o = 'z_' + c
            out['fits'][o] = dict(lab_fe=LR.dose_fit(d, o, [2025]), lab_topic_fe=LR.dose_fit(d, o, [2025], fe=('lab', 'topic')),
                                  lab_fe_no_llm=LR.dose_fit(d, o, [2025], drop_llm=True), raw_sd=float(d[c].std()), raw_mean=float(d[c].mean()),
                                  net_of_centroid=ctrl_fit(d, o, ['cent_z'], ('lab',)), net_of_centroid_topic=ctrl_fit(d, o, ['cent_z'], ('lab', 'topic')))
            # permutation null: AI share shuffled within lab
            rg = np.random.default_rng(SEED + 1)
            b0 = out['fits'][o]['lab_fe']['ai_per_10pts']['b']
            dd = d.copy(); bs = []
            for _ in range(200):
                dd['ai_share_main'] = d.groupby('lab')['ai_share_main'].transform(lambda s: rg.permutation(s.to_numpy()))
                bs.append(LR.dose_fit(dd, o, [2025])['ai_per_10pts']['b'])
            out['fits'][o]['perm_null_sd'] = float(np.std(bs)); out['fits'][o]['perm_p'] = float((np.abs(bs) >= abs(b0)).mean())
            log(mode=mode, o=o, b=b0)
        res['modes'][mode] = out
    (T / f'llm_{LR.safe(a.space)}.json').write_text(json.dumps(res, indent=1))
    log(wrote=f'llm_{LR.safe(a.space)}.json')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['pulls', 'fit', 'llm'])
    ap.add_argument('--space', required=True)
    ap.add_argument('--boot', type=int, default=300)
    a = ap.parse_args()
    {'pulls': cmd_pulls, 'fit': cmd_fit, 'llm': cmd_llm}[a.cmd](a)
