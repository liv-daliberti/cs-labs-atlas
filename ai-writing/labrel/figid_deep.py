"""I2b deep dive on I2's figure-identifiability result, from the stored shard embeddings (captions, DINOv2 image means, whole-paper SPECTER2). Exact expected
top-k of I1's task (50 random candidate labs, chance .02): for a test paper whose own-lab similarity is s and with nb of the other L-1 eligible labs scoring
higher, P(top-k among 50 random labs) is a hypergeometric cdf, so no random draws are needed. Cosine on centred unit vectors; centroids per lab-year.

  q1   shared authors: own-lab centroid built from all other lab-year papers / without papers sharing any author with the test paper / without as many RANDOM
       papers (matched count) / same-first-author-only vs different-first-author-only (equal counts). -> deep/q1.json
  q23  venue and topic: venue-residualised vectors; within-venue, within-subfield and within-topic tasks (8 candidate labs). -> deep/q23.json
  q4   persistence: centroids from 2016-18, test on 2023-25 (and the reverse; within-period leave-one-out for reference), same labs. -> deep/q4.json
  q5   linear probe vs nearest centroid, paper-grouped CV on the 50 labs with most papers. -> deep/q5.json
  q6   cross-lab neighbour distance (E2-like) with fixed-size yearly pools. -> deep/q6.json
Every command needs the study's 40-school env (CS_ATLAS_EMBEDDINGS, CS_ATLAS_AI_SCHOOLS=all; asserted by figid_meta.py)."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figid as F  # noqa: E402

OUT = F.OUT / 'deep'
PERIODS = {'2016-18': range(2016, 2019), '2023-25': range(2023, 2026)}
NCAND = 50
SPACES0 = ("cap", "img", "text")
SPACES = SPACES0


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=float), flush=True)


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.json').write_text(json.dumps(obj, indent=1, default=float))
    log(wrote=name)


def load():
    d = F.load()
    V = F.vecs(d)
    common = np.nonzero((d['has_cap'] & d['has_img'] & d['emb_row'].notna()).to_numpy())[0]
    m = pd.read_parquet(OUT / 'meta.parquet')
    d = d.merge(m, on='k', how='left')
    sub = d.iloc[common].reset_index(drop=True)
    X = {k: F.prep(V[k], common) for k in SPACES}
    sub['authors'] = sub['authors'].map(lambda s: set(json.loads(s)) if isinstance(s, str) else set())
    return sub, X


def p_topk(nb, L1, k=NCAND - 1, topk=1):
    """P(own lab in the top `topk` of NCAND = k+1 random candidates) given nb of the L1 other labs beat it."""
    nb = np.asarray(nb)
    return hypergeom.cdf(topk - 1, L1, np.minimum(nb, L1), k)


def unit(S):
    return S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)


def lab_boot(df, col, B=1000, seed=7):
    """mean of col over papers with a lab bootstrap (labs resampled; ratio of sums). -> (mean, lo, hi)"""
    g = df.groupby('lab')[col].agg(['sum', 'count'])
    s, c = g['sum'].to_numpy(), g['count'].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), (B, len(g)))
    bs = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
    return float(s.sum() / c.sum()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def diff_boot(a, b, col='p', B=1000, seed=8):
    """paired difference of means (same papers) with lab bootstrap."""
    t = pd.DataFrame(dict(lab=a['lab'].to_numpy(), d=a[col].to_numpy() - b[col].to_numpy()))
    return lab_boot(t, 'd', B, seed)


def drop_frequent(sub, thresh=0.5):
    """remove from each paper's author set the authors present on >= thresh of the lab's sample papers (the PI, whose name form varies)."""
    out = [None] * len(sub)
    for _, g in sub.groupby('lab'):
        cnt = {}
        for s_ in g['authors']:
            for a in s_:
                cnt[a] = cnt.get(a, 0) + 1
        freq = {a for a, c in cnt.items() if c >= thresh * len(g)}
        for i, s_ in zip(g.index, g['authors']):
            out[i] = s_ - freq
    return out


def year_eval(sub, X, y, rng, minp=6):
    """For one year: per paper the nb/L1 under each own-centroid variant. Returns DataFrame rows per paper, or None."""
    g = sub[(sub['year'] == y)]
    cnt = g.groupby('lab').size()
    labs = cnt[cnt >= minp].index.to_numpy()
    g = g[g['lab'].isin(labs)]
    L = len(labs)
    if L < 60:
        return None
    li = pd.Categorical(g['lab'], categories=labs).codes
    rows = g.index.to_numpy()
    out = {s: [] for s in SPACES}
    recs = []
    for s in SPACES:
        Xs = X[s][rows]
        Ssum = np.zeros((L, Xs.shape[1]), np.float32)
        np.add.at(Ssum, li, Xs)
        C = unit(Ssum)
        out[s] = (Xs, Ssum, C)
    for l in range(L):
        idx = np.nonzero(li == l)[0]
        m = len(idx)
        auth = [sub.at[rows[i], 'authors_x'] for i in idx]
        first = [sub.at[rows[i], 'first_author'] for i in idx]
        share = np.zeros((m, m), bool)
        for a in range(m):
            for b in range(m):
                share[a, b] = a == b or bool(auth[a] & auth[b])
        samefirst = np.array([[first[a] == first[b] and first[a] != '' for b in range(m)] for a in range(m)])
        np.fill_diagonal(samefirst, False)
        n_share = share.sum(1) - 1
        for a in range(m):
            keep_ns = ~share[a]                       # others with no shared author
            if keep_ns.sum() == 0:
                continue
            others = np.nonzero(np.arange(m) != a)[0]
            rnd = rng.permutation(others)[:len(others) - int(keep_ns.sum())]   # random papers to drop, as many as the sharing ones
            keep_r = np.ones(m, bool)
            keep_r[a] = False
            keep_r[rnd] = False
            same = samefirst[a]
            diff = ~samefirst[a] & (np.arange(m) != a)
            ok_split = same.sum() >= 1 and diff.sum() >= 1
            if ok_split:
                k_ = min(same.sum(), diff.sum())
                sidx = rng.permutation(np.nonzero(same)[0])[:k_]
                didx = rng.permutation(np.nonzero(diff)[0])[:k_]
            base = np.ones(m, bool)
            base[a] = False
            rec = dict(k=sub.at[rows[idx[a]], 'k'], lab=labs[l], year=y, n_share=int(n_share[a]), n_others=m - 1, split=ok_split)
            for s in SPACES:
                Xs, Ssum, C = out[s]
                x = Xs[idx[a]]
                sims_other = C @ x
                sims_other[l] = -9
                variants = {'all': base, 'noauth': keep_ns, 'random': keep_r}
                for vn, keep in variants.items():
                    own = unit((Xs[idx][keep]).sum(0, keepdims=True))[0]
                    nb = int((sims_other > x @ own).sum())
                    rec[f'{s}_{vn}_nb'] = nb
                if ok_split:
                    for vn, ii in (('same', sidx), ('diff', didx)):
                        own = unit(Xs[idx][ii].sum(0, keepdims=True))[0]
                        rec[f'{s}_{vn}_nb'] = int((sims_other > x @ own).sum())
            rec['L1'] = L - 1
            recs.append(rec)
    return pd.DataFrame(recs)


def cmd_q1(a):
    rng = np.random.default_rng(20261205)
    sub, X = load()
    sub['authors_x'] = drop_frequent(sub)
    log(papers=len(sub), with_authors=float(sub['authors_x'].map(len).gt(0).mean()))
    res = []
    for y in range(2016, 2026):
        r = year_eval(sub, X, y, rng)
        if r is not None:
            res.append(r)
            log(year=y, n=len(r))
    R = pd.concat(res, ignore_index=True)
    for s in SPACES:
        for vn in ('all', 'noauth', 'random', 'same', 'diff'):
            c = f'{s}_{vn}_nb'
            R[f'{s}_{vn}_p'] = np.where(R[c].notna(), p_topk(R[c].fillna(0), R['L1']), np.nan)
    R.to_parquet(OUT / 'q1_papers.parquet')
    out = dict(n_papers_eval=int(len(R)), mean_share=float(R['n_share'].mean()), frac_with_share=float((R['n_share'] > 0).mean()), by_period={})
    for per, yrs in PERIODS.items():
        Rp = R[R['year'].isin(list(yrs))]
        o = dict(n=int(len(Rp)), frac_sharing=float((Rp['n_share'] > 0).mean()), mean_n_share=float(Rp['n_share'].mean()))
        for s in SPACES:
            o[s] = {}
            for vn in ('all', 'noauth', 'random'):
                o[s][vn] = lab_boot(Rp.assign(p=Rp[f'{s}_{vn}_p']), 'p')
            sp = Rp[Rp['split']]
            for vn in ('same', 'diff'):
                o[s][vn + '_split'] = lab_boot(sp.assign(p=sp[f'{s}_{vn}_p']), 'p')
            o[s]['all_on_split'] = lab_boot(sp.assign(p=sp[f'{s}_all_p']), 'p')
            o[s]['n_split'] = int(len(sp))
            # sharing-subset: papers that DO share authors: accuracy with the full centroid vs without
            sh = Rp[Rp['n_share'] > 0]
            o[s]['all_on_sharing'] = lab_boot(sh.assign(p=sh[f'{s}_all_p']), 'p')
            o[s]['noauth_on_sharing'] = lab_boot(sh.assign(p=sh[f'{s}_noauth_p']), 'p')
            o[s]['random_on_sharing'] = lab_boot(sh.assign(p=sh[f'{s}_random_p']), 'p')
            o[s]['n_sharing'] = int(len(sh))
        out['by_period'][per] = o
        log(period=per, **{s: [round(o[s][v][0], 3) for v in ('all', 'noauth', 'random')] for s in SPACES})
    save('q1', out)


def cell_eval(sub, X, cellcol, minp, minlabs, rng, ncand=8, restrict=None):
    """Within-cell task: for every (cell, period) labs with >= minp papers there; per paper leave-one-out nearest centroid among `ncand` random labs of
    the cell (exact). restrict: optional boolean mask of papers allowed. Returns per-paper frame (lab, cell, period, p_<space>_t1/t5, nlabs)."""
    recs = []
    for per, yrs in list(PERIODS.items()) + [('all', range(2016, 2026))]:
        g = sub[sub['year'].isin(list(yrs)) & sub[cellcol].notna()]
        if restrict is not None:
            g = g[restrict[g.index]]
        for cell, h in g.groupby(cellcol):
            c = h.groupby('lab').size()
            labs = c[c >= minp].index
            h = h[h['lab'].isin(labs)]
            if len(labs) < minlabs:
                continue
            li = pd.Categorical(h['lab'], categories=labs).codes
            L = len(labs)
            kk = min(ncand, L) - 1
            r = dict(k=h['k'].to_numpy(), lab=h['lab'].to_numpy(), cell=cell, period=per, nlabs=L, year=h['year'].to_numpy())
            # own-lab papers sharing an author with each test paper (within this cell and period)
            au = h['authors_x'].tolist()
            shr = [None] * len(h)
            for l in range(L):
                ii = np.nonzero(li == l)[0]
                for a_ in ii:
                    shr[a_] = np.array([b_ for b_ in ii if b_ == a_ or (au[a_] & au[b_])])
            nsh = np.array([len(x) - 1 for x in shr])
            r['n_share'] = nsh
            for s in SPACES:
                Xs = X[s][h.index.to_numpy()]
                Ssum = np.zeros((L, Xs.shape[1]), np.float32)
                np.add.at(Ssum, li, Xs)
                C = unit(Ssum)
                cntl = np.bincount(li, minlength=L)
                sims = Xs @ C.T
                sims[np.arange(len(li)), li] = -9
                own_na = Ssum[li] - np.stack([Xs[x].sum(0) for x in shr])
                ok_na = (cntl[li] - np.array([len(x) for x in shr])) >= 1
                for vn, own, ok in (('all', Ssum[li] - Xs, cntl[li] >= 2), ('noauth', own_na, ok_na)):
                    so = (Xs * unit(own)).sum(1)
                    nb = (sims > so[:, None]).sum(1)
                    r[f'{s}_{vn}_t1'] = np.where(ok, p_topk(nb, L - 1, kk, 1), np.nan)
                    r[f'{s}_{vn}_t5'] = np.where(ok, p_topk(nb, L - 1, kk, 5), np.nan)
            r['chance'] = 1.0 / (kk + 1)
            recs.append(pd.DataFrame(r))
    return pd.concat(recs, ignore_index=True) if recs else pd.DataFrame()


def summarise_cells(R, cols=('cap_all_t1', 'img_all_t1', 'text_all_t1', 'cap_noauth_t1', 'img_noauth_t1', 'text_noauth_t1')):
    out = {}
    for per, g in R.groupby('period'):
        o = dict(papers=int(len(g)), labs=int(g['lab'].nunique()), cells=int(g['cell'].nunique()), chance=float(g['chance'].mean()))
        for c in cols:
            gg = g[g[c].notna()]
            o[c] = lab_boot(gg.assign(p=gg[c]), 'p', B=500)
        out[per] = o
    return out


def cmd_q23(a):
    rng = np.random.default_rng(20261206)
    sub, X = load()
    res = {}
    # venue fixed effects: residualise on venue means (venues with >= 30 sample papers; the rest share one group)
    ven = sub['source_id'].fillna('none')
    big = ven.value_counts()
    ven = ven.where(ven.map(big) >= 30, 'other')
    log(venues=int(ven.nunique()), other_share=float((ven == 'other').mean()))
    Xv = {}
    for s in SPACES:
        M = X[s].copy()
        for v, idx in ven.groupby(ven).groups.items():
            M[np.asarray(idx)] -= M[np.asarray(idx)].mean(0)
        Xv[s] = unit(M)
    res['venue_groups'] = int(ven.nunique())
    # I2 task (per-year, 50 labs) on venue-residualised vectors, period means
    sub['authors_x'] = drop_frequent(sub)
    for tag, XX in (('plain', X), ('venue_resid', Xv)):
        res[f'task50_{tag}'] = {}
        rs = [year_eval(sub, XX, y, rng) for y in range(2016, 2026)]
        R = pd.concat([r for r in rs if r is not None], ignore_index=True)
        for per, yrs in PERIODS.items():
            Rp = R[R['year'].isin(list(yrs))]
            res[f'task50_{tag}'][per] = {s: lab_boot(Rp.assign(p=p_topk(Rp[f'{s}_all_nb'], Rp['L1'])), 'p') for s in SPACES}
        log(task=tag, **{p: {s: round(v[0], 3) for s, v in d.items()} for p, d in res[f'task50_{tag}'].items()})
    # within venue (venues with enough labs), within subfield, within topic: 8-candidate task
    for name, col, minp, minlabs in (('venue', 'source_id', 4, 8), ('subfield', 'subfield', 5, 8), ('topic', 'topic_id', 4, 8)):
        R = cell_eval(sub, X, col, minp, minlabs, rng)
        if len(R):
            res[f'within_{name}'] = summarise_cells(R)
            R.to_parquet(OUT / f'cells_{name}.parquet')
            log(within=name, **{p: [round(v['cap_noauth_t1'][0], 3), round(v['img_noauth_t1'][0], 3), round(v['text_noauth_t1'][0], 3), v['labs'], v['cells']] for p, v in res[f'within_{name}'].items()})
        # same on venue-residualised image vectors
    # venue-residualised within-subfield, to see if the within-topic residual is venue
    R = cell_eval(sub, Xv, 'subfield', 5, 8, rng)
    res['within_subfield_venue_resid'] = summarise_cells(R)
    # per-subfield table (all years pooled)
    R = pd.read_parquet(OUT / 'cells_subfield.parquet')
    R = R[R['period'] == 'all']
    tab = []
    for cell, g in R.groupby('cell'):
        tab.append(dict(subfield=cell, papers=len(g), labs=int(g['lab'].nunique()), chance=float(g['chance'].mean()), **{c: float(g[c].mean()) for c in ('cap_all_t1', 'img_all_t1', 'text_all_t1', 'cap_noauth_t1', 'img_noauth_t1', 'text_noauth_t1', 'img_noauth_t5')}))
    res['subfield_table'] = sorted(tab, key=lambda r: -r['papers'])
    save('q23', res)


def cmd_q4(a):
    rng = np.random.default_rng(20261207)
    sub, X = load()
    sub['authors_x'] = drop_frequent(sub)
    per = {k: sub['year'].isin(list(v)) for k, v in PERIODS.items()}
    cnt = {k: sub[m].groupby('lab').size() for k, m in per.items()}
    labs = cnt['2016-18'][cnt['2016-18'] >= 6].index.intersection(cnt['2023-25'][cnt['2023-25'] >= 6].index)
    L = len(labs)
    log(labs_both=L)
    out = dict(labs=int(L))
    for s in SPACES:
        Xs = X[s]
        S_ = {}
        for k, m in per.items():
            g = sub[m & sub['lab'].isin(labs)]
            li = pd.Categorical(g['lab'], categories=labs).codes
            Z = np.zeros((L, Xs.shape[1]), np.float32)
            np.add.at(Z, li, Xs[g.index.to_numpy()])
            S_[k] = (g, li, Z)
        out[s] = {}
        for tr, te in (('2016-18', '2023-25'), ('2023-25', '2016-18'), ('2016-18', '2016-18'), ('2023-25', '2023-25')):
            g, li, _ = S_[te]
            Ctr = unit(S_[tr][2])
            Xt = Xs[g.index.to_numpy()]
            if tr == te:     # leave-one-out
                own = unit(S_[tr][2][li] - Xt)
                so = (Xt * own).sum(1)
            else:
                so = (Xt * Ctr[li]).sum(1)
            sims = Xt @ Ctr.T
            sims[np.arange(len(li)), li] = -9
            nb = (sims > so[:, None]).sum(1)
            gg = g.assign(p1=p_topk(nb, L - 1), p5=p_topk(nb, L - 1, topk=5))
            out[s][f'train {tr} test {te}'] = dict(top1=lab_boot(gg.assign(p=gg['p1']), 'p'), top5=lab_boot(gg.assign(p=gg['p5']), 'p'), n=int(len(gg)))
        # within-period references with the test paper's author-sharing papers removed from its own centroid (and as many random papers, as a control)
        for te in PERIODS:
            g, li, Z = S_[te]
            Ctr = unit(Z)
            Xt = Xs[g.index.to_numpy()]
            au = g['authors_x'].tolist()
            own_na = np.zeros_like(Xt)
            own_rn = np.zeros_like(Xt)
            okk = np.zeros(len(g), bool)
            for l in range(L):
                ii = np.nonzero(li == l)[0]
                for a_ in ii:
                    sh = np.array([b_ for b_ in ii if b_ != a_ and (au[a_] & au[b_])], int)
                    keep = np.array([b_ for b_ in ii if b_ != a_ and b_ not in set(sh)], int)
                    if len(keep) == 0:
                        continue
                    okk[a_] = True
                    own_na[a_] = Xt[keep].sum(0)
                    others = np.array([b_ for b_ in ii if b_ != a_], int)
                    own_rn[a_] = Xt[rng.permutation(others)[:len(keep)]].sum(0)
            sims = Xt @ Ctr.T
            sims[np.arange(len(li)), li] = -9
            for vn, own in (('noauth', own_na), ('random', own_rn)):
                so = (Xt * unit(own)).sum(1)
                nb = (sims > so[:, None]).sum(1)
                gg = g.assign(p1=p_topk(nb, L - 1))[okk]
                out[s][f'train {te} test {te} {vn}'] = dict(top1=lab_boot(gg.assign(p=gg['p1']), 'p'), n=int(len(gg)))
        log(space=s, **{k: round(v['top1'][0], 3) for k, v in out[s].items()})
    # the I2 yearly task on the balanced panel of labs (>= 6 papers in both periods), period means
    pan = sub[sub['lab'].isin(labs)].reset_index(drop=True)
    Xp = {s: X[s][sub['lab'].isin(labs).to_numpy()] for s in SPACES}
    pan['authors_x'] = [set()] * len(pan)
    R = pd.concat([r for r in (year_eval(pan, Xp, y, rng, minp=6) for y in range(2016, 2026)) if r is not None], ignore_index=True)
    out['panel_task50'] = {}
    for per_, yrs in PERIODS.items():
        Rp = R[R['year'].isin(list(yrs))]
        out['panel_task50'][per_] = {s: lab_boot(Rp.assign(p=p_topk(Rp[f'{s}_all_nb'], Rp['L1'])), 'p') for s in SPACES}
    log(panel=out['panel_task50'])
    save('q4', out)


def cmd_q6(a):
    """E2-like: mean cosine distance from each paper to its 10 nearest same-year papers of OTHER labs, in a pool of fixed size N (random subsets, 20 draws)."""
    rng = np.random.default_rng(20261208)
    sub, X = load()
    N, K, DRAWS = 1100, 10, 20
    res = {s: {} for s in SPACES}
    perpaper = {s: pd.Series(0.0, index=sub.index) for s in SPACES}
    npp = pd.Series(0, index=sub.index)
    for y in range(2016, 2026):
        g = sub[sub['year'] == y]
        if len(g) < N:
            log(skip=y, n=len(g))
            continue
        for s in SPACES:
            vals = []
            for _ in range(DRAWS):
                pick = rng.choice(g.index.to_numpy(), N, replace=False)
                Z = X[s][pick]
                labs = sub.loc[pick, 'lab'].to_numpy()
                D = 1 - Z @ Z.T
                D[labs[:, None] == labs[None, :]] = 9
                dk = np.sort(D, 1)[:, :K].mean(1)
                vals.append(dk.mean())
                if s in SPACES:
                    perpaper[s].loc[pick] += dk
                    if s == 'cap':
                        npp.loc[pick] += 1
            res[s][y] = dict(mean=float(np.mean(vals)), sd=float(np.std(vals)))
        log(year=y, **{s: round(res[s][y]['mean'], 4) for s in SPACES})
    out = dict(pool=N, k=K, draws=DRAWS, by_year=res)
    pp = sub[['k', 'lab', 'year', 'ai_share_main']].copy()
    for s in SPACES:
        pp[f'e2_{s}'] = perpaper[s] / npp.replace(0, np.nan)
    pp.to_parquet(OUT / 'q6_papers.parquet')
    save('q6', out)


def cmd_q5(a):
    from sklearn.linear_model import LogisticRegression
    sub, X = load()
    cnt = sub.groupby('lab').size().sort_values(ascending=False)
    labs = cnt.index[:50]
    g = sub[sub['lab'].isin(labs)].copy()
    log(labs=50, papers=len(g), min_per_lab=int(cnt.iloc[49]))
    y = pd.Categorical(g['lab'], categories=labs).codes
    # folds: group by (lab, first author) so a student's papers stay together, 5 folds, stratified by lab through random assignment of groups within lab
    rng = np.random.default_rng(20261209)
    grp = (g['lab'] + '|' + g['first_author'].fillna('')).to_numpy()
    fold = np.zeros(len(g), int)
    for l in range(50):
        idx = np.nonzero(y == l)[0]
        gs = pd.unique(grp[idx])
        rng.shuffle(gs)
        gm = {gg: i % 5 for i, gg in enumerate(gs)}
        fold[idx] = [gm[x] for x in grp[idx]]
    res = {}
    spaces = dict(cap=X['cap'][g.index.to_numpy()], img=X['img'][g.index.to_numpy()], text=X['text'][g.index.to_numpy()])
    spaces['cap+img'] = F.combine([spaces['cap'], spaces['img']])
    spaces['img+text'] = F.combine([spaces['img'], spaces['text']])
    for name, Z in spaces.items():
        pr_nc = np.zeros((len(g), 50))
        pr_lr = np.zeros((len(g), 50))
        for f in range(5):
            tr, te = fold != f, fold == f
            S_ = np.zeros((50, Z.shape[1]), np.float32)
            np.add.at(S_, y[tr], Z[tr])
            pr_nc[te] = Z[te] @ unit(S_).T
            for C in (1.0,):
                clf = LogisticRegression(C=C * 10, max_iter=300).fit(Z[tr], y[tr])
                pr_lr[te] = clf.predict_log_proba(Z[te])
        def acc(P):
            r = (P > P[np.arange(len(y)), y][:, None]).sum(1)
            return dict(top1=float((r == 0).mean()), top5=float((r < 5).mean()))
        res[name] = dict(centroid=acc(pr_nc), probe=acc(pr_lr))
        log(space=name, **res[name])
    save('q5', dict(labs=50, papers=int(len(g)), chance_top1=0.02, chance_top5=0.1, spaces=res))


def cmd_q6b(a):
    """The abstract / whole-paper E2 series with FIXED-size yearly pools (N random single-lab papers per year, DRAWS pools), distance to the 10 nearest papers of
    OTHER labs in the pool, next to the stored growing-pool d_field. Needs the 40-school embedding store (asserted)."""
    import os

    import labrel as LR
    assert os.environ.get('CS_ATLAS_EMBEDDINGS', '').endswith('ai40-20261130/emb') and os.environ.get('CS_ATLAS_AI_SCHOOLS') == 'all', 'set the 40-school store'
    df = LR.papers()
    df = df[df['labs'].map(len) == 1].reset_index(drop=True)
    df['lab'] = df['labs'].map(lambda v: v[0])
    rng = np.random.default_rng(20261214)
    N, K, DRAWS = 15000, 10, 3
    res = {}
    for name in ('abs:specter2_proximity', 'ft_specter2'):
        idx, V = LR.space(name, df)
        assert len(idx) > 100000, len(idx)
        sub = df.iloc[idx].reset_index(drop=True)
        res[name] = {}
        for y in range(2016, 2026):
            g = np.nonzero((sub['year'] == y).to_numpy())[0]
            if len(g) < N:
                log(skip=y, n=len(g), space=name)
                continue
            vals = []
            for _ in range(DRAWS):
                pick = rng.choice(g, N, replace=False)
                Z = V[pick]
                labs = pd.factorize(sub.loc[pick, 'lab'])[0]
                acc = np.empty(N, np.float32)
                for s0 in range(0, N, 3000):
                    Sm = Z[s0:s0 + 3000] @ Z.T
                    Sm[labs[s0:s0 + 3000, None] == labs[None, :]] = -9
                    top = -np.partition(-Sm, K, axis=1)[:, :K]
                    acc[s0:s0 + 3000] = 1 - top.mean(1)
                vals.append(float(acc.mean()))
            res[name][y] = dict(mean=float(np.mean(vals)), sd=float(np.std(vals)), n_year=int(len(g)))
            log(space=name, year=y, **res[name][y])
    d = pd.read_parquet(LR.OUT / 'measures_abs_specter2_proximity.parquet', columns=['year', 'd_field'])
    res['stored_growing_pool_abs_d_field'] = {int(y): float(v) for y, v in d.groupby('year')['d_field'].mean().items()}
    res['pool'] = N
    save('q6b', res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['q1', 'q23', 'q4', 'q5', 'q6', 'q6b'])
    a = ap.parse_args()
    {'q1': cmd_q1, 'q23': cmd_q23, 'q4': cmd_q4, 'q5': cmd_q5, 'q6': cmd_q6, 'q6b': cmd_q6b}[a.cmd](a)
