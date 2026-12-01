"""Lab-relative distinctiveness and novelty against AI writing (owner 2026-11-30: experiments E1-E3, then a new site page). Cosine throughout.

Every space: vectors centred on the corpus mean and L2-normalised; a centroid is the re-normalised mean; distance = 1 - cosine similarity.
  E1  spread about the lab centroid: each lab's centroid from its own 2016-2022 papers; a paper's distance to it (leave-one-out for the lab's own
      pre papers) in SDs of the lab's pre-paper distances (z_lab). Regressed on the paper's detector AI share, lab and year fixed effects.
  E2  relative distinctiveness: d_field = mean distance to the 10 nearest same-year papers of OTHER labs; rel = d_field - d_lab; z_field_lab =
      d_field in SDs of the lab's pre papers' d_field. Relative novelty: nov = mean distance to the 5 nearest papers of the 3 previous years
      (whole corpus, 2019 on); z_nov_lab = in SDs of the lab's 2019-2022 novelty.
  E3  budding vs established PIs: budding = a dated appointment start 2019-2023 (pis.json periods), established = a start <= 2015 or lab papers
      in 2016 (lab papers fall inside appointment windows); year-standardised d_field / nov (budding labs have no pre baseline) on
      AI share x budding, school and year fixed effects.
Spaces: ft_specter2 (e32 SPECTER2-base main body, every school), abs:<model> and abs:<model>__allai (the 40-school abstract store: original and
all-AI rewritten wording; CS_ATLAS_EMBEDDINGS + CS_ATLAS_AI_SCHOOLS=all), cites (citation LSA, refs stage). A paper in several labs counts in each
with weight 1/n_labs; standard errors cluster on lab.

  labrel.py measures --space S       -> OUT/measures_<S>.parquet
  labrel.py fit [--space S ...]      -> OUT/fit_<S>.json and OUT/bins_<S>.parquet (dose bins with lab-bootstrap intervals)
  labrel.py pis                      -> OUT/pi_cohort.parquet
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.path.append(str(HERE.parent))
import atlas_paths as P  # noqa: E402
import ai_schools as AS  # noqa: E402

STUDY = Path(P.HOMOGENIZATION_STUDY)
E32 = STUDY / 'work' / 'entropy32-20261123'
OUT = STUDY / 'work' / 'ai40-20261130' / 'labrel'
FIRST, LAST, PRE_LAST, POST_FIRST = 2016, 2025, 2022, 2023
NOV_FIRST, NOV_BACK = 2019, 3
K_FIELD, K_NOV, MIN_PRE, MIN_PRE_NOV = 10, 5, 8, 5
# LLM-topic flag on titles (robustness: is the AI-share effect a move into LLM topics?). Terms specific to language-model work only; generic words
# with other meanings in CS and engineering (transformer, attention, agent, prompt alone) are left out on purpose.
import re as _re0
LLM_RX = _re0.compile(r'\b(llms?|large language models?|language models?|chatgpt|gpt-?[34o]|gpt-?4o|foundation models?|in-context learning|'
                      r'prompt(ing| engineering| tuning)|rlhf|instruction[- ]tun\w*|chain[- ]of[- ]thought|vision[- ]language models?|vlms?)\b', _re0.I)
N_TOPICS = 100
BANDS = [(-1, 0, '0'), (0, 0.10, '<10%'), (0.10, 0.25, '10-25%'), (0.25, 0.50, '25-50%'), (0.50, 1.01, '50%+')]


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


# ------------------------------------------------------------------ inputs
def papers():
    df = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['k', 'paper_id', 'year', 'title', 'schools', 'labs', 'ai_share_main', 'emb_row', 'has_emb'])
    df = df[df['year'].between(FIRST, LAST)].reset_index(drop=True)
    df['labs'] = df['labs'].map(json.loads)
    df['schools'] = df['schools'].map(json.loads)
    df['llm'] = df['title'].fillna('').str.contains(LLM_RX)
    return df


def space(name, df):
    """(row index into df, normalised float32 vectors) for the papers the space covers."""
    if name == 'ft_specter2':
        X = np.load(E32 / 'X_specter2_base.npy', mmap_mode='r')
        m = df['has_emb'].fillna(False).to_numpy() & df['emb_row'].notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(X[df.loc[m, 'emb_row'].astype(int).to_numpy()], dtype=np.float32)
    elif name.startswith('abs:') or name.startswith('ft:'):   # the 40-school store: abstract vectors, or whole-paper (mean of chunk) vectors
        sys.path.insert(0, str(HERE.parent / 'embeddings'))
        import emb_load as L
        ids, M, _ = L.vectors(name.split(':', 1)[1], 'abstract' if name.startswith('abs:') else 'fulltext')
        pos = {p: i for i, p in enumerate(ids)}
        rows = df['paper_id'].map(pos)
        m = rows.notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(M[rows[m].astype(int).to_numpy()], dtype=np.float32)
    elif name == 'cites':
        Z = np.load(OUT / 'cites_lsa.npz', allow_pickle=True)
        pos = {k: i for i, k in enumerate(Z['keys'])}
        rows = df['k'].map(pos)
        m = rows.notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(Z['X'][rows[m].astype(int).to_numpy()], dtype=np.float32)
    elif name.startswith('npz:'):   # a paper-keyed space written by another stage (wiki.py: npz:wiki, npz:wikigraph; features)
        Z = np.load(OUT / f'{name[4:]}.npz', allow_pickle=True)
        pos = {k: i for i, k in enumerate(Z['keys'])}
        rows = df['paper_id'].map(pos)
        m = rows.notna().to_numpy()
        idx = np.nonzero(m)[0]
        V = np.asarray(Z['X'][rows[m].astype(int).to_numpy()], dtype=np.float32)
    else:
        raise SystemExit(f'unknown space {name}')
    V -= V.mean(0, keepdims=True)
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    log(space=name, papers=len(idx), dim=V.shape[1])
    return idx, V


# ------------------------------------------------------------------ measures
def lab_distances(sub, V):
    """E1: per (paper, lab) the cosine distance to the lab's pre-2023 centroid (leave-one-out for its own pre papers), and the lab's pre mean/SD."""
    pl = sub[['r', 'year', 'labs']].explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    out = []
    for lab, g in pl.groupby('lab', sort=False):
        pre = g[g['year'] <= PRE_LAST]
        if len(pre) < MIN_PRE:
            continue
        S = V[pre['r'].to_numpy()].sum(0)
        r = g['r'].to_numpy()
        X = V[r]
        isp = (g['year'] <= PRE_LAST).to_numpy()
        C = np.where(isp[:, None], S[None, :] - X, S[None, :])
        C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-12)
        d = 1.0 - (X * C).sum(1)
        out.append(pd.DataFrame(dict(r=r, lab=lab, d_lab=d, pre=isp, n_pre=len(pre))))
    return pd.concat(out, ignore_index=True)


def topk_mean_sim(Q, B, k, block=4096, exclude=None):
    """Mean of the k largest cosine similarities of each row of Q against B (both normalised); exclude(i, cand) drops candidates per query row."""
    res = np.empty(len(Q), dtype=np.float32)
    kk = k if exclude is None else k + 40
    for s in range(0, len(Q), block):
        S = Q[s:s + block] @ B.T
        part = np.argpartition(-S, min(kk, S.shape[1] - 1), axis=1)[:, :kk]
        for j in range(S.shape[0]):
            c = part[j][np.argsort(-S[j, part[j]])]
            if exclude is not None:
                c = c[~exclude(s + j, c)]
            res[s + j] = S[j, c[:k]].mean() if len(c) else np.nan
    return res


def field_and_novelty(sub, V):
    """E2: d_field (10 nearest same-year papers sharing no lab with the paper) and novelty (5 nearest papers of the 3 previous years)."""
    d_field = np.full(len(sub), np.nan, np.float32)
    nov = np.full(len(sub), np.nan, np.float32)
    labsets = sub['labs'].map(frozenset).to_numpy()
    years = sub['year'].to_numpy()
    rows = sub['r'].to_numpy()
    for y in range(FIRST, LAST + 1):
        iy = np.nonzero(years == y)[0]
        if len(iy) < K_FIELD + 2:
            continue
        Q = V[rows[iy]]
        ls = labsets[iy]

        def excl(qi, cand, ls=ls):
            return np.array([c == qi or bool(ls[qi] & ls[c]) for c in cand])
        d_field[iy] = 1.0 - topk_mean_sim(Q, Q, K_FIELD, exclude=excl)
        if y >= NOV_FIRST:
            ib = np.nonzero((years >= y - NOV_BACK) & (years < y))[0]
            nov[iy] = 1.0 - topk_mean_sim(Q, V[rows[ib]], K_NOV)
        log(year=y, papers=len(iy))
    return d_field, nov


def standardise_within_lab(lp, col, pre_mask, min_n):
    """(x - mean of the lab's pre values) / SD of the lab's pre values, per (paper, lab) row; NaN when the lab has fewer than min_n pre values."""
    st = lp[pre_mask & lp[col].notna()].groupby('lab')[col].agg(['mean', 'std', 'size'])
    st = st[(st['size'] >= min_n) & (st['std'] > 0)]
    m = lp['lab'].map(st['mean']); s = lp['lab'].map(st['std'])
    return (lp[col] - m) / s


def cmd_measures(a):
    OUT.mkdir(parents=True, exist_ok=True)
    df = papers()
    idx, V = space(a.space, df)
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    lp = lab_distances(sub, V)
    log(lab_rows=len(lp), labs=lp['lab'].nunique())
    from sklearn.cluster import MiniBatchKMeans   # topic fixed effects: 100 k-means clusters in the same space (unit vectors: cosine geometry)
    sub['topic'] = MiniBatchKMeans(N_TOPICS, random_state=20261130, batch_size=8192, n_init=3).fit_predict(V)
    d_field, nov = field_and_novelty(sub, V)
    sub['d_field'] = d_field; sub['nov'] = nov
    # year-standardised field measures (E3: no lab baseline needed)
    for c in ('d_field', 'nov'):
        g = sub.groupby('year')[c]
        sub[c + '_zy'] = (sub[c] - g.transform('mean')) / g.transform('std')
    lp = lp.merge(sub[['r', 'k', 'paper_id', 'year', 'ai_share_main', 'd_field', 'nov', 'd_field_zy', 'nov_zy', 'labs', 'topic', 'llm']], on='r')
    lp['w'] = 1.0 / lp['labs'].map(len)
    lp['z_lab'] = standardise_within_lab(lp, 'd_lab', lp['pre'], MIN_PRE)
    lp['rel'] = lp['d_field'] - lp['d_lab']
    lp['z_field_lab'] = standardise_within_lab(lp, 'd_field', lp['pre'], MIN_PRE)
    lp['z_nov_lab'] = standardise_within_lab(lp, 'nov', lp['year'].between(NOV_FIRST, PRE_LAST), MIN_PRE_NOV)
    lp = lp.drop(columns=['labs'])
    lp.to_parquet(OUT / f'measures_{safe(a.space)}.parquet', index=False)
    # paper-level table for E3 (labs without a pre baseline included)
    pp = sub[['k', 'paper_id', 'year', 'labs', 'schools', 'ai_share_main', 'd_field', 'nov', 'd_field_zy', 'nov_zy']].copy()
    pp['labs'] = pp['labs'].map(json.dumps); pp['schools'] = pp['schools'].map(json.dumps)
    pp.to_parquet(OUT / f'papers_{safe(a.space)}.parquet', index=False)
    log(wrote=a.space, rows=len(lp), papers=len(pp))


def safe(s):
    return s.replace(':', '_')


# ------------------------------------------------------------------ citation space
REFS = OUT / 'refs'
MIN_REFS, MIN_DF, LSA_DIM = 5, 2, 256


def cmd_refs_chunk(a):
    """One snapshot chunk (absfill.py's split, streamed as citeage.py does, no API): referenced_works of every lab paper with an OpenAlex id."""
    import re as _re
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    REFS.mkdir(parents=True, exist_ok=True)
    dest = REFS / f'refs-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    lat = pd.read_parquet(E32 / 'papers_latest.parquet', columns=['oa'])
    want = {int(x[1:]) for x in lat['oa'].dropna() if _re.match(r'^W\d+$', x)}
    idrx = _re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
    rows, t0 = [], time.time()
    for n, (url, size, _) in enumerate(AF.chunks()[a.i]):
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = idrx.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    w = json.loads(line)
                    pr.append(dict(w=int(m.group(1)), refs=[int(r.rsplit('/W', 1)[1]) for r in (w.get('referenced_works') or [])]))
                break
            except Exception as e:  # noqa: BLE001  network or gzip error: the part restarts
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['w', 'refs']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, papers=len(rows), minutes=round((time.time() - t0) / 60, 1))


def cmd_refs_merge(a):
    """Citation vectors: papers x cited works (works cited by >= MIN_DF lab papers), TF-IDF, truncated SVD to LSA_DIM -> cites_lsa.npz (keys = 'W<id>').
    Papers with fewer than MIN_REFS kept references are left out (no vector). Coverage by year goes to cites_coverage.csv."""
    import scipy.sparse as sp
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfTransformer
    fs = sorted(REFS.glob('refs-*.parquet'))
    r = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates('w')
    ex = r.explode('refs').dropna()
    ex['refs'] = ex['refs'].astype('int64')
    df_ = ex.groupby('refs').size()
    ex = ex[ex['refs'].isin(df_[df_ >= MIN_DF].index)]
    n = ex.groupby('w').size()
    keep = n[n >= MIN_REFS].index
    ex = ex[ex['w'].isin(keep)]
    pi, pw = pd.factorize(ex['w']); ci, _ = pd.factorize(ex['refs'])
    M = sp.csr_matrix((np.ones(len(ex), np.float32), (pi, ci)), shape=(len(pw), ci.max() + 1))
    M.data[:] = 1.0
    T = TfidfTransformer(sublinear_tf=True).fit_transform(M)
    X = TruncatedSVD(LSA_DIM, random_state=20261130).fit_transform(T).astype(np.float32)
    np.savez(OUT / 'cites_lsa.npz', keys=np.array([f'W{w}' for w in pw]), X=X)
    lat = pd.read_parquet(E32 / 'papers_latest.parquet', columns=['oa', 'year'])
    lat['has'] = lat['oa'].isin(set(f'W{w}' for w in pw))
    lat[lat['year'].between(FIRST, LAST)].groupby('year')['has'].mean().rename('share_with_citation_vector').to_csv(OUT / 'cites_coverage.csv')
    log(chunks=len(fs), papers_with_refs=len(r), vectors=len(pw), cited_works=int(ci.max() + 1))


# ------------------------------------------------------------------ PI cohorts (E3)
def cmd_pis(a):
    rows = []
    df = papers()
    first = df[['year', 'labs']].explode('labs').dropna().groupby('labs')['year'].min()
    for s in AS.ALL40:
        pf = P.data('pis.json', s)
        if not pf.exists():
            continue
        for q in json.load(open(pf)):
            lab = f"{s}::{q['pi']}"
            ys = [int(str(p.get('start'))[:4]) for p in q.get('periods') or [] if str(p.get('start') or '')[:4].isdigit()]
            start = min(ys) if ys else None
            fy = first.get(lab)
            cohort = 'budding' if start is not None and 2019 <= start <= 2023 else \
                     'established' if (start is not None and start <= 2015) or (fy is not None and fy <= FIRST) else 'other'
            rows.append(dict(lab=lab, school=s, start=start, first_lab_paper=fy, cohort=cohort))
    t = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_parquet(OUT / 'pi_cohort.parquet', index=False)
    log(pis=len(t), **t['cohort'].value_counts().to_dict())


# ------------------------------------------------------------------ fits
def within(df, cols, by):
    """Demean cols within one grouping (str) or several (list: alternating projections until stable, the multi-way fixed-effects transform)."""
    out = df.copy()
    groups = [by] if isinstance(by, str) else list(by)
    for _ in range(1 if len(groups) == 1 else 30):
        for g in groups:
            for c in cols:
                out[c] = out[c] - out.groupby(g)[c].transform('mean')
    return out


def ols_cluster(d, y, xs, cl, w=None):
    """Weighted least squares with a cluster-robust (CR1) covariance: (X'WX)^-1 [sum_g X_g' W u_g u_g' W X_g] (X'WX)^-1 x G/(G-1) (N-1)/(N-K)."""
    from scipy import stats
    X = d[xs].to_numpy(float); Y = d[y].to_numpy(float)
    W = d[w].to_numpy(float) if w else np.ones(len(d))
    g = pd.factorize(d[cl])[0]
    XtW = X.T * W
    A = np.linalg.pinv(XtW @ X)
    beta = A @ (XtW @ Y)
    u = Y - X @ beta
    sc = np.zeros((g.max() + 1, X.shape[1]))
    np.add.at(sc, g, X * (W * u)[:, None])
    S = sc.T @ sc
    G, N, K = g.max() + 1, len(Y), X.shape[1]
    V = A @ S @ A * (G / (G - 1)) * ((N - 1) / max(N - K, 1))
    se = np.sqrt(np.maximum(np.diag(V), 0))
    t = stats.t.ppf(0.975, G - 1)
    return {x: dict(b=float(beta[i]), se=float(se[i]), lo=float(beta[i] - t * se[i]), hi=float(beta[i] + t * se[i]),
                    p=float(2 * stats.t.sf(abs(beta[i] / se[i]), G - 1)) if se[i] > 0 else None) for i, x in enumerate(xs)}, int(N)


def dose_fit(lp, outcome, years, fe=('lab',), drop_llm=False):
    """outcome ~ AI share (per 10 points) + year dummies, lab fixed effects (within; + topic with fe=('lab','topic')), weights 1/n_labs,
    SE clustered on lab. drop_llm: papers whose title names language-model work left out."""
    d = lp[lp['year'].isin(years) & lp[outcome].notna() & lp['ai_share_main'].notna()].copy()
    if drop_llm and 'llm' in d:
        d = d[~d['llm'].astype(bool)]
    if len(d) < 200:
        return None
    d['ai10'] = d['ai_share_main'] * 10
    yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
    d = pd.concat([d, yd], axis=1)
    xs = ['ai10'] + list(yd.columns)
    d = within(d, [outcome] + xs, list(fe) if len(fe) > 1 else fe[0])
    res, n = ols_cluster(d, outcome, xs, 'lab', 'w')
    return dict(ai_per_10pts=res['ai10'], n=n, labs=int(d['lab'].nunique()), fe=list(fe), drop_llm=drop_llm)


def bins(lp, outcome, years, B=300, seed=0):
    """Mean outcome per AI band (post papers) with a lab-cluster bootstrap interval; outcome demeaned within lab first (lab fixed effects)."""
    d = lp[lp['year'].isin(years) & lp[outcome].notna() & lp['ai_share_main'].notna()].copy()
    d[outcome] = d[outcome] - d.groupby('lab')[outcome].transform('mean') + d[outcome].mean()
    d['band'] = pd.cut(d['ai_share_main'], [b[0] for b in BANDS] + [BANDS[-1][1]], labels=[b[2] for b in BANDS], right=True)
    rows = []
    for band, x in d.groupby('band', observed=True):
        rows.append(dict(band=str(band), mean=float(np.average(x[outcome], weights=x['w'])), n=int(len(x))))
    # lab-cluster bootstrap, vectorised: per lab and band the weighted sum and the weight; a draw re-weights labs by multinomial counts
    li, labs = pd.factorize(d['lab']); bi = d['band'].cat.codes.to_numpy()
    nb = len(d['band'].cat.categories)
    num = np.zeros((len(labs), nb)); den = np.zeros((len(labs), nb))
    np.add.at(num, (li, bi), (d[outcome] * d['w']).to_numpy()); np.add.at(den, (li, bi), d['w'].to_numpy())
    cnt = np.random.default_rng(seed).multinomial(len(labs), np.full(len(labs), 1.0 / len(labs)), size=B).astype(float)
    with np.errstate(invalid='ignore', divide='ignore'):
        est = (cnt @ num) / (cnt @ den)
    cats = [str(c) for c in d['band'].cat.categories]
    for r in rows:
        j = cats.index(r['band'])
        r['lo'], r['hi'] = (float(v) for v in np.nanpercentile(est[:, j], [2.5, 97.5]))
    return rows


def cohort_fit(pp, coh, outcome):
    """E3: year-standardised outcome ~ AI share x budding (post papers of budding/established labs), school and year fixed effects, SE on lab."""
    d = pp[pp['year'] >= POST_FIRST].copy()
    d['lab'] = d['labs'].map(lambda s: (json.loads(s) or [None])[0])
    d = d.merge(coh[['lab', 'cohort']], on='lab')
    d = d[d['cohort'].isin(['budding', 'established']) & d[outcome].notna() & d['ai_share_main'].notna()].copy()
    if d['cohort'].nunique() < 2:
        return None
    d['school'] = d['lab'].str.split('::').str[0]
    d['ai10'] = d['ai_share_main'] * 10
    d['budding'] = (d['cohort'] == 'budding').astype(float)
    d['ai10_x_budding'] = d['ai10'] * d['budding']
    yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
    d = pd.concat([d, yd], axis=1)
    xs = ['ai10', 'budding', 'ai10_x_budding'] + list(yd.columns)
    d = within(d, [outcome] + xs, 'school')
    res, n = ols_cluster(d, outcome, xs, 'lab')
    return dict(**{k: res[k] for k in ('ai10', 'budding', 'ai10_x_budding')}, n=n, labs=int(d['lab'].nunique()),
                papers_budding=int((d['budding'] > d['budding'].mean()).sum()))


def cmd_fit(a):
    coh = pd.read_parquet(OUT / 'pi_cohort.parquet') if (OUT / 'pi_cohort.parquet').exists() else None
    for sp in a.space:
        lp = pd.read_parquet(OUT / f'measures_{safe(sp)}.parquet')
        pp = pd.read_parquet(OUT / f'papers_{safe(sp)}.parquet')
        post, placebo = range(POST_FIRST, LAST + 1), range(NOV_FIRST, PRE_LAST + 1)
        res = dict(space=sp, generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), distance='cosine (1 - cos) on centred, L2-normalised vectors',
                   shift={o: dict(pre=float(np.average(lp.loc[lp['pre'] & lp[o].notna(), o], weights=lp.loc[lp['pre'] & lp[o].notna(), 'w'])),
                                  post=float(np.average(lp.loc[(lp['year'] >= POST_FIRST) & lp[o].notna(), o], weights=lp.loc[(lp['year'] >= POST_FIRST) & lp[o].notna(), 'w'])))
                          for o in ('z_lab', 'z_field_lab', 'z_nov_lab', 'rel')},
                   E1=dict(post=dose_fit(lp, 'z_lab', post), placebo_2019_2022=dose_fit(lp, 'z_lab', placebo),
                           post_topic_fe=dose_fit(lp, 'z_lab', post, fe=('lab', 'topic')) if 'topic' in lp else None,
                           post_no_llm_titles=dose_fit(lp, 'z_lab', post, drop_llm=True) if 'llm' in lp else None,
                           llm_title_share_post=float(lp.loc[lp['year'] >= POST_FIRST, 'llm'].mean()) if 'llm' in lp else None),
                   E2=dict(z_field_lab=dict(post=dose_fit(lp, 'z_field_lab', post), placebo_2019_2022=dose_fit(lp, 'z_field_lab', placebo),
                                            post_topic_fe=dose_fit(lp, 'z_field_lab', post, fe=('lab', 'topic')) if 'topic' in lp else None,
                                            post_no_llm_titles=dose_fit(lp, 'z_field_lab', post, drop_llm=True) if 'llm' in lp else None),
                           rel=dict(post=dose_fit(lp, 'rel', post), placebo_2019_2022=dose_fit(lp, 'rel', placebo)),
                           z_nov_lab=dict(post=dose_fit(lp, 'z_nov_lab', post), placebo_2019_2022=None,
                                          post_topic_fe=dose_fit(lp, 'z_nov_lab', post, fe=('lab', 'topic')) if 'topic' in lp else None,
                                          post_no_llm_titles=dose_fit(lp, 'z_nov_lab', post, drop_llm=True) if 'llm' in lp else None)),
                   E3=dict(d_field_zy=cohort_fit(pp, coh, 'd_field_zy'), nov_zy=cohort_fit(pp, coh, 'nov_zy')) if coh is not None else None)
        (OUT / f'fit_{safe(sp)}.json').write_text(json.dumps(res, indent=1))
        b = []
        for o in ('z_lab', 'z_field_lab', 'z_nov_lab', 'rel'):
            for r in bins(lp, o, post):
                b.append(dict(outcome=o, **r))
        pd.DataFrame(b).to_parquet(OUT / f'bins_{safe(sp)}.parquet', index=False)
        log(fit=sp, E1=res['E1']['post'])


def cmd_citeage(a):
    """Citation age against AI share (owner 2026-11-30: the citation-age gradient as a page panel). Citation age = mean years between a paper and
    the works its own reference section cites (e32 ftrefs; 97% of full texts). Per paper-lab row (the ft_specter2 lab table, weights 1/n_labs):
    cite_age (years), z_cite_lab (in SDs of the lab's own 2016-2022 citation ages: how far from what the lab usually cites), recent2 (share of
    references from the last two years). Fits as E1 (lab + year FE; + topic FE; placebo 2019-2022); bands: mean by AI band for each post year,
    lab-cluster bootstrap; reference: the 2016-2022 mean. -> OUT/citeage.json"""
    lp = pd.read_parquet(OUT / 'measures_ft_specter2.parquet', columns=['r', 'lab', 'k', 'year', 'pre', 'ai_share_main', 'w', 'topic'])
    ft = pd.read_parquet(E32 / 'ftrefs' / 'ftrefs.parquet', columns=['k', 'ft_cite_age_mean', 'ft_recent2'])
    lp = lp.merge(ft.rename(columns={'ft_cite_age_mean': 'cite_age', 'ft_recent2': 'recent2'}), on='k', how='left')
    lp['z_cite_lab'] = standardise_within_lab(lp, 'cite_age', lp['pre'], MIN_PRE)
    post, placebo = range(POST_FIRST, LAST + 1), range(NOV_FIRST, PRE_LAST + 1)
    fits = {o: dict(post=dose_fit(lp, o, post), post_topic_fe=dose_fit(lp, o, post, fe=('lab', 'topic')), placebo_2019_2022=dose_fit(lp, o, placebo))
            for o in ('cite_age', 'z_cite_lab', 'recent2')}
    rng = np.random.default_rng(20261130)
    edges = [b[0] for b in BANDS] + [BANDS[-1][1]]
    by_year = {}
    for y in post:
        d = lp[(lp['year'] == y) & lp['cite_age'].notna() & lp['ai_share_main'].notna()].copy()
        d['band'] = pd.cut(d['ai_share_main'], edges, labels=[b[2] for b in BANDS])
        li, labs = pd.factorize(d['lab']); bi = d['band'].cat.codes.to_numpy(); nb = len(BANDS)
        num = np.zeros((len(labs), nb)); den = np.zeros((len(labs), nb))
        np.add.at(num, (li, bi), (d['cite_age'] * d['w']).to_numpy()); np.add.at(den, (li, bi), d['w'].to_numpy())
        cnt = rng.multinomial(len(labs), np.full(len(labs), 1.0 / len(labs)), size=300).astype(float)
        with np.errstate(invalid='ignore', divide='ignore'):
            est = (cnt @ num) / (cnt @ den)
        rows = []
        for j, b in enumerate(BANDS):
            x = d[d['band'] == b[2]]
            if len(x) < 50:
                continue
            lo, hi = np.nanpercentile(est[:, j], [2.5, 97.5])
            rows.append(dict(band=b[2], mean=round(float(np.average(x['cite_age'], weights=x['w'])), 3), lo=round(float(lo), 3), hi=round(float(hi), 3), n=int(len(x))))
        by_year[str(y)] = rows
    pre = lp[lp['pre'] & lp['cite_age'].notna()]
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), source='citation ages from each paper\'s own reference section (e32 ftrefs)',
               coverage=float(lp['cite_age'].notna().mean()), pre_mean=float(np.average(pre['cite_age'], weights=pre['w'])), fits=fits, by_year=by_year)
    (OUT / 'citeage.json').write_text(json.dumps(out, indent=1))
    log(citeage=fits['cite_age']['post'], z=fits['z_cite_lab']['post'])


SITE_SPACES = [   # page order: the wording control (original vs rewritten abstracts) sits between the whole paper and citations
    ('ft_specter2', 'Whole paper, original wording', 'SPECTER2 on the main body of the full text'),
    ('abs:specter2_proximity', 'Abstract, original wording', 'SPECTER2 (proximity adapter) on title and abstract as published'),
    ('abs:specter2_proximity__allai', 'Abstract, every one AI-rewritten', 'the same model on each abstract after Qwen2.5-7B rewrote it with one fixed prompt: wording is AI for every paper'),
    ('cites', 'Citations', 'what the paper cites: TF-IDF over cited works, 256-dimensional SVD; no wording at all'),
    # paper features and the v1 Wikipedia spaces are off the page (2026-12-01): their TF-IDF + SVD distance hid convergence (deepdive.py);
    # Wikipedia now has its own section (wiki2.py site -> 'wikimap')
    ('abs:specter2_base', 'Abstract, original wording (SPECTER2 base)', 'robustness: the base model'),
    ('abs:specter2_base__allai', 'Abstract, AI-rewritten (SPECTER2 base)', 'robustness: the base model'),
]


def cmd_site(a):
    """The Distinct or Converging page's data: OUT/site/distinct.json from every space whose fit exists (E1, E2; E3 stays in the fit files)."""
    out = dict(meta=dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), distance='cosine distance (1 - cosine similarity) on centred, unit-length vectors',
                         bands=[b[2] for b in BANDS], years=dict(pre=[FIRST, PRE_LAST], post=[POST_FIRST, LAST], placebo=[NOV_FIRST, PRE_LAST]),
                         k_field=K_FIELD, k_novelty=K_NOV, novelty_years_back=NOV_BACK, min_pre_papers=MIN_PRE, topics=N_TOPICS,
                         llm_title_pattern=LLM_RX.pattern, schools=len(AS.ALL40)), spaces=[])
    cov = OUT / 'cites_coverage.csv'
    if cov.exists():
        out['meta']['citation_coverage_by_year'] = {str(int(r.year)): round(float(r.share_with_citation_vector), 4) for r in pd.read_csv(cov).itertuples()}
    for sid, label, how in SITE_SPACES:
        f, b = OUT / f'fit_{safe(sid)}.json', OUT / f'bins_{safe(sid)}.parquet'
        if not f.exists() or not b.exists():
            continue
        r = json.loads(f.read_text())
        bins = pd.read_parquet(b)
        out['spaces'].append(dict(id=sid, label=label, how=how, main=not (sid.startswith('abs:specter2_base') or sid == 'npz:wiki'),
                                  shift=r['shift'], E1=r['E1'], E2=r['E2'],
                                  bins={o: [dict(band=x.band, mean=round(x.mean, 4), lo=round(x.lo, 4), hi=round(x.hi, 4), n=int(x.n)) for x in g.itertuples()]
                                        for o, g in bins.groupby('outcome')}))
    # the Wikipedia map: wiki3 (instructed Qwen3-Embedding-4B + CSLS, owner 2026-12-01) when it has been built, else wiki2
    for m in ('wiki3', 'wiki2'):
        if (OUT / m / 'site.json').exists():
            out['wikimap'] = dict(json.loads((OUT / m / 'site.json').read_text()), map=m)
            break
    if (OUT / 'citeage.json').exists():
        out['citeage'] = json.loads((OUT / 'citeage.json').read_text())
    d = OUT / 'site'
    d.mkdir(exist_ok=True)
    (d / 'distinct.json').write_text(json.dumps(out, separators=(',', ':')))
    log(site=str(d / 'distinct.json'), spaces=[x['id'] for x in out['spaces']])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['measures', 'fit', 'pis', 'refs_chunk', 'refs_merge', 'site', 'citeage'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    ap.add_argument('--space', nargs='*', default=['ft_specter2'])
    a = ap.parse_args()
    if a.cmd == 'measures':
        a.space = a.space[0]
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
