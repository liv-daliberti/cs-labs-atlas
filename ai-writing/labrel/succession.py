"""F2: PI succession / lab lineage. Two questions on the 40-school study corpus.

(1) NEW-PI START POSITION. PIs whose dated appointment began in 2023-25 against 2017-21, in their first three PI years: distance to the field
    (E2 d_field, year-standardised), distance to the parent lab (1 - sa, below), topic entropy (size-matched, relative to established labs of the
    same school in the same calendar window). School fixed effects (+ topic fixed effects), cluster on lab. Cohort = calendar period here.
(2) PARENT-CHILD LABS. A child is an atlas PI who also appears as a student or postdoc of another atlas PI (the parent). sa = the child's paper in
    year t against the parent lab's papers of t-3..t-1: joint papers (both PIs on the byline) excluded, pool size-matched to 6 papers, top-3 mean
    cosine, mean of 20 draws (lineage `sa`, as in students.py). Lab-pair FE; post (2023-25) against 2019-22; placebo breaks inside 2017-22; AI dose;
    all-AI rewrite control; unrelated control parent (same school, other parent lab) as a difference-in-differences comparison.

  succession.py links   -> OUT/links.parquet (parent-child candidates with basis), OUT/pis.parquet, OUT/coverage.json, OUT/lab_bylines.parquet
  succession.py pairs   -> OUT/pairs.parquet (child paper x pair: sa, control sa, orig and rewrite), OUT/start_papers.parquet, OUT/start_labs.parquet
  succession.py fit     -> OUT/succession.json (then REPORT.md by succession_report.py)

Identity of a child: normalised exact name (token set; or a subset with >= 2 shared tokens when a work links it) of a student/postdoc roster
record of the parent against the names/Latin aliases of an atlas PI, AND one of: `paper` (a work in the child's lab papers is also a student-linked
paper of that roster record), `coauthor` (the parent is on the byline of a lab paper of the child), `roster` (name only: kept as a weak basis only
for names unique among atlas PIs and not a common Han name). Roster-only links for common Han names are never used. Outputs go to OUT only.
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
import labrel as LR  # noqa: E402

STUDY = Path(P.HOMOGENIZATION_STUDY)
W40 = STUDY / 'work' / 'ai40-20261130' / 'labrel'
OUT = W40 / 'succession'
SCHOOLS_TREE = Path(P.schools_base())  # per-school tree via atlas_paths (follows the data layout)
SPACE = 'abs:specter2_proximity'
HIST, M_POOL, K_NN, REPS = 3, 6, 3, 20
Y0, Y1 = 2017, 2025
HAN = set('wang li zhang liu chen yang huang zhao wu zhou xu sun ma zhu hu guo he lin gao luo zheng liang xie song tang han feng deng cao peng zeng xiao tian '
          'dong pan yuan cai jiang yu du ye cheng wei su lu ding ren shen yao lv jin fan shi zhong tan xia fu fang zou xiong bai meng qin qiu hou'
          ' jia xue yan dai duan lei qian tao long wan kong shao yin hao gu mao'.split())


def log(**kw):
    LR.log(**kw)


def norm_name(s):
    s = re.sub(r'[^a-z ]', '', re.sub(r'\s+', ' ', str(s or '').lower().replace('-', ' ')))
    return ' '.join(sorted(s.split()))


def key_of(s):
    """token-set key; names without Latin letters (CJK) keep the raw string."""
    k = norm_name(s)
    return k if k else str(s or '').strip()


def han_common(key):
    t = key.split()
    return (not t and bool(key)) or (len(t) <= 3 and any(x in HAN for x in t))


def name_sub(a, b):
    ta, tb = set(a.split()), set(b.split())
    return bool(ta and tb) and (ta == tb or (len(ta & tb) >= 2 and (ta <= tb or tb <= ta)))


def year_of(s):
    m = re.match(r'(\d{4})', str(s or ''))
    return int(m.group(1)) if m else None


def role_flags(rec):
    txt = ' '.join([str(r) for r in rec.get('roles', [])] + [str(x.get('role', '')) for x in rec.get('relations', []) if isinstance(x, dict)]).lower()
    post = bool(re.search(r'postdoc|post-doc', txt))
    stud = bool(re.search(r'\bphd|doctoral|master|undergrad|bachelor|\bstudent|graduate', txt)) and not re.search(r'visiting', ' '.join(map(str, rec.get('roles', []))).lower())
    return stud, post


def first_year(rec):
    ys = [int(y) for x in rec.get('relations', []) if isinstance(x, dict) for y in (x.get('years') or []) if isinstance(y, (int, float)) and 1985 <= y <= 2025]
    return min(ys) if ys else None


def schools():
    return sorted(p.name for p in SCHOOLS_TREE.iterdir() if (p / 'derived' / 'pis.json').exists() and (p / 'derived' / 'lab_papers.jsonl.gz').exists())


# ------------------------------------------------------------------ links
def cmd_links(a):
    OUT.mkdir(parents=True, exist_ok=True)
    df = LR.papers()
    labs_in_corpus = set(df['labs'].explode().dropna())
    n_papers = df.explode('labs').groupby('labs').size()
    pis, names_idx, pair_idx, oa_labs = {}, {}, {}, {}
    rosters, wlab, bylines = [], {}, {}
    for s in schools():
        d = SCHOOLS_TREE / s / 'derived'
        for q in json.load(open(d / 'pis.json')):
            lab = f"{s}::{q['pi']}"
            starts = [year_of(p.get('start')) for p in q.get('periods') or []]
            ends = [year_of(p.get('end')) for p in q.get('periods') or []]
            starts = [x for x in starts if x]
            ks = {key_of(n) for n in (q.get('names') or []) + (q.get('latinAliases') or []) + [q['pi']]}
            ks.discard('')
            oas = {str(x).rsplit('/', 1)[-1] for x in (q.get('oaAuthorIds') or []) + (q.get('openalexIds') or []) + (q.get('reviewedOpenAlex') or [])}
            pis[lab] = dict(lab=lab, school=s, pi=q['pi'], start=min(starts) if starts else None, end_open=any(e is None for e in ends) if ends else None,
                            n_periods=len(starts), keys=sorted(ks), oa_ids=sorted(oas), n_corpus_papers=int(n_papers.get(lab, 0)))
            for k in ks:
                names_idx.setdefault(k, set()).add(lab)
                t = sorted(k.split())
                for i in range(len(t)):
                    for j in range(i + 1, len(t)):
                        pair_idx.setdefault((t[i], t[j]), set()).add(lab)
            for o in oas:
                oa_labs.setdefault(o, set()).add(lab)
        with gzip.open(d / 'lab_papers.jsonl.gz', 'rt') as f:
            for line in f:
                r = json.loads(line)
                lab = f"{s}::{r['pi']}"
                w = (r.get('oa') or '').rsplit('/', 1)[-1]
                if w:
                    wlab.setdefault(lab, set()).add('oa:' + w)
                    bylines[(lab, 'oa:' + w)] = {key_of(b) for b in (r.get('byline') or [])}
        spw = {}
        with gzip.open(d / 'student_papers.jsonl.gz', 'rt') as f:
            for line in f:
                r = json.loads(line)
                w = (r.get('oa') or '').rsplit('/', 1)[-1]
                if w:
                    for k in (r['student'], r.get('studentAtlasId')):
                        if k:
                            spw.setdefault((r['pi'], k), set()).add('oa:' + w)
        for pi, lst in json.load(open(d / 'students.json')).items():
            for rec in lst:
                stud, post = role_flags(rec)
                if not (stud or post):
                    continue
                works = set()
                for k in (rec.get('person'), rec.get('atlasId'), *(rec.get('merged') or [])):
                    works |= spw.get((pi, k), set())
                rosters.append(dict(parent=f'{s}::{pi}', pname=rec.get('name'), keys=sorted({key_of(n) for n in [rec.get('name'), *(rec.get('aliases') or [])]} - {''}),
                                    stud=stud, post=post, fy=first_year(rec), works=works))
        log(school=s, pis=sum(1 for p in pis.values() if p['school'] == s), rosters=len(rosters))
    # mover flag: the same OpenAlex author id on a lab of another school with an earlier (or unknown) start
    for lab, p in pis.items():
        others = {l for o in p['oa_ids'] for l in oa_labs.get(o, ())} - {lab}
        p['same_person_labs'] = sorted(others)
        p['mover'] = any(pis[l]['school'] != p['school'] and (pis[l]['start'] or 9999) < (p['start'] or 0) for l in others)
    rows, dropped = {}, dict(han_name_only=0, ambiguous_name_only=0, self=0, timing=0)
    for r in rosters:
        parent = r['parent']
        pk = set(pis[parent]['keys'])
        cands = {}
        for k in r['keys']:
            for c in names_idx.get(k, ()):
                cands.setdefault(c, set()).add('exact')
            t = sorted(k.split())
            for i in range(len(t)):
                for j in range(i + 1, len(t)):
                    for c in pair_idx.get((t[i], t[j]), ()):
                        if c not in cands and any(name_sub(k, ck) for ck in pis[c]['keys']):
                            cands.setdefault(c, set()).add('subset')
        n_exact = sum(1 for v in cands.values() if 'exact' in v)
        for c, how in cands.items():
            if c == parent or set(pis[c]['keys']) & pk or set(pis[c]['oa_ids']) & set(pis[parent]['oa_ids']):
                dropped['self'] += 1
                continue
            child, pp = pis[c], pis[parent]
            shared = r['works'] & wlab.get(c, set())
            pkey = pp['keys']
            coauth = any(any(k in bylines[(c, w)] for k in pkey) for w in wlab.get(c, ()))
            basis = 'paper' if shared else 'coauthor' if coauth else 'roster'
            if basis == 'roster':
                if 'exact' not in how:
                    continue
                if any(han_common(k) for k in r['keys']):
                    dropped['han_name_only'] += 1
                    continue
                if n_exact > 1:
                    dropped['ambiguous_name_only'] += 1
                    continue
            if r['fy'] and child['start'] and r['fy'] > child['start'] + 1:
                dropped['timing'] += 1
                continue
            key = (parent, c)
            e = rows.setdefault(key, dict(parent=parent, child=c, school_parent=pp['school'], school_child=child['school'], basis=basis, stud=False, post=False,
                                          n_shared=0, first_year=r['fy'], child_start=child['start'], parent_start=pp['start'], mover_child=child['mover']))
            e['stud'] |= r['stud']; e['post'] |= r['post']; e['n_shared'] = max(e['n_shared'], len(shared))
            rank = {'paper': 0, 'coauthor': 1, 'roster': 2}
            if rank[basis] < rank[e['basis']]:
                e['basis'] = basis
    L = pd.DataFrame(rows.values())
    L['kind'] = np.where(L['stud'] & L['post'], 'both', np.where(L['stud'], 'student', 'postdoc'))
    L['child_papers'] = L['child'].map(lambda c: pis[c]['n_corpus_papers'])
    L['parent_papers'] = L['parent'].map(lambda c: pis[c]['n_corpus_papers'])
    L.to_parquet(OUT / 'links.parquet', index=False)
    P_ = pd.DataFrame(pis.values())
    P_['keys'] = P_['keys'].map(json.dumps); P_['oa_ids'] = P_['oa_ids'].map(json.dumps); P_['same_person_labs'] = P_['same_person_labs'].map(json.dumps)
    P_.to_parquet(OUT / 'pis.parquet', index=False)
    need = set(L['child']) | set(L['parent']) | {x for x in labs_in_corpus if x.split('::')[0] in set(L['school_parent'])}
    pd.DataFrame([dict(lab=l, paper_id=w, byline='|'.join(sorted(b))) for (l, w), b in bylines.items() if l in need]).to_parquet(OUT / 'lab_bylines.parquet', index=False)
    cov = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), roster_records=len(rosters), pis=len(pis), pis_dated_start=int(P_['start'].notna().sum()),
               candidate_links=len(L), dropped=dropped,
               by_basis_kind=L.groupby(['basis', 'kind']).size().rename('n').reset_index().to_dict('records'),
               by_child_school=L.groupby(['school_child', 'basis']).size().rename('n').reset_index().to_dict('records'))
    json.dump(cov, open(OUT / 'coverage.json', 'w'), indent=1, default=str)
    log(done='links', **{k: v for k, v in cov.items() if k in ('candidate_links', 'dropped', 'pis', 'pis_dated_start')})


# ------------------------------------------------------------------ pairs
def sa_of(V, qi, pool_idx, rng):
    draws = np.array([rng.choice(len(pool_idx), M_POOL, replace=False) for _ in range(REPS)])
    sims = V[pool_idx[draws]] @ V[qi]
    return float(np.sort(sims, axis=1)[:, -K_NN:].mean())


def cmd_pairs(a):
    L = pd.read_parquet(OUT / 'links.parquet')
    PI = pd.read_parquet(OUT / 'pis.parquet').set_index('lab')
    bl = pd.read_parquet(OUT / 'lab_bylines.parquet')
    bl = {(r.lab, r.paper_id): set(r.byline.split('|')) for r in bl.itertuples(index=False)}
    df = LR.papers()
    labmem = {}
    for r in df[['paper_id', 'year', 'labs']].itertuples(index=False):
        for lab in r.labs:
            labmem.setdefault(lab, []).append((r.paper_id, r.year))
    ai = dict(zip(df['paper_id'], df['ai_share_main']))
    yr = dict(zip(df['paper_id'], df['year']))
    labsof = dict(zip(df['paper_id'], df['labs'].map(set)))
    # control parent per pair: another parent lab of the same school (>= 12 papers), not a parent or relative of the child; seeded
    rng = np.random.default_rng(20261201)
    parents_by_school = {}
    for p in sorted(set(L['parent'])):
        if len(labmem.get(p, ())) >= 12:
            parents_by_school.setdefault(p.split('::')[0], []).append(p)
    kids = L.groupby('child')['parent'].agg(set).to_dict()
    ctrl = {}
    for r in L.itertuples(index=False):
        opts = [p for p in parents_by_school.get(r.school_child, []) if p != r.parent and p != r.child and p not in kids.get(r.child, set())]
        if not opts:
            opts = [p for ps in parents_by_school.values() for p in ps if p != r.parent and p != r.child and p not in kids.get(r.child, set())]
        ctrl[(r.parent, r.child)] = opts[rng.integers(len(opts))] if opts else None
    out = {}
    for variant, sp in (('orig', SPACE), ('allai', SPACE + '__allai')):
        idx, V = LR.space(sp, df)
        assert variant != 'orig' or len(idx) > 250000, f'only {len(idx)} abstract vectors loaded: wrong CS_ATLAS_EMBEDDINGS?'  # the rewrite store is smaller
        log(abstract_vectors=len(idx), variant=variant)
        pos = {df['paper_id'].iat[i]: j for j, i in enumerate(idx)}
        rg = np.random.default_rng(20261202)
        keys = {}
        for r in L.itertuples(index=False):
            ck = key_of(PI.at[r.child, 'pi'])
            pk = key_of(PI.at[r.parent, 'pi'])
            child_papers = [(p, y) for p, y in labmem.get(r.child, ()) if Y0 <= y <= Y1 and p in pos and r.parent not in labsof[p] and pk not in bl.get((r.child, p), ())]
            for tag, par in (('', r.parent), ('ctrl_', ctrl[(r.parent, r.child)])):
                if par is None:
                    continue
                for p, y in child_papers:
                    pool = [q for q, z in labmem.get(par, ()) if y - HIST <= z <= y - 1 and q in pos and r.child not in labsof[q] and ck not in bl.get((par, q), ())
                            and q != p]
                    if len(pool) < M_POOL:
                        continue
                    ci = np.array([pos[q] for q in pool])
                    keys.setdefault((r.parent, r.child, p), dict(parent=r.parent, child=r.child, paper_id=p, year=y, ai_share_main=ai[p]))[f'{tag}n_pool'] = len(pool)
                    keys[(r.parent, r.child, p)][f'{tag}sa_{variant}'] = sa_of(V, pos[p], ci, rg)
        out[variant] = keys
        log(variant=variant, rows=len(keys))
    rows = {}
    for variant, keys in out.items():
        for k, v in keys.items():
            rows.setdefault(k, {}).update(v)
    D = pd.DataFrame(rows.values())
    D = D.merge(L[['parent', 'child', 'school_parent', 'school_child', 'basis', 'kind', 'child_start', 'parent_start', 'mover_child']], on=['parent', 'child'])
    D['pair'] = D['parent'] + ' > ' + D['child']
    D['since_start'] = D['year'] - D['child_start']
    D.to_parquet(OUT / 'pairs.parquet', index=False)
    log(done='pairs', rows=len(D), pairs=D['pair'].nunique())


def cmd_start(a):
    df = LR.papers()
    labmem = {}
    for r in df[['paper_id', 'year', 'labs']].itertuples(index=False):
        for lab in r.labs:
            labmem.setdefault(lab, []).append((r.paper_id, r.year))
    start_tables(df, labmem, pd.read_parquet(OUT / 'pis.parquet').set_index('lab'))


def start_tables(df, labmem, PI):
    """New-PI start position inputs: per paper of a lab in its first three PI years: d_field_zy (orig and rewrite), topic; per lab: entropy; parent distance."""
    from sklearn.cluster import MiniBatchKMeans
    res = {}
    for variant, sp in (('orig', SPACE), ('allai', SPACE + '__allai')):
        pp = pd.read_parquet(W40 / f'papers_{LR.safe(sp)}.parquet', columns=['paper_id', 'd_field', 'd_field_zy'])
        res[variant] = pp.set_index('paper_id')
    idx, V = LR.space(SPACE, df)
    topic = MiniBatchKMeans(LR.N_TOPICS, random_state=20261201, batch_size=8192, n_init=3).fit_predict(V)
    tp = dict(zip(df['paper_id'].to_numpy()[idx], topic))
    rows = []
    PI = PI.copy()
    for lab, p in PI.iterrows():
        st = p['start']
        if pd.isna(st):
            continue
        for pid, y in labmem.get(lab, ()):
            rows.append(dict(lab=lab, school=p['school'], start=int(st), paper_id=pid, year=y, since=y - int(st), topic=tp.get(pid, -1)))
    S = pd.DataFrame(rows)
    S = S[(S['since'] >= 0) & (S['since'] <= 2) & (S['year'] <= Y1)]
    for v in ('orig', 'allai'):
        S[f'd_field_{v}'] = S['paper_id'].map(res[v]['d_field'])
        S[f'd_field_zy_{v}'] = S['paper_id'].map(res[v]['d_field_zy'])
    S['ai_share_main'] = S['paper_id'].map(dict(zip(df['paper_id'], df['ai_share_main'])))
    S['w'] = 1.0 / S['paper_id'].map(dict(zip(df['paper_id'], df['labs'].map(len)))).clip(lower=1)
    S.to_parquet(OUT / 'start_papers.parquet', index=False)
    # topic entropy per lab-window (size-matched: 8 papers, 200 draws) and the established benchmark: labs with start <= 2014, same school, same calendar window
    rng = np.random.default_rng(20261203)
    tpy = pd.DataFrame([dict(lab=l, paper_id=p, year=y, topic=tp.get(p, -1)) for l, v in labmem.items() for p, y in v if p in tp])

    def ent(topics, m=8, reps=200):
        t = np.asarray(topics)
        t = t[t >= 0]
        if len(t) < m:
            return np.nan
        e = []
        for _ in range(reps):
            c = np.bincount(rng.choice(t, m, replace=False), minlength=LR.N_TOPICS)
            q = c[c > 0] / m
            e.append(-(q * np.log(q)).sum())
        return float(np.mean(e))
    est = PI[(PI['start'] <= 2014)].index
    tpy_e = tpy[tpy['lab'].isin(set(est))]
    by_lab = {l: g for l, g in tpy_e.groupby('lab')}
    rows = []
    for lab, g in S.groupby('lab'):
        st = int(g['start'].iat[0])
        school = g['school'].iat[0]
        win = (st, min(st + 2, Y1))
        eb = [ent(by_lab[l][by_lab[l]['year'].between(*win)]['topic']) for l in est if l.split('::')[0] == school and l in by_lab]
        eb = [x for x in eb if not np.isnan(x)]
        rows.append(dict(lab=lab, school=school, start=st, n_win_papers=len(g), n_years_obs=win[1] - win[0] + 1, entropy=ent(g['topic']),
                         entropy_est=float(np.mean(eb)) if eb else np.nan, n_est_labs=len(eb), mover=bool(PI.at[lab, 'mover'])))
    pd.DataFrame(rows).to_parquet(OUT / 'start_labs.parquet', index=False)
    log(done='start', labs=len(rows), start_paper_rows=len(S))


# ------------------------------------------------------------------ fit
def fe_fit(d, y, xs, fe, cl, w=None):
    d = LR.within(d, [y] + xs, fe)
    return LR.ols_cluster(d, y, xs, cl, w)


def est(d, y, xs, fes, cl='pair', jk=None):
    """OLS of y on xs with FE columns `fes`, cluster `cl`; returns {x: dict(b, se, lo, hi, p)} plus n/clusters and, when jk names a column, grouped-jackknife intervals."""
    from scipy import stats
    d = d[d[y].notna()].copy()
    if len(d) < 40 or d[cl].nunique() < 5:
        return None
    res, n = fe_fit(d.copy(), y, xs, fes, cl)
    out = {x: dict(res[x]) for x in xs}
    out['_n'] = n; out['_clusters'] = int(d[cl].nunique()); out['_pairs'] = int(d['pair'].nunique()) if 'pair' in d else None
    if jk and d[jk].nunique() >= 5:
        groups = list(d[jk].unique())
        bs = {x: [] for x in xs}
        for g in groups:
            sub = d[d[jk] != g]
            try:
                r, _ = fe_fit(sub.copy(), y, xs, fes, cl)
            except Exception:
                continue
            for x in xs:
                bs[x].append(r[x]['b'])
        G = len(groups)
        for x in xs:
            b = np.array(bs[x])
            if len(b) < 5:
                continue
            se = float(np.sqrt((len(b) - 1) / len(b) * ((b - b.mean()) ** 2).sum()))
            t = stats.t.ppf(0.975, len(b) - 1)
            out[x]['jk_se'] = se; out[x]['jk_lo'] = out[x]['b'] - t * se; out[x]['jk_hi'] = out[x]['b'] + t * se; out[x]['jk_groups'] = G
    return out


def lineage_fits(D, tag):
    """All estimates of question 2 for one pair sample D (one row per child paper x pair)."""
    R = {}
    D = D.copy()
    D['post'] = (D['year'] >= 2023).astype(float)
    D['ai10'] = D['ai_share_main'] * 10
    D['gap_wording'] = D['sa_orig'] - D['sa_allai']
    pre_post = D[D['year'].between(2019, 2022) | D['year'].between(2023, 2025)]
    R['n'] = dict(rows=len(D), pairs=int(D['pair'].nunique()), children=int(D['child'].nunique()), parents=int(D['parent'].nunique()),
                  mean_sa_2019_22=float(D.loc[D['year'].between(2019, 2022), 'sa_orig'].mean()), mean_sa_2023_25=float(D.loc[D['year'] >= 2023, 'sa_orig'].mean()))
    for y in ('sa_orig', 'sa_allai', 'gap_wording'):
        R[f'post_{y}'] = est(pre_post, y, ['post'], ['pair'], 'pair', jk='parent')
        R[f'post_{y}_jk_child'] = est(pre_post, y, ['post'], ['pair'], 'pair', jk='child') if y == 'sa_orig' else None
    for b in (2019, 2020, 2021):
        s = D[D['year'].between(2017, 2022)].copy()
        s['brk'] = (s['year'] >= b).astype(float)
        R[f'placebo_break_{b}_sa_orig'] = est(s, 'sa_orig', ['brk'], ['pair'], 'pair')
    for nm, sub in (('post', D[D['year'] >= 2023]), ('pre', D[D['year'].between(2019, 2022)])):
        s = sub.dropna(subset=['ai10']).copy()
        yd = pd.get_dummies(s['year'], prefix='y', drop_first=True, dtype=float)
        s = pd.concat([s, yd], axis=1)
        for y in ('sa_orig', 'sa_allai'):
            R[f'dose_{nm}_{y}'] = est(s, y, ['ai10'] + list(yd.columns), ['pair'], 'pair', jk='parent' if nm == 'post' and y == 'sa_orig' else None)
    # high-AI children: post x (child's post mean AI share above the median of children)
    cm = D[D['year'] >= 2023].groupby('child')['ai_share_main'].mean()
    s = pre_post.copy()
    s['hiai'] = s['child'].map(cm > cm.median()).astype(float)
    s['post_x_hi'] = s['post'] * s['hiai']
    s = s[s['hiai'].notna()]
    R['post_by_child_ai_sa_orig'] = est(s, 'sa_orig', ['post', 'post_x_hi'], ['pair'], 'pair')
    # linear-trend-adjusted break: sa ~ calendar trend + post (pair FE), 2017-2025: is there a level shift beyond the drift of the early years
    t = D.copy()
    t['trend'] = t['year'] - 2017.0
    R['trend_break_sa_orig'] = est(t, 'sa_orig', ['trend', 'post'], ['pair'], 'pair', jk='parent')
    R['trend_break_sa_allai'] = est(t, 'sa_allai', ['trend', 'post'], ['pair'], 'pair')
    # difference-in-differences against the unrelated control parent (same child papers, a same-school parent lab that is not theirs)
    c = D.dropna(subset=['ctrl_sa_orig']).copy()
    if len(c) > 100:
        A = c.assign(ent=c['pair'] + '|real', y=c['sa_orig'], real=1.0)
        B = c.assign(ent=c['pair'] + '|ctrl', y=c['ctrl_sa_orig'], real=0.0)
        S = pd.concat([A, B], ignore_index=True)
        S['post_x_real'] = S['post'] * S['real']
        S['trend'] = S['year'] - 2017.0
        S['trend_x_real'] = S['trend'] * S['real']
        w = S[S['year'].between(2019, 2025)]
        R['did_vs_control_sa_orig'] = est(w, 'y', ['post', 'post_x_real'], ['ent'], 'pair', jk='parent')
        R['did_trend_vs_control_sa_orig'] = est(S, 'y', ['trend', 'trend_x_real', 'post', 'post_x_real'], ['ent'], 'pair')
        for b in (2019, 2020, 2021):
            s2 = S[S['year'].between(2017, 2022)].copy()
            s2['brk'] = (s2['year'] >= b).astype(float); s2['brk_x_real'] = s2['brk'] * s2['real']
            R[f'did_placebo_{b}'] = est(s2, 'y', ['brk', 'brk_x_real'], ['ent'], 'pair')
        R['n_control_rows'] = len(c)
    # dose against the unrelated control parent: is a high-AI paper further from every lab, or from its own parent in particular
    s = D[D['year'] >= 2023].dropna(subset=['ai10', 'ctrl_sa_orig']).copy()
    s['sa_minus_ctrl'] = s['sa_orig'] - s['ctrl_sa_orig']
    yd = pd.get_dummies(s['year'], prefix='y', drop_first=True, dtype=float)
    s = pd.concat([s, yd], axis=1)
    for y in ('ctrl_sa_orig', 'sa_minus_ctrl'):
        R[f'dose_post_{y}'] = est(s, y, ['ai10'] + list(yd.columns), ['pair'], 'pair')
    # dose on the wording gap itself
    s = D[D['year'] >= 2023].dropna(subset=['ai10', 'gap_wording']).copy()
    yd = pd.get_dummies(s['year'], prefix='y', drop_first=True, dtype=float)
    R['dose_post_gap_wording'] = est(pd.concat([s, yd], axis=1), 'gap_wording', ['ai10'] + list(yd.columns), ['pair'], 'pair')
    return R


def start_fits(S, labs, pairs):
    """Question 1: cohorts 2023-25 vs 2017-21 starts, first three PI years."""
    R = {}
    labs = labs.copy()
    labs['coh'] = np.where(labs['start'].between(2017, 2021), 'early', np.where(labs['start'].between(2023, 2025), 'late', None))
    labs = labs[labs['coh'].notna()]
    S = S.merge(labs[['lab', 'coh']], on='lab')
    S['late'] = (S['coh'] == 'late').astype(float)
    S['since_c'] = S['since']
    R['sample'] = dict(labs_early=int((labs['coh'] == 'early').sum()), labs_late=int((labs['coh'] == 'late').sum()),
                       labs_with_papers_early=int(S[S['coh'] == 'early']['lab'].nunique()), labs_with_papers_late=int(S[S['coh'] == 'late']['lab'].nunique()),
                       dated_start_pis=int(len(labs)))
    d = pd.concat([S, pd.get_dummies(S['since'], prefix='s', drop_first=True, dtype=float)], axis=1)
    sx = [c for c in d.columns if c.startswith('s_')]
    for v in ('orig', 'allai'):
        y = f'd_field_zy_{v}'
        R[f'dfield_{v}'] = est(d, y, ['late'] + sx, ['school'], 'lab', jk='school')
        R[f'dfield_{v}_topicfe'] = est(d, y, ['late'] + sx, ['school', 'topic'], 'lab')
        R[f'dfield_{v}_full3yr'] = est(d[d['start'] <= 2023], y, ['late'] + sx, ['school'], 'lab')
    R['dfield_orig_no_movers'] = est(d[~d['lab'].isin(set(labs.loc[labs['mover'], 'lab']))], 'd_field_zy_orig', ['late'] + sx, ['school'], 'lab')
    R['dfield_orig_start2023'] = est(d[d['start'].isin([2021, 2023])], 'd_field_zy_orig', ['late'] + sx, ['school'], 'lab')
    # AI share of the same papers (does the late cohort start with more AI writing?)
    R['ai_share'] = est(d, 'ai_share_main', ['late'] + sx, ['school'], 'lab')
    # entropy (lab level): relative to established labs of the school in the same calendar window
    e = labs.dropna(subset=['entropy']).copy()
    e['late'] = (e['coh'] == 'late').astype(float)
    e['ent_rel'] = e['entropy'] - e['entropy_est']
    e['cl'] = e['lab']
    R['entropy_n'] = dict(labs=len(e), early=int((e['coh'] == 'early').sum()), late=int((e['coh'] == 'late').sum()))
    R['entropy_raw'] = est(e, 'entropy', ['late'], ['school'], 'cl')
    R['entropy_rel_established'] = est(e.dropna(subset=['ent_rel']), 'ent_rel', ['late'], ['school'], 'cl')
    R['entropy_raw_full3yr'] = est(e[e['start'] <= 2023], 'entropy', ['late'], ['school'], 'cl')
    # distance to the parent lab for linked new PIs (sa in the first three PI years), against the unrelated control parent
    if pairs is not None and len(pairs):
        q = pairs[(pairs['since_start'] >= 0) & (pairs['since_start'] <= 2)].copy()
        q['coh'] = np.where(q['child_start'].between(2017, 2021), 'early', np.where(q['child_start'].between(2023, 2025), 'late', None))
        q = q[q['coh'].notna()]
        q['late'] = (q['coh'] == 'late').astype(float)
        q['school'] = q['school_child']
        yd = pd.get_dummies(q['since_start'], prefix='s', drop_first=True, dtype=float)
        q = pd.concat([q, yd], axis=1)
        R['parent_sample'] = dict(pairs_early=int(q[q['coh'] == 'early']['pair'].nunique()), pairs_late=int(q[q['coh'] == 'late']['pair'].nunique()),
                                  children_early=int(q[q['coh'] == 'early']['child'].nunique()), children_late=int(q[q['coh'] == 'late']['child'].nunique()))
        for y in ('sa_orig', 'sa_allai', 'ctrl_sa_orig'):
            R[f'parent_{y}'] = est(q, y, ['late'] + list(yd.columns), ['school'], 'pair', jk='parent')
        q['sa_minus_ctrl'] = q['sa_orig'] - q['ctrl_sa_orig']
        R['parent_sa_minus_control'] = est(q, 'sa_minus_ctrl', ['late'] + list(yd.columns), ['school'], 'pair', jk='parent')
        R['parent_means'] = {c: float(q.loc[q['coh'] == c, 'sa_orig'].mean()) for c in ('early', 'late')}
    return R


def cmd_fit(a):
    L = pd.read_parquet(OUT / 'links.parquet')
    D = pd.read_parquet(OUT / 'pairs.parquet')
    S = pd.read_parquet(OUT / 'start_papers.parquet')
    labs = pd.read_parquet(OUT / 'start_labs.parquet')
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), space=SPACE, links=L.groupby(['basis', 'kind']).size().rename('n').reset_index().to_dict('records'))
    res['links_by_school'] = L.groupby(['school_child', 'basis']).size().rename('n').reset_index().to_dict('records')
    res['links_by_parent_school'] = L.groupby(['school_parent', 'basis']).size().rename('n').reset_index().to_dict('records')
    res['pairs_with_papers'] = D.groupby(['basis', 'kind'])['pair'].nunique().rename('pairs').reset_index().to_dict('records')
    strong = D['basis'].isin(['paper', 'coauthor'])
    samples = {'strong_students_postdocs': D[strong], 'strong_students_only': D[strong & (D['kind'] == 'student')],
               'strong_postdocs_or_both': D[strong & (D['kind'] != 'student')], 'any_basis': D,
               'strong_established_children': D[strong & D['child'].isin(set(D.loc[D['year'].between(2017, 2018), 'child']))],
               'strong_no_movers': D[strong & ~D['mover_child'].astype(bool)], 'paper_basis_only': D[D['basis'] == 'paper']}
    res['lineage'] = {}
    for nm, s in samples.items():
        if len(s) > 200:
            res['lineage'][nm] = lineage_fits(s, nm)
            log(fit=nm, rows=len(s))
    res['start'] = {}
    L2 = pd.read_parquet(OUT / 'pis.parquet')[['lab', 'mover']]
    labs = labs.drop(columns=['mover'], errors='ignore').merge(L2, on='lab', how='left')
    labs['mover'] = labs['mover'].fillna(False).astype(bool)
    S = S.merge(labs[['lab', 'mover']], on='lab', how='left')
    res['start']['all_new_pis'] = start_fits(S, labs, D[strong])
    json.dump(res, open(OUT / 'succession.json', 'w'), indent=1, default=lambda o: None if (isinstance(o, float) and np.isnan(o)) else (o.item() if hasattr(o, 'item') else str(o)))
    log(done='fit')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['links', 'pairs', 'start', 'fit'])
    a = ap.parse_args()
    t0 = time.time()
    {'links': cmd_links, 'pairs': cmd_pairs, 'start': cmd_start, 'fit': cmd_fit}[a.cmd](a)
    log(secs=round(time.time() - t0))


if __name__ == '__main__':
    main()
