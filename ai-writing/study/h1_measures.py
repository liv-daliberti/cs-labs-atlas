"""H1 measures per year (2005-2025) on the fixed-size yearly samples, with institution-cluster bootstrap replicates.

usage: h1_measures.py VARIANT [--boot B]      VARIANT in main | nodl | nollm      (CPU, h1.slurm; ~16 GB)
For every measure the output holds an array (B+1, years): row 0 is the point estimate, rows 1..B resample the 300 cohort institutions (by the paper's primary institution)
with replacement and recompute the measure for ALL years from the same weights (cross-year dependence kept). Output: work/h1-dlwave-20261201/series/<variant>.npz

measures (name: definition)                                        narrowing direction
  ent_sub, ent_top   Shannon entropy of the OpenAlex subfield / topic mix           down
  hhi_sub, hhi_top   Herfindahl index of the same mixes                             up
  jsd_sub, jsd_top   mean pairwise JSD between institutions' mixes (m papers drawn per institution; weights w_i w_j, i != j)   down
  e2_k1/5/10/20      mean distance to the k nearest same-year papers of OTHER institutions (h1_knn.py)                         down
  disp               mean pairwise cosine distance in the year (exact, from per-institution sums)                              down
  vendi              Vendi score (exp entropy of the eigenvalues of the cosine Gram matrix / n; exact via the 768 x 768 second moment)   down
  ref_overlap        mean pairwise cosine between institutions' reference-count vectors (fixed mention budget per institution)  up
  top1_share         share of reference mentions that go to the top 1% most-cited works of the sample (fixed pooled mention budget)  up
  ref_age_med        median reference age, years (cited-work year from the full snapshot id->year table)                         descriptive
  share_dl, share_llm   share of papers with the deep-learning / labrel-LLM regex in title+abstract
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

import h1_knn as K

H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
F300 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/field300-2026-11-08')
NI = 300
M_JSD = 25          # papers drawn per institution for the topic-mix JSD
R_JSD = 3
MM_REF = 500        # reference mentions drawn per institution for the overlap
M_TOP = 100000      # pooled mention budget of the top-1% share
AGE_MAX = 60
YEARS = list(range(2005, 2026))


def log(**kw):
    print(kw, flush=True)


def jsd_matrix(P):
    """P (n, c) rows are probability vectors -> (n, n) Jensen-Shannon divergence (nats)."""
    def ent(x):
        with np.errstate(divide='ignore', invalid='ignore'):
            return -np.nansum(np.where(x > 0, x * np.log(x), 0.0), axis=-1)
    n = len(P)
    H = ent(P)
    out = np.zeros((n, n))
    for a in range(0, n, 16):
        mid = (P[a:a + 16, None, :] + P[None, :, :]) / 2
        out[a:a + 16] = ent(mid) - (H[a:a + 16, None] + H[None, :]) / 2
    return out


def pair_mean(W, M):
    """Weighted mean over pairs i != j of the matrix M (NaN = not eligible): W (B, n)."""
    E = (~np.isnan(M)).astype(float)
    np.fill_diagonal(E, 0)
    M0 = np.nan_to_num(M)
    np.fill_diagonal(M0, 0)
    num = np.einsum('bi,ij,bj->b', W, M0, W)
    den = np.einsum('bi,ij,bj->b', W, E, W)
    return num / np.maximum(den, 1e-12)


def load_refs(S, years):
    """{year: (rows into S, ptr, flat)} reference lists of the sample papers of the year (S order)."""
    out = {}
    for y in years:
        f = (F300 / 'refs' / f'year={y}.parquet') if y >= 2016 else (H1 / 'tables' / 'refs' / f'year={y}.parquet')
        r = pd.read_parquet(f, columns=['work', 'refs'])
        rows = np.flatnonzero(S['year'].to_numpy() == y)
        pos = pd.Series(np.arange(len(r)), index=r['work'].to_numpy()).reindex(S['work'].to_numpy()[rows]).to_numpy().astype(int)
        lists = r['refs'].to_numpy()[pos]
        ln = np.array([len(x) for x in lists])
        flat = np.concatenate([np.asarray(x, np.int64) for x in lists]) if ln.sum() else np.empty(0, np.int64)
        out[y] = (rows, np.concatenate([[0], np.cumsum(ln)]), flat)
        del r
    return out


def gather(ptr, flat, sel):
    """Concatenated reference lists of papers sel (positions into the year's rows); returns (flat values, owner position)."""
    ln = ptr[sel + 1] - ptr[sel]
    own = np.repeat(sel, ln)
    start = np.repeat(ptr[sel], ln)
    off = np.arange(ln.sum()) - np.repeat(np.cumsum(ln) - ln, ln)
    return flat[start + off], own


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('variant')
    ap.add_argument('--boot', type=int, default=120)
    a = ap.parse_args()
    v, B = a.variant, a.boot
    S = pd.read_parquet(H1 / 'sample.parquet')
    rows, n = K.variant_rows(S, v)
    kn = np.load(H1 / 'knn' / f'{v}.npz')
    assert (kn['rows'] == rows).all()
    e2 = kn['e2']
    V = np.load(H1 / 'sample_vectors.npy', mmap_mode='r')
    mu = np.asarray(V[::7], np.float32).mean(0)
    D = S.iloc[rows].reset_index(drop=True)
    D['prim'] = D['prim'].fillna(-1).astype(int)
    log(variant=v, n_per_year=n, rows=len(D), no_prim=int((D['prim'] < 0).sum()))
    rng = np.random.default_rng(20261201 + B)
    W = np.ones((B + 1, NI))
    W[1:] = np.array([np.bincount(rng.integers(0, NI, NI), minlength=NI) for _ in range(B)])
    W2 = W.copy()   # the same weights for every measure and year
    refs = load_refs(S, YEARS)
    wy = np.load(H1 / 'tables' / 'work_year.npz')
    # codes
    sub = pd.factorize(D['subfield'].fillna(-1))[0]
    top = pd.factorize(D['topic'].fillna(-1))[0]
    has_t = D['topic'].notna().to_numpy()
    res = {k: np.full((B + 1, len(YEARS)), np.nan) for k in
           ['ent_sub', 'ent_top', 'hhi_sub', 'hhi_top', 'jsd_sub', 'jsd_top', 'e2_k1', 'e2_k5', 'e2_k10', 'e2_k20', 'disp', 'vendi', 'ref_overlap', 'top1_share', 'ref_age_med',
            'share_dl', 'share_llm', 'share_llm_title']}
    cov = []
    for yi, y in enumerate(YEARS):
        t0 = time.time()
        m = np.flatnonzero(D['year'].to_numpy() == y)
        c = D['prim'].to_numpy()[m]
        okc = c >= 0
        cnt = np.bincount(c[okc], minlength=NI).astype(float)
        # --- topic mix
        for nm, code, mask in (('sub', sub, has_t), ('top', top, has_t)):
            sel = m[mask[m] & okc]
            ncat = code.max() + 1
            C = np.bincount(D['prim'].to_numpy()[sel] * ncat + code[sel], minlength=NI * ncat).reshape(NI, ncat).astype(float)
            tot = W @ C
            p = tot / tot.sum(1, keepdims=True)
            with np.errstate(divide='ignore', invalid='ignore'):
                res[f'ent_{nm}'][:, yi] = -np.nansum(np.where(p > 0, p * np.log(p), 0), 1)
            res[f'hhi_{nm}'][:, yi] = (p ** 2).sum(1)
            # JSD with m papers per institution
            if nm == 'sub' or v == 'main':
                acc, nr = np.zeros((NI, NI)), 0
                el = [i for i in range(NI) if (D['prim'].to_numpy()[sel] == i).sum() >= M_JSD]
                for r in range(R_JSD if nm == 'sub' else 1):
                    P = np.zeros((len(el), ncat))
                    for k, i in enumerate(el):
                        pool = sel[D['prim'].to_numpy()[sel] == i]
                        pick = rng.choice(pool, M_JSD, replace=False)
                        P[k] = np.bincount(code[pick], minlength=ncat) / M_JSD
                    acc[np.ix_(el, el)] += jsd_matrix(P)
                    nr += 1
                Mj = acc / nr
                inel = np.isin(np.arange(NI), el)
                Mj[~inel, :] = np.nan
                Mj[:, ~inel] = np.nan
                res[f'jsd_{nm}'][:, yi] = pair_mean(W, Mj)
                if nm == 'sub':
                    cov.append(dict(year=y, jsd_institutions=len(el)))
        # --- E2
        for j, k in enumerate(K.KS):
            val = e2[m, j]
            ok = ~np.isnan(val) & okc
            s_c = np.bincount(c[ok], weights=val[ok], minlength=NI)
            n_c = np.bincount(c[ok], minlength=NI).astype(float)
            res[f'e2_k{k}'][:, yi] = (W @ s_c) / (W @ n_c)
        # --- method shares
        for nm, col in (('share_dl', 'dl'), ('share_llm', 'llm'), ('share_llm_title', 'llm_title')):
            x = D[col].fillna(False).to_numpy(bool)[m].astype(float)
            res[nm][:, yi] = (W @ np.bincount(c[okc], weights=x[okc], minlength=NI)) / (W @ cnt)
        # --- dispersion and Vendi from per-institution moments (centred, normalised vectors)
        X = np.asarray(V[rows[m]], np.float32) - mu
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        X, cc = X[okc].astype(np.float64), c[okc]
        o = np.argsort(cc, kind='stable')
        X, cc = X[o], cc[o]
        bounds = np.searchsorted(cc, np.arange(NI + 1))
        s_c = np.zeros((NI, 768))
        S_c = np.zeros((NI, 768, 768))
        for i in range(NI):
            g = X[bounds[i]:bounds[i + 1]]
            if len(g):
                s_c[i] = g.sum(0)
                S_c[i] = g.T @ g
        n_tot = W @ cnt
        s = W @ s_c
        res['disp'][:, yi] = 1 - ((s ** 2).sum(1) - n_tot) / (n_tot * (n_tot - 1))
        Sflat = S_c.reshape(NI, -1)
        for b0 in range(0, B + 1, 20):
            Sb = (W[b0:b0 + 20] @ Sflat).reshape(-1, 768, 768) / n_tot[b0:b0 + 20, None, None]
            lam = np.linalg.eigvalsh(Sb)
            lam = np.clip(lam, 1e-15, None)
            res['vendi'][b0:b0 + 20, yi] = np.exp(-(lam * np.log(lam)).sum(1))
        del S_c, Sflat
        # --- references: journal + conference works with a reference list
        rrows, ptr, flat = refs[y]
        inv = pd.Series(np.arange(len(rrows)), index=rrows)
        spos = rows[m]
        pos = inv.reindex(spos).to_numpy().astype(int)
        vt = D['venue_type'].to_numpy()[m]
        nref = D['n_refs'].to_numpy()[m]
        elig = np.isin(vt, ['journal', 'conference']) & (nref > 0) & okc
        jc = np.isin(vt, ['journal', 'conference'])
        cov.append(dict(year=y, n=len(m), journal_conf=int(jc.sum()), journal_conf_with_refs=int((jc & (nref > 0)).sum()), with_refs_all=int((nref > 0).sum())))
        fl, own = gather(ptr, flat, pos[elig])
        ci = np.repeat(c[elig], ptr[pos[elig] + 1] - ptr[pos[elig]])
        # cited-work year
        j = np.searchsorted(wy['w'], fl)
        j = np.clip(j, 0, len(wy['w']) - 1)
        known = wy['w'][j] == fl
        age = np.clip(y - wy['y'][j].astype(int), 0, AGE_MAX)
        cov[-1]['ref_mentions'] = int(len(fl)); cov[-1]['ref_year_known'] = float(known.mean()) if len(fl) else float('nan')
        H = np.zeros((NI, AGE_MAX + 1))
        np.add.at(H, (ci[known], age[known]), 1)
        tot = W @ H
        cdf = tot.cumsum(1) / tot.sum(1, keepdims=True)
        res['ref_age_med'][:, yi] = (cdf < 0.5).sum(1)
        by_inst = [fl[ci == i] for i in range(NI)]
        # overlap with a fixed mention budget per institution
        el = [i for i in range(NI) if len(by_inst[i]) >= MM_REF]
        from scipy import sparse
        acc = None
        for r in range(R_JSD):
            rows_i, cols_i = [], []
            for k, i in enumerate(el):
                pick = rng.choice(by_inst[i], MM_REF, replace=False)
                rows_i.append(np.full(MM_REF, k)); cols_i.append(pick)
            ri, ci2 = np.concatenate(rows_i), np.concatenate(cols_i)
            uq, inv2 = np.unique(ci2, return_inverse=True)
            Mx = sparse.csr_matrix((np.ones(len(ri)), (ri, inv2)), shape=(len(el), len(uq)))
            nrm = np.sqrt(np.asarray(Mx.multiply(Mx).sum(1)).ravel())
            G = (Mx @ Mx.T).toarray() / np.outer(nrm, nrm)
            Mr = np.full((NI, NI), np.nan)
            Mr[np.ix_(el, el)] = G
            acc = Mr if acc is None else acc + Mr
        res['ref_overlap'][:, yi] = pair_mean(W, acc / R_JSD)
        cov[-1]['ref_overlap_institutions'] = len(el)
        # top-1% share with a fixed pooled mention budget
        for b in range(B + 1):
            w = W[b].astype(int)
            pool = np.concatenate([np.tile(by_inst[i], w[i]) for i in np.flatnonzero(w) if len(by_inst[i])])
            if len(pool) < M_TOP:
                continue
            draw = rng.choice(pool, M_TOP, replace=False)
            _, cn = np.unique(draw, return_counts=True)
            kk = max(1, int(np.ceil(0.01 * len(cn))))
            res['top1_share'][b, yi] = np.sort(cn)[::-1][:kk].sum() / M_TOP
        log(year=y, seconds=int(time.time() - t0), e2_10=float(res['e2_k10'][0, yi]), vendi=float(res['vendi'][0, yi]), top1=float(res['top1_share'][0, yi]))
    out = H1 / 'series'
    out.mkdir(exist_ok=True)
    pd.DataFrame(cov).groupby('year', as_index=True).first().to_csv(out / f'coverage_{v}.csv')
    np.savez(out / f'{v}.npz', years=np.array(YEARS), W=W2, **res)
    log(done=v)


if __name__ == '__main__':
    main()
