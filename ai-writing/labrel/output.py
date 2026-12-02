"""X7: does AI raise output, and is the extra output more alike? (productivity panel + within-lab sibling papers). Outputs only to labrel/output/.

  output.py panel     -> output/lab_year.parquet, students_x7.parquet, student_papers_x7.parquet, panel.json  (OpenAlex lab-paper counts, AI exposure, students)
  output.py prod      -> output/productivity.json            (output_prod.py: PPML FE, staggered-adoption event studies, coverage/IPW checks)
  output.py pairs     -> output/pairs_<space>.parquet        (output_sib.py: within lab-year pairs above a similarity floor)
  output.py sample    -> output/handcheck_sample.csv         (40 pairs across the similarity range, to be labelled by hand)
  output.py sib       -> output/siblings.json                (calibration, sibling share, dose, placebo, E2 rerun)
"""
import argparse
import gzip
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.path.append(str(HERE.parent))
sys.path.append(str(HERE))
import atlas_paths as P  # noqa: E402
import ai_schools as AS  # noqa: E402

STUDY = Path(P.HOMOGENIZATION_STUDY)
E32 = STUDY / 'work' / 'entropy32-20261123'
OUT = STUDY / 'work' / 'ai40-20261130' / 'labrel' / 'output'
LABREL = OUT.parent
FIRST, LAST = 2016, 2025
STUDENT_ROLES = ('phd', 'doctoral', 'ph.d', 'student', 'graduate', 'masters', 'master', 'undergrad')
NON_STUDENT = ('postdoc', 'visiting', 'researcher', 'staff', 'faculty', 'professor', 'engineer', 'scientist', 'intern', 'member', 'alumn')


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def norm_name(s):
    s = re.sub(r'[^a-z ]', '', re.sub(r'\s+', ' ', str(s or '').lower().replace('-', ' ')))
    return ' '.join(sorted(s.split()))


def student_role(rec):
    """'phd'/'student' only for phd/doctoral/masters/undergraduate/student roles; anything naming postdoc, visiting, staff... (without a PhD role) is 'other'."""
    txt = ' '.join(str(r).lower() for r in rec.get('roles', []))
    phd = any(k in txt for k in ('phd', 'doctoral', 'ph.d'))
    if any(k in txt for k in NON_STUDENT) and not phd:
        return 'other'
    if phd:
        return 'phd'
    return 'student' if any(k in txt for k in STUDENT_ROLES) else 'other'


# ---------------------------------------------------------------- panel
def cmd_panel(a):
    OUT.mkdir(parents=True, exist_ok=True)
    sc = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['k', 'year', 'ai_share_main', 'has_emb'])
    ai = dict(zip(sc['k'], sc['ai_share_main']))
    scored_k = set(sc['k'])
    import sqlite3   # IPW weights live in the 9-school universe (atl ids): oa -> atl id -> w_ft
    uni = P.AI_WRITING / 'data' / 'embeddings' / 'universe.sqlite'   # the 9-school universe the IPW weights were fitted on (its atl ids)
    db = sqlite3.connect(f'file:{uni}?mode=ro', uri=True, timeout=600)
    up = pd.read_sql('select paper_id, oa from papers', db); db.close()
    up['k'] = up['oa'].fillna('').str.rsplit('/', n=1).str[-1]
    wt = pd.read_parquet(P.AI_WRITING / 'data' / 'labstudy' / 'ipw' / 'ipw_weights.parquet', columns=['paper_id', 'w_ft', 'in_ft'])
    wk = up.merge(wt, on='paper_id').drop_duplicates('k').set_index('k')
    w_ft, in_ft = wk['w_ft'].to_dict(), wk['in_ft'].to_dict()
    lp_rows, risk_rows, st_rows, sp_rows = [], [], [], []
    for s in AS.ALL40:
        d = P.data('lab_papers.jsonl.gz', s)
        if not d.exists():
            log(missing=s); continue
        first_author = {}
        with gzip.open(d, 'rt') as f:
            for line in f:
                r = json.loads(line)
                y = r.get('year')
                if y is None or not (FIRST <= int(y) <= LAST):
                    continue
                k = (r.get('oa') or '').rsplit('/', 1)[-1] or r.get('work') or r.get('doi')
                wid = r.get('work') or k
                bl = r.get('byline') or []
                first_author[wid] = norm_name(bl[0]) if bl else ''
                first_author[k] = first_author[wid]
                lp_rows.append((s, f"{s}::{r['pi']}", wid, k, int(y), (r.get('authorship') or {}).get('position')))
        for q in json.load(open(P.data('pis.json', s))):
            lab = f"{s}::{q['pi']}"
            ps = q.get('periods') or []
            if not ps:
                risk_rows.append((s, lab, None, None)); continue
            for p in ps:
                a0 = int(str(p.get('start'))[:4]) if str(p.get('start') or '')[:4].isdigit() else FIRST
                b0 = int(str(p.get('end'))[:4]) if str(p.get('end') or '')[:4].isdigit() else LAST
                risk_rows.append((s, lab, a0, b0))
        sf, spf = P.data('students.json', s), P.data('student_papers.jsonl.gz', s)
        if sf.exists():
            for pi, lst in json.load(open(sf)).items():
                for rec in lst:
                    ys = sorted({int(y) for x in rec.get('relations', []) if isinstance(x, dict) for y in (x.get('years') or []) if str(y).isdigit()})
                    sid = rec.get('atlasId') or rec.get('person')
                    st_rows.append((s, f'{s}::{pi}', f'{s}:{sid}', student_role(rec), ys[0] if ys else None, ys[-1] if ys else None))
        if spf.exists():
            with gzip.open(spf, 'rt') as f:
                for line in f:
                    r = json.loads(line)
                    k = (r.get('oa') or '').rsplit('/', 1)[-1] or r.get('work') or r.get('doi')
                    wid = r.get('work') or k
                    fa = bool(r.get('byline')) and norm_name(r.get('byline')) == first_author.get(k, 'x')
                    sp_rows.append((s, f"{s}::{r['pi']}", f"{s}:{r['student']}", wid, k, r['status'], fa))
    lp = pd.DataFrame(lp_rows, columns=['school', 'lab', 'work', 'k', 'year', 'position']).drop_duplicates(['lab', 'work'])
    lp['ai'] = lp['k'].map(ai)
    lp['scored'] = lp['ai'].notna()
    lp['in_corpus'] = lp['k'].isin(scored_k)
    lp['w_ft'] = lp['k'].map(w_ft)
    lp['in_ft'] = lp['k'].map(in_ft)
    log(lab_paper_rows=len(lp), labs=lp['lab'].nunique(), scored=int(lp['scored'].sum()))
    rk = pd.DataFrame(risk_rows, columns=['school', 'lab', 'a', 'b'])
    first_paper = lp.groupby('lab')['year'].min()
    yrs = []
    for lab, g in rk.groupby('lab'):
        ys = set()
        for _, r in g.iterrows():
            a0, b0 = (r['a'], r['b']) if pd.notna(r['a']) else (first_paper.get(lab, np.nan), LAST)
            if pd.notna(a0):
                ys |= set(range(max(FIRST, int(a0)), min(LAST, int(b0)) + 1))
        yrs += [(lab, y) for y in sorted(ys)]
    for lab in set(lp['lab']) - set(rk['lab']):
        yrs += [(lab, y) for y in range(int(first_paper[lab]), LAST + 1)]
    win = pd.DataFrame(yrs, columns=['lab', 'year']).drop_duplicates().assign(in_window=True)
    cnt = lp.groupby(['lab', 'year']).agg(n_papers=('work', 'size'), n_first=('position', lambda x: int((x == 'first').sum())), n_last=('position', lambda x: int((x == 'last').sum())),
                                           n_scored=('scored', 'sum'), n_corpus=('in_corpus', 'sum')).reset_index()
    ly = win.merge(cnt, on=['lab', 'year'], how='outer')
    ly['in_window'] = ly['in_window'].fillna(False).astype(bool)
    for c in ('n_papers', 'n_first', 'n_last', 'n_scored', 'n_corpus'):
        ly[c] = ly[c].fillna(0).astype(int)
    sc_ = lp[lp['scored']]
    ly = ly.merge(sc_.groupby(['lab', 'year'])['ai'].agg(ai_mean='mean', ai_ge25=lambda x: (x >= 0.25).mean()).reset_index(), on=['lab', 'year'], how='left')
    ip = sc_[sc_['w_ft'].notna()].assign(wa=lambda d: d['w_ft'] * d['ai']).groupby(['lab', 'year']).agg(sw=('w_ft', 'sum'), swa=('wa', 'sum')).reset_index()
    ip['ai_mean_ipw'] = ip['swa'] / ip['sw']
    ly = ly.merge(ip[['lab', 'year', 'ai_mean_ipw']], on=['lab', 'year'], how='left')
    ly = ly.merge(lp[lp['in_ft'].notna()].groupby(['lab', 'year'])['in_ft'].mean().rename('ft_cov').reset_index(), on=['lab', 'year'], how='left')
    ly['school'] = ly['lab'].str.split('::').str[0]
    ly['cov_rate'] = ly['n_scored'] / ly['n_papers'].where(ly['n_papers'] > 0)
    ly.to_parquet(OUT / 'lab_year.parquet', index=False)
    stu = pd.DataFrame(st_rows, columns=['school', 'lab', 'student', 'role', 'y0', 'y1']).drop_duplicates(['lab', 'student'])
    sp = pd.DataFrame(sp_rows, columns=['school', 'lab', 'student', 'work', 'k', 'status', 'is_first']).drop_duplicates(['lab', 'student', 'work'])
    sp = sp.merge(lp[['lab', 'work', 'year']].drop_duplicates(), on=['lab', 'work'], how='left')
    sp.to_parquet(OUT / 'student_papers_x7.parquet', index=False)
    stu.to_parquet(OUT / 'students_x7.parquet', index=False)
    json.dump(dict(built=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), lab_papers=len(lp), labs=int(lp['lab'].nunique()), lab_years=len(ly),
                   lab_years_outside_window=int((~ly['in_window']).sum()), students=len(stu), student_roles=stu['role'].value_counts().to_dict(),
                   student_paper_links=len(sp)), open(OUT / 'panel.json', 'w'), indent=1)
    log(done='panel', lab_years=len(ly), students=len(stu))


# ---------------------------------------------------------------- regression helpers
def ppml(d, y, xs, fes, cl, w=None, iters=60, tol=1e-10):
    """Poisson pseudo-ML with high-dimensional FE (IRLS, weighted alternating-projection demeaning), lab-clustered sandwich (ppmlhdfe-style).
    Returns ({x: b, se, lo, hi, p} on the log scale, n, V, beta)."""
    from scipy import stats
    d = d.reset_index(drop=True)
    while True:   # separation: a group (lab, student, year) with all-zero outcome has a fixed effect of -inf; drop it as ppmlhdfe does
        keep = np.ones(len(d), bool)
        for f in fes:
            keep &= (d.groupby(f)[y].transform('sum') > 0).to_numpy()
        if keep.all():
            break
        d = d[keep].reset_index(drop=True)
    Y = d[y].to_numpy(float)
    X = d[xs].to_numpy(float)
    fe = [pd.factorize(d[f])[0] for f in fes]
    sw = d[w].to_numpy(float) if w else np.ones(len(d))

    def demean(Z, wt):
        Z = Z.copy()
        for _ in range(200):
            Z0 = Z.copy()
            for g in fe:
                den = np.maximum(np.bincount(g, wt), 1e-300)
                for c in range(Z.shape[1]):
                    Z[:, c] -= (np.bincount(g, Z[:, c] * wt) / den)[g]
            if np.abs(Z - Z0).max() < 1e-7:
                break
        return Z
    mu = (Y + Y.mean()) / 2
    eta = np.log(mu)
    dev0 = np.inf
    for it in range(iters):
        wt = mu * sw
        z = eta + (Y - mu) / mu
        Zs = demean(np.column_stack([z, X]), wt)
        Xt = Zs[:, 1:]
        beta = np.linalg.solve((Xt * wt[:, None]).T @ Xt + 1e-10 * np.eye(X.shape[1]), (Xt * wt[:, None]).T @ Zs[:, 0])
        res = z - X @ beta
        al = res - demean(res[:, None], wt)[:, 0]
        eta = X @ beta + al
        mu = np.exp(np.clip(eta, -30, 30))
        dev = 2 * np.sum(sw * (np.where(Y > 0, Y * np.log(np.where(Y > 0, Y, 1) / mu), 0) - (Y - mu)))
        if abs(dev - dev0) < tol * (abs(dev) + 1):
            break
        dev0 = dev
    wt = mu * sw
    Xt = demean(X, wt)
    sc = Xt * (sw * (Y - mu))[:, None]
    g = pd.factorize(d[cl])[0]
    S = np.zeros((g.max() + 1, X.shape[1])); np.add.at(S, g, sc)
    B = np.linalg.pinv((Xt * wt[:, None]).T @ Xt)
    G = g.max() + 1
    V = B @ (S.T @ S) @ B * (G / (G - 1))
    se = np.sqrt(np.maximum(np.diag(V), 0))
    t = stats.norm.ppf(0.975)
    return {x: dict(b=float(beta[i]), se=float(se[i]), lo=float(beta[i] - t * se[i]), hi=float(beta[i] + t * se[i]),
                    p=float(2 * stats.norm.sf(abs(beta[i] / se[i]))) if se[i] > 0 else None) for i, x in enumerate(xs)}, int(len(d)), V, beta


def wald_joint(beta, V, idx):
    from scipy import stats
    b = beta[idx]
    q = float(b @ np.linalg.pinv(V[np.ix_(idx, idx)]) @ b)
    return dict(chi2=q, df=len(idx), p=float(stats.chi2.sf(q, len(idx))))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['panel', 'prod', 'pairs', 'sample', 'sib'])
    ap.add_argument('--space', default='abs:specter2_proximity')
    a = ap.parse_args()
    if a.cmd == 'panel':
        cmd_panel(a)
    else:
        import importlib
        getattr(importlib.import_module('output_prod' if a.cmd == 'prod' else 'output_sib'), 'cmd_' + a.cmd)(a)
