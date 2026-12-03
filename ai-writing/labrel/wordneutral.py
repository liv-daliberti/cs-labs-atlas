"""X5: does the AI-share drift survive uniform wording?  Whole papers re-expressed as 14B summaries (one prompt, one style) on a lab-complete
sample, then E1/E2 (labrel.py logic) on the SAME papers in several representations.

  wordneutral.py sample            -> OUT/sample.json (labs, papers, strata) + OUT/ids-<shard>.json for summarize.py --ids (tag x5)
  wordneutral.py embed --model M   -> OUT/vec_<model>.npz (summary vectors; run on a GPU: wordneutral.slurm)
  wordneutral.py analyze           -> OUT/wordneutral.json
  wordneutral.py report            -> OUT/REPORT.md (numbers only; the prose is written by hand around it)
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
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'wordneutral'
E32 = LR.E32
SEED = 20261201
BUDGET = 5000          # papers (owner: about 5,000)
MAX_LAB = 70           # a lab with more eligible papers than this is skipped: "lab-complete" means all of its papers, so big labs cost too much
MIN_PRE, MIN_POST = 8, 4
SUMMARY_TAG = 'x5'
SUMMARIES = LR.STUDY / 'work' / 'summaries14b-20261123' / 'shards'


def log(**kw):
    LR.log(**kw)


# ------------------------------------------------------------------ sample
def eligible():
    """Papers 2016-2025 with a main body >= 1,000 words, a whole-paper vector in ft_specter2 and ft_qwen3_0p6b, an abstract vector (original and
    all-AI), a detector share. Same set in every representation, so the comparison is paired."""
    d = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['k', 'paper_id', 'year', 'title', 'labs', 'schools', 'main_words', 'ai_share_main',
                                                                 'has_emb', 'emb_row', 'shard'])
    d = d[d['year'].between(LR.FIRST, LR.LAST) & (d['main_words'] >= 1000) & d['has_emb'] & d['ai_share_main'].notna()]
    for f in ('ft_qwen3_0p6b', 'abs_specter2_base', 'abs_specter2_base__allai', 'abs_qwen3_0p6b', 'abs_qwen3_0p6b__allai'):
        ks = set(pd.read_parquet(LR.OUT / f'measures_{f}.parquet', columns=['k'])['k'])
        d = d[d['k'].isin(ks)]
    d['labs'] = d['labs'].map(json.loads)
    d['schools'] = d['schools'].map(json.loads)
    meta = pd.read_parquet(E32 / 'oameta' / 'oameta.parquet', columns=['k', 'subfield', 'field'])
    return d.merge(meta, on='k', how='left').reset_index(drop=True)


def cmd_sample(a):
    OUT.mkdir(parents=True, exist_ok=True)
    d = eligible()
    pl = d[['k', 'year', 'subfield', 'labs']].explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    pl['pre'] = pl['year'] <= LR.PRE_LAST
    g = pl.groupby('lab').agg(n=('k', 'size'), pre=('pre', 'sum'))
    g['post'] = g['n'] - g['pre']
    g['school'] = g.index.str.split('::').str[0]
    g['subfield'] = pl.dropna(subset=['subfield']).groupby('lab')['subfield'].agg(lambda s: s.value_counts().index[0])
    cand = g[(g['pre'] >= MIN_PRE) & (g['post'] >= MIN_POST) & (g['n'] <= MAX_LAB)].copy()
    log(eligible_papers=len(d), labs_all=len(g), labs_ok=int((g['pre'] >= MIN_PRE).sum()), labs_candidates=len(cand))
    rng = np.random.default_rng(SEED)
    cand['u'] = rng.random(len(cand))
    chosen, papers, sub_n = [], set(), {}
    labk = pl.groupby('lab')['k'].apply(set).to_dict()
    # round-robin over schools (fewest chosen labs first); inside a school the lab whose subfield is rarest in the sample so far (random ties)
    sch_n = {s: 0 for s in cand['school'].unique()}
    pool = {s: cand[cand['school'] == s] for s in sch_n}
    while True:
        order = sorted((s for s in pool if len(pool[s])), key=lambda s: (sch_n[s], rng.random()))
        picked = False
        for s in order:
            c = pool[s].copy()
            c['sf_n'] = c['subfield'].map(lambda x: sub_n.get(x, 0))
            # papers a lab would add; a lab that overshoots the budget is dropped from the pool
            c['add'] = [len(labk[l] - papers) for l in c.index]
            c = c[len(papers) + c['add'] <= BUDGET + 60]
            pool[s] = pool[s].loc[pool[s].index.isin(c.index)]
            if not len(c):
                continue
            lab = c.sort_values(['sf_n', 'u']).index[0]
            chosen.append(lab); papers |= labk[lab]; sub_n[c.loc[lab, 'subfield']] = sub_n.get(c.loc[lab, 'subfield'], 0) + 1
            sch_n[s] += 1; pool[s] = pool[s].drop(lab); picked = True
            break
        if not picked or len(papers) >= BUDGET:
            break
    labs = g.loc[chosen]
    # papers: every eligible paper of a chosen lab; its lab list is cut to the chosen labs (the sample-internal E2 excludes shared-lab papers)
    sel = d[d['k'].isin(papers)].copy()
    cs = set(chosen)
    sel['labs'] = sel['labs'].map(lambda L: [x for x in L if x in cs])
    sel = sel[sel['labs'].map(len) > 0]
    ids = sel.groupby('shard')['k'].apply(list).to_dict()
    for sh, ks in ids.items():
        (OUT / f'ids-{int(sh)}.json').write_text(json.dumps(sorted(ks)))
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), seed=SEED, budget=BUDGET, max_lab_papers=MAX_LAB, min_pre=MIN_PRE, min_post=MIN_POST,
               rule=f'labs with >= {MIN_PRE} pre (2016-22) and >= {MIN_POST} post (2023-25) eligible papers and <= {MAX_LAB} eligible papers; round-robin over schools, '
                    'inside a school the lab with the rarest modal OpenAlex subfield so far; all eligible papers of a chosen lab are taken; stop at the paper budget',
               eligibility='2016-2025, main body >= 1,000 words, ft_specter2 + ft_qwen3_0p6b whole-paper vector, abstract vectors (original and all-AI) for specter2_base and qwen3_0p6b, detector share',
               n_labs=len(chosen), n_papers=len(sel), n_pre=int((sel['year'] <= LR.PRE_LAST).sum()), n_post=int((sel['year'] > LR.PRE_LAST).sum()),
               by_school=labs.groupby('school').agg(labs=('n', 'size'), papers=('n', 'sum')).to_dict('index'),
               by_subfield=labs.groupby('subfield').agg(labs=('n', 'size'), papers=('n', 'sum')).sort_values('labs', ascending=False).to_dict('index'),
               labs={l: dict(school=r.school, subfield=r.subfield, eligible=int(r.n), pre=int(r.pre), post=int(r.post)) for l, r in labs.iterrows()},
               papers=sel[['k', 'paper_id', 'year', 'labs', 'shard', 'subfield']].to_dict('records'))
    (OUT / 'sample.json').write_text(json.dumps(out, default=int))
    log(labs=len(chosen), papers=len(sel), schools=labs['school'].nunique(), subfields=labs['subfield'].nunique(), shards=len(ids))


# ------------------------------------------------------------------ summaries and their vectors
def load_summaries():
    """{k: text} of the accepted x5 summaries (ok = 1; sentences the grounding stage deleted are already out)."""
    import sqlite3
    out = {}
    for f in sorted(SUMMARIES.glob(f'sum-*-{SUMMARY_TAG}*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True, timeout=600)
        out.update({k: t for k, t in db.execute("select k, text from s where ok = 1 and text != ''")})
    return out


def summary_status():
    import sqlite3
    rows = []
    for f in sorted(SUMMARIES.glob(f'sum-*-{SUMMARY_TAG}*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True, timeout=600)
        rows += list(db.execute('select k, ok, why, words, n_sent, n_flag1, n_deleted, seconds from s'))
    return pd.DataFrame(rows, columns=['k', 'ok', 'why', 'words', 'n_sent', 'n_flag1', 'n_deleted', 'seconds'])


def cmd_embed(a):
    """Summary vectors with the model's own full-text routine (embed.py: windows of `chunk` tokens, mean of the window vectors; one window for the 8k models)."""
    sys.path.insert(0, str(HERE.parent / 'embeddings'))
    import embed as EM
    texts = load_summaries()
    ks = sorted(texts)
    log(summaries=len(ks), model=a.model)
    emb = EM.Embedder(a.model)
    seqs, owner = [], []
    for i, k in enumerate(ks):
        s, _ = emb.encode_body(texts[k])
        seqs += s; owner += [i] * len(s)
    V, _ = emb.embed(seqs)
    owner = np.array(owner)
    M = np.vstack([V[owner == i].mean(0) for i in range(len(ks))]).astype(np.float32)
    np.savez(OUT / f'vec_{a.model}.npz', keys=np.array(ks), X=M, windows=np.bincount(owner, minlength=len(ks)), revision=emb.revision)
    log(wrote=a.model, shape=M.shape, windows=len(seqs))


# ------------------------------------------------------------------ analysis
N_TOPICS_SAMPLE = 20      # the corpus run uses 100 k-means topics; 5,000 papers get 20


def sample_frame():
    S = json.loads((OUT / 'sample.json').read_text())
    df = pd.DataFrame(S['papers'])
    base = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['k', 'title', 'schools', 'ai_share_main', 'emb_row', 'has_emb'])
    df = df.drop(columns=['subfield']).merge(base, on='k', how='left')
    df['llm'] = df['title'].fillna('').str.contains(LR.LLM_RX)
    df['schools'] = df['schools'].map(json.loads)
    return df, S


def space_vectors(name, df):
    """(row index into df, centred unit vectors) for one representation of the sample papers. sum:<model> = summary vectors."""
    if name.startswith('sum:'):
        Z = np.load(OUT / f'vec_{name[4:]}.npz', allow_pickle=True)
        pos = {k: i for i, k in enumerate(Z['keys'])}
        rows = df['k'].map(pos)
        m = rows.notna().to_numpy()
        V = np.asarray(Z['X'][rows[m].astype(int).to_numpy()], dtype=np.float32)
        V -= V.mean(0, keepdims=True)
        V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
        return np.nonzero(m)[0], V
    return LR.space(name, df)


def measures(df, idx, V):
    """labrel.cmd_measures on a given paper subset: E1/E2 measures per (paper, lab). Neighbours and centring are sample-internal."""
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    lp = LR.lab_distances(sub, V)
    from sklearn.cluster import MiniBatchKMeans
    sub['topic'] = MiniBatchKMeans(N_TOPICS_SAMPLE, random_state=SEED, batch_size=2048, n_init=3).fit_predict(V)
    d_field, nov = LR.field_and_novelty(sub, V)
    sub['d_field'] = d_field; sub['nov'] = nov
    lp = lp.merge(sub[['r', 'k', 'year', 'ai_share_main', 'd_field', 'nov', 'labs', 'topic', 'llm']], on='r')
    lp['w'] = 1.0 / lp['labs'].map(len)
    lp['z_lab'] = LR.standardise_within_lab(lp, 'd_lab', lp['pre'], LR.MIN_PRE)
    lp['rel'] = lp['d_field'] - lp['d_lab']
    lp['z_field_lab'] = LR.standardise_within_lab(lp, 'd_field', lp['pre'], LR.MIN_PRE)
    return lp.drop(columns=['labs'])


OUTCOMES = ('z_lab', 'z_field_lab', 'rel')
SPECS = {'post': dict(years=range(LR.POST_FIRST, LR.LAST + 1), fe=('lab',)),
         'post_topic_fe': dict(years=range(LR.POST_FIRST, LR.LAST + 1), fe=('lab', 'topic')),
         'placebo_2019_2022': dict(years=range(LR.NOV_FIRST, LR.PRE_LAST + 1), fe=('lab',))}


def design(lp, outcome, spec):
    """Rows for one fit: y, x = ai10 + year dummies, groups for the fixed effects, weights, lab index."""
    s = SPECS[spec]
    d = lp[lp['year'].isin(s['years']) & lp[outcome].notna() & lp['ai_share_main'].notna()].copy()
    d['ai10'] = d['ai_share_main'] * 10
    yd = pd.get_dummies(d['year'], prefix='y', drop_first=True, dtype=float)
    X = np.column_stack([d['ai10'].to_numpy(float), yd.to_numpy(float)])
    return dict(y=d[outcome].to_numpy(float), X=X, w=d['w'].to_numpy(float), lab=pd.factorize(d['lab'])[0], labs=d['lab'].to_numpy(),
                fe=[pd.factorize(d[g])[0] for g in s['fe']], keys=d['k'].to_numpy(), nlab=int(d['lab'].nunique()))


def wdemean(Z, groups, w, iters=40):
    """Weighted within-group demeaning of the columns of Z (one grouping, or alternating projections over several)."""
    Z = Z.copy()
    for _ in range(1 if len(groups) == 1 else iters):
        for g in groups:
            n = g.max() + 1
            den = np.bincount(g, w, n)
            for j in range(Z.shape[1]):
                Z[:, j] -= (np.bincount(g, w * Z[:, j], n) / np.maximum(den, 1e-12))[g]
    return Z


def beta_ai(D, mult=None):
    """Coefficient of ai10 (per +10 points) in the weighted fixed-effects regression; mult = per-lab multiplicity of a bootstrap draw."""
    w = D['w'] * (mult[D['lab']] if mult is not None else 1.0)
    keep = w > 0
    if not keep.all():
        D = dict(D, y=D['y'][keep], X=D['X'][keep], fe=[g[keep] for g in D['fe']])
        w = w[keep]
    Z = wdemean(np.column_stack([D['y'], D['X']]), D['fe'], w)
    y, X = Z[:, 0], Z[:, 1:]
    XtW = X.T * w
    return float(np.linalg.pinv(XtW @ X)[0] @ (XtW @ y))


def paired_boot(designs, B=1000, seed=SEED):
    """designs: {rep: design}. One lab-resampling draw (labs with multiplicity) is applied to every representation, so each draw gives a paired set of coefficients.
    -> {rep: array of B coefficients}. Draws on the labs of the first representation (all share the sample's labs)."""
    labs = sorted({l for D in designs.values() for l in D['labs']})
    pos = {l: i for i, l in enumerate(labs)}
    rng = np.random.default_rng(seed)
    cnt = rng.multinomial(len(labs), np.full(len(labs), 1.0 / len(labs)), size=B).astype(float)
    out = {r: np.full(B, np.nan) for r in designs}
    for r, D in designs.items():
        li = np.array([pos[l] for l in D['labs']])
        D = dict(D, lab=li)
        for b in range(B):
            out[r][b] = beta_ai(D, cnt[b])
    return out


EMB40 = '/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb'


def cmd_analyze(a):
    import os
    # the abstract vectors come from the 40-school store; paths.sh would otherwise leave CS_ATLAS_EMBEDDINGS on the old 9-school store (coordinator 2026-12-01)
    os.environ['CS_ATLAS_EMBEDDINGS'] = EMB40; os.environ['CS_ATLAS_AI_SCHOOLS'] = 'all'
    df, S = sample_frame()
    texts_ok = {p['k'] for p in S['papers']} if a.no_summaries else set(summary_status().query('ok == 1')['k'])
    df = df[df['k'].isin(texts_ok)].reset_index(drop=True)
    log(sample_papers=len(S['papers']), summaries_ok=len(texts_ok), paired_papers=len(df))
    reps = {'orig_ft_specter2': ('ft_specter2', 'sum:specter2_base'), 'orig_ft_qwen3_0p6b': ('ft:qwen3_0p6b', 'sum:qwen3_0p6b')}
    spaces = {'whole_specter2': 'ft_specter2', 'whole_qwen3': 'ft:qwen3_0p6b', 'summary_specter2': 'sum:specter2_base', 'summary_qwen3': 'sum:qwen3_0p6b',
              'abs_specter2': 'abs:specter2_base', 'abs_specter2_allai': 'abs:specter2_base__allai', 'abs_qwen3': 'abs:qwen3_0p6b', 'abs_qwen3_allai': 'abs:qwen3_0p6b__allai'}
    spaces = {k: v for k, v in spaces.items() if not v.startswith('sum:') or (OUT / f'vec_{v[4:]}.npz').exists()}
    # the paired set: papers present in every representation (so a vector missing anywhere drops the paper from all)
    cover = None
    raw = {}
    for name, sp in spaces.items():
        idx, V = space_vectors(sp, df)
        raw[name] = (idx, V)
        cover = set(df['k'].to_numpy()[idx]) if cover is None else cover & set(df['k'].to_numpy()[idx])
    df = df[df['k'].isin(cover)].reset_index(drop=True)
    # refit the lab lists to labs that still have >= 8 pre papers; the others stay in the neighbour pool
    assert len(df) >= 0.95 * len(S['papers']) or a.no_summaries is None, f'coverage collapsed: {len(df)} of {len(S["papers"])} (wrong embedding store?)'
    log(paired_after_coverage=len(df))
    lps = {}
    for name, sp in spaces.items():
        idx, V = space_vectors(sp, df)
        lps[name] = measures(df, idx, V)
        log(space=name, rows=len(lps[name]), labs=lps[name]['lab'].nunique())
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), papers=len(df), labs=int(lps[next(iter(lps))]['lab'].nunique()),
               spaces=spaces, fits={}, boot={}, ratios={})
    for name, lp in lps.items():
        f = {}
        for o in OUTCOMES:
            f[o] = {}
            for spec, s in SPECS.items():
                f[o][spec] = LR.dose_fit(lp, o, s['years'], fe=s['fe'])
        f['shift'] = {o: dict(pre=float(np.average(lp.loc[lp['pre'] & lp[o].notna(), o], weights=lp.loc[lp['pre'] & lp[o].notna(), 'w'])),
                              post=float(np.average(lp.loc[(lp['year'] >= LR.POST_FIRST) & lp[o].notna(), o], weights=lp.loc[(lp['year'] >= LR.POST_FIRST) & lp[o].notna(), 'w'])))
                      for o in OUTCOMES}
        res['fits'][name] = f
    # paired bootstrap over labs: coefficient per representation per draw; ratios summary/original and allai/original-abstract
    pairs = {'summary_specter2/whole_specter2': ('summary_specter2', 'whole_specter2'), 'summary_qwen3/whole_qwen3': ('summary_qwen3', 'whole_qwen3'),
             'abs_specter2_allai/abs_specter2': ('abs_specter2_allai', 'abs_specter2'), 'abs_qwen3_allai/abs_qwen3': ('abs_qwen3_allai', 'abs_qwen3'),
             'summary_specter2/abs_specter2_allai': ('summary_specter2', 'abs_specter2_allai')}
    B = a.boot
    for o in OUTCOMES:
        for spec in SPECS:
            designs = {n: design(lp, o, spec) for n, lp in lps.items()}
            bs = paired_boot(designs, B)
            res['boot'][f'{o}|{spec}'] = {n: dict(b=res['fits'][n][o][spec]['ai_per_10pts']['b'], boot_lo=float(np.nanpercentile(bs[n], 2.5)),
                                                    boot_hi=float(np.nanpercentile(bs[n], 97.5)), boot_mean=float(np.nanmean(bs[n])),
                                                    point_check=beta_ai(designs[n])) for n in designs}
            for pn, (num, den) in pairs.items():
                if num in bs and den in bs:
                    r = bs[num] / bs[den]
                    d = bs[num] - bs[den]
                    pt = res['fits'][num][o][spec]['ai_per_10pts']['b'] / res['fits'][den][o][spec]['ai_per_10pts']['b']
                    res['ratios'][f'{o}|{spec}|{pn}'] = dict(ratio=float(pt), lo=float(np.nanpercentile(r, 2.5)), hi=float(np.nanpercentile(r, 97.5)),
                                                             median=float(np.nanmedian(r)), diff=float(res['fits'][num][o][spec]['ai_per_10pts']['b'] - res['fits'][den][o][spec]['ai_per_10pts']['b']),
                                                             diff_lo=float(np.nanpercentile(d, 2.5)), diff_hi=float(np.nanpercentile(d, 97.5)),
                                                             share_draws_den_same_sign=float(np.mean(np.sign(bs[den]) == np.sign(res['fits'][den][o][spec]['ai_per_10pts']['b']))))
            log(boot=f'{o}|{spec}')
    (OUT / a.out_name).write_text(json.dumps(res, indent=1))
    log(wrote=str(OUT / a.out_name))


def cmd_report(a):
    """OUT/tables.md: the estimate and ratio tables from wordneutral.json (REPORT.md = hand-written text + these tables)."""
    r = json.loads((OUT / 'wordneutral.json').read_text())
    L = [f"Paired set: {r['papers']} papers, {r['labs']} labs.", '']
    names = {'whole_specter2': 'whole paper, SPECTER2', 'summary_specter2': 'summary, SPECTER2', 'whole_qwen3': 'whole paper, Qwen3-0.6B',
             'summary_qwen3': 'summary, Qwen3-0.6B', 'abs_specter2': 'abstract original, SPECTER2', 'abs_specter2_allai': 'abstract all-AI, SPECTER2',
             'abs_qwen3': 'abstract original, Qwen3-0.6B', 'abs_qwen3_allai': 'abstract all-AI, Qwen3-0.6B'}
    for o, t in (('z_lab', 'E1 own-lab drift (z_lab, per +10 pts AI share)'), ('rel', 'E2 closer to other labs (rel = d_field - d_lab, per +10 pts)'),
                 ('z_field_lab', 'E2 variant (z_field_lab, per +10 pts)')):
        for spec in SPECS:
            B = r['boot'][f'{o}|{spec}']
            L += [f'**{t}, {spec}**', '', '| representation | estimate | cluster 95% CI | lab-bootstrap 95% CI |', '|---|---|---|---|']
            for n in names:
                if n in B:
                    f = r['fits'][n][o][spec]['ai_per_10pts']
                    L.append(f"| {names[n]} | {f['b']:+.4f} | [{f['lo']:+.4f}, {f['hi']:+.4f}] | [{B[n]['boot_lo']:+.4f}, {B[n]['boot_hi']:+.4f}] |")
            L.append('')
    L += ['**Ratios (paired lab bootstrap, 95% interval)**', '', '| outcome | spec | pair | ratio | interval | difference [interval] |', '|---|---|---|---|---|---|']
    for k, v in r['ratios'].items():
        o, spec, pn = k.split('|')
        L.append(f"| {o} | {spec} | {pn} | {v['ratio']:.2f} | [{v['lo']:.2f}, {v['hi']:.2f}] | {v['diff']:+.4f} [{v['diff_lo']:+.4f}, {v['diff_hi']:+.4f}] |")
    (OUT / 'tables.md').write_text('\n'.join(L) + '\n')
    log(wrote=str(OUT / 'tables.md'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['sample', 'embed', 'analyze', 'report'])
    ap.add_argument('--model', default='specter2_base')
    ap.add_argument('--boot', type=int, default=1000)
    ap.add_argument('--no-summaries', action='store_true', help='dry run on the original spaces before any summary exists')
    ap.add_argument('--out-name', default='wordneutral.json')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
