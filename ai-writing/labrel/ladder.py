"""The layer ladder: one measure, the same way, at every layer of a paper (owner 2026-12-01: make the citation and Wikipedia results part of the story).

A paper has layers, from surface to foundation: the WORDS of its abstract, the CONCEPTS it is tagged with (OpenAlex's Wikipedia-article concepts),
the METHODS and BENCHMARKS it names (paper features), and the works it CITES. The site's embedding spaces measure some of these with different
representations (dense text vectors, TF-IDF + SVD of sparse items), so their estimates are not on one scale. Here every layer is a set of items and
gets the same two measures, on the same paper-lab rows, with the same fits:

  own lab     mean Jaccard distance to the 5 most similar 2016-2022 papers of the paper's own lab (the paper itself left out)
  other labs  mean Jaccard distance to the 10 most similar same-year papers that share no lab with it
  both standardised within lab by the lab's 2016-2022 mean and spread (lab SDs; labs with >= 8 baseline papers in the layer), then
  y ~ AI share (per +10 points) + year dummies, lab FE (+ OpenAlex topic FE), weights 1/n_labs, SE clustered on lab; 2023-2025, and 2019-2022 as the check.

Items used by more than 5% of the layer's papers (all years) are dropped from every set (stop words, "deep learning", the most-cited works): they
carry little about who is close to whom, and one rule for all layers keeps the layers comparable. Layers: words (abstract content words), words of
the AI-rewritten abstract (same papers: how much of the words layer is wording), concepts (OpenAlex tags, level >= 2, score >= 0.3), methods,
benchmarks, references (OpenAlex referenced works, >= 5).

  ladder.py run     -> OUT/ladder.json   per layer: n, own-lab and other-lab fits (post, topic FE, no-LLM titles, placebo) + the same on the
                                         papers that have every layer (common sample)
  ladder.py pool    -> OUT/pool.json     the "narrower pool" check within topic: AI-heavy (>= 25%) vs unflagged reference pools of equal size AND
                                         equal OpenAlex-topic mix, per year; top-1% share and effective works per citation
  ladder.py novelty -> OUT/novelty.json  citation-novelty measures (citnovelty on the 40, cn_labrel40.py) on the labrel design
"""
import argparse
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import extras as X  # noqa: E402

OUT = LR.OUT / 'ladder'
TEXTS = LR.STUDY / 'work' / 'ai40-20261130' / 'emb'
K_OWN, K_OTHER, MAX_DF = 5, 10, 0.05
MIN_ITEMS = dict(words=10, words_rewritten=10, concepts=2, concepts_map=2, methods=2, benchmarks=1, references=5)
LAYERS = ['words', 'words_rewritten', 'concepts', 'concepts_map', 'methods', 'benchmarks', 'references']
CONCEPT_MAP = 'wiki3'      # concepts_map: our projection of the abstract onto the same concepts (top wiki2.K per paper), instructed Qwen3-Embedding-4B + CSLS
COMMON = ['words', 'concepts', 'methods', 'references']     # benchmarks are too sparse to require
POST, PLAC = X.POST, X.PLAC
WORD = re.compile(r'[a-z][a-z0-9\-]{2,}')
STOP = set('the and for with that this from are our its can which these their has have been was were not but also than into such using use used based '
           'via both each other more most over new two one may well how when what while where between under within through show shows shown'.split())


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


# ------------------------------------------------------------------ item sets per layer: {paper_id: frozenset}
def _words(db, table='abstracts'):
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    cols = [r[1] for r in con.execute(f'pragma table_info({table})')]
    col = 'abstract' if 'abstract' in cols else ('text' if 'text' in cols else None)
    if col is None:
        raise SystemExit(f'{db}: no abstract column in {cols}')
    out = {}
    for p, t in con.execute(f'select paper_id, {col} from {table}'):
        if t:
            out[p] = {w for w in WORD.findall(t.lower()) if w not in STOP}
    con.close()
    return out


def item_sets(only=None):
    import features as FE
    import wiki2 as W2
    s = {}
    want = set(only or LAYERS)
    if 'concepts_map' in want:
        m = pd.read_parquet(LR.OUT / CONCEPT_MAP / 'match.parquet', columns=['paper_id', 'cid', 'rank'])
        s['concepts_map'] = W2.concept_sets(m); log(layer='concepts_map', map=CONCEPT_MAP, papers=len(s['concepts_map']))
    if not want - {'concepts_map'}:
        return _filter(s)
    s['words'] = _words(TEXTS / 'texts.sqlite'); log(layer='words', papers=len(s['words']))
    s['words_rewritten'] = _words(TEXTS / 'allai' / 'texts_polish.sqlite'); log(layer='words_rewritten', papers=len(s['words_rewritten']))
    s['concepts'] = W2.tag_sets(); log(layer='concepts', papers=len(s['concepts']))
    db = sqlite3.connect(f'file:{FE.OUT / "features.sqlite"}?mode=ro', uri=True)
    s['methods'], s['benchmarks'] = {}, {}
    for p, j in db.execute('select paper_id, json from feats where ok = 1'):
        j = json.loads(j)
        s['methods'][p] = {FE.norm_name(x) for x in j.get('methods_models', []) if FE.norm_name(x)}
        s['benchmarks'][p] = {FE.norm_name(x) for x in j.get('benchmarks_datasets', []) if FE.norm_name(x)}
    log(layer='methods/benchmarks', papers=len(s['methods']))
    r = X.refs()
    k2p = LR.papers().set_index('k')['paper_id']
    s['references'] = {k2p[k]: set(v.tolist()) for k, v in zip(r['k'], r['refs']) if k in k2p.index}
    log(layer='references', papers=len(s['references']))
    return _filter(s)


def _filter(s):
    for name in [x for x in LAYERS if x in s]:          # the 5% rule, then the minimum set size
        sets = s[name]
        n = len(sets)
        cnt = {}
        for v in sets.values():
            for t in v:
                cnt[t] = cnt.get(t, 0) + 1
        drop = {t for t, c in cnt.items() if c > MAX_DF * n}
        s[name] = {p: frozenset(v - drop) for p, v in sets.items() if len(v - drop) >= MIN_ITEMS[name]}
        log(layer=name, kept=len(s[name]), dropped_common_items=len(drop), items=len(cnt))
    return s


# ------------------------------------------------------------------ the two measures
def _matrix(ids, sets):
    vocab, r, c = {}, [], []
    for i, p in enumerate(ids):
        for t in sets[p]:
            c.append(vocab.setdefault(t, len(vocab))); r.append(i)
    M = sp.csr_matrix((np.ones(len(r), np.float32), (r, c)), shape=(len(ids), max(len(vocab), 1)))
    return M, np.array([len(sets[p]) for p in ids], np.float32)


def own_lab(pl, sets):
    """{(paper_id, lab): mean Jaccard distance to the K_OWN most similar baseline (<= 2022) papers of the lab, itself excluded}."""
    out = {}
    for lab, g in pl[pl['paper_id'].isin(sets.keys())].groupby('lab'):
        ids = g['paper_id'].tolist()
        base = [i for i, (p, pre) in enumerate(zip(ids, g['pre'])) if pre]
        if len(base) < LR.MIN_PRE:
            continue
        M, size = _matrix(ids, sets)
        I = (M @ M[base].T).toarray()
        J = I / (size[:, None] + size[None, base] - I)
        for j, i in enumerate(base):
            J[i, j] = -1
        k = min(K_OWN, len(base) - 1)
        top = -np.sort(np.partition(-J, k - 1, axis=1)[:, :k], axis=1)
        for p, v in zip(ids, 1.0 - np.clip(top, 0, None).mean(1)):
            out[(p, lab)] = float(v)
    return out


def other_labs(pl, sets):
    """{paper_id: mean Jaccard distance to the K_OTHER most similar same-year papers sharing no lab} (deepdive.jaccard_field, k = 10, no cap: the 5% rule is applied already)."""
    import deepdive as DD
    sub = pl.drop_duplicates('paper_id')[['paper_id', 'year']].copy()
    sub['labs'] = sub['paper_id'].map(pl.groupby('paper_id')['lab'].apply(list))
    sub = sub[sub['paper_id'].isin(sets.keys())]
    return DD.jaccard_field(sets, sub, ks=(K_OTHER,), cap=10 ** 9)[K_OTHER]


def _layer(pl, s):
    """(fits for one layer's item sets, its standardised columns on the pl rows)."""
    own = own_lab(pl, s); oth = other_labs(pl, s)
    d = pl.copy()
    d['own'] = [own.get((p, l), np.nan) for p, l in zip(d['paper_id'], d['lab'])]
    d['oth'] = d['paper_id'].map(oth)
    d['z_own'] = LR.standardise_within_lab(d, 'own', d['pre'] & d['own'].notna(), LR.MIN_PRE)
    d['z_oth'] = LR.standardise_within_lab(d, 'oth', d['pre'] & d['oth'].notna(), LR.MIN_PRE)
    out = dict(papers=len(s), rows_post=int(d.loc[d['year'] >= LR.POST_FIRST, 'z_own'].notna().sum()),
               mean_items=float(np.mean([len(v) for v in s.values()])), own_lab=fits(d, 'z_own'), other_labs=fits(d, 'z_oth'))
    return out, d[['z_own', 'z_oth']]


def fits(d, y):
    return dict(post=X.fit(d, y, POST), topic_fe=X.fit(d, y, POST, fe=('lab', 'topic_id')),
                no_llm=X.fit(d[~d['llm'].astype(bool)], y, POST), placebo=X.fit(d, y, PLAC))


def cmd_run(a):
    OUT.mkdir(parents=True, exist_ok=True)
    pl = X.paper_labs()
    if a.only:      # add (or redo) these layers in the existing ladder.json; the common sample and the paired words stay as they are
        res = json.loads((OUT / 'ladder.json').read_text())
        sets = item_sets(a.only)
        for name in a.only:
            res['layers'][name] = _layer(pl, sets[name])[0]
            log(layer=name, own=X.b(res['layers'][name]['own_lab']['post']), other=X.b(res['layers'][name]['other_labs']['post']),
                other_topic=X.b(res['layers'][name]['other_labs']['topic_fe']), other_placebo=X.b(res['layers'][name]['other_labs']['placebo']))
        res.setdefault('added', []).append(dict(layers=a.only, at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        res['min_items'] = MIN_ITEMS; res['concept_map'] = CONCEPT_MAP
        (OUT / 'ladder.json').write_text(json.dumps(res, indent=1, default=float))
        log(wrote=str(OUT / 'ladder.json'), added=a.only); return
    sets = item_sets()
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), k_own=K_OWN, k_other=K_OTHER, max_df=MAX_DF, min_items=MIN_ITEMS, layers={})
    cols = {}
    for name in LAYERS:
        res['layers'][name], cols[name] = _layer(pl, sets[name])
        log(layer=name, own=X.b(res['layers'][name]['own_lab']['post']), other=X.b(res['layers'][name]['other_labs']['post']),
            other_topic=X.b(res['layers'][name]['other_labs']['topic_fe']), other_placebo=X.b(res['layers'][name]['other_labs']['placebo']))
    # common sample: paper-lab rows with every COMMON layer measured
    d = pl.copy()
    ok = np.ones(len(d), bool)
    for name in COMMON:
        ok &= cols[name]['z_own'].notna().to_numpy() & cols[name]['z_oth'].notna().to_numpy()
    res['common_sample'] = dict(layers=COMMON, rows=int(ok.sum()), papers=int(d.loc[ok, 'paper_id'].nunique()), fits={})
    for name in COMMON + ['words_rewritten', 'benchmarks']:
        dd = d[ok].copy()
        dd['z_own'] = cols[name]['z_own'][ok].to_numpy(); dd['z_oth'] = cols[name]['z_oth'][ok].to_numpy()
        res['common_sample']['fits'][name] = dict(own_lab=fits(dd, 'z_own'), other_labs=fits(dd, 'z_oth'))
        log(common=name, own=X.b(res['common_sample']['fits'][name]['own_lab']['post']), other=X.b(res['common_sample']['fits'][name]['other_labs']['post']))
    # wording control: original vs AI-rewritten words on the same paper-lab rows
    ok = (cols['words'].notna().all(axis=1) & cols['words_rewritten'].notna().all(axis=1)).to_numpy()
    res['words_paired'] = dict(rows=int(ok.sum()), fits={})
    for name in ('words', 'words_rewritten'):
        dd = d[ok].copy()
        dd['z_own'] = cols[name]['z_own'][ok].to_numpy(); dd['z_oth'] = cols[name]['z_oth'][ok].to_numpy()
        res['words_paired']['fits'][name] = dict(own_lab=fits(dd, 'z_own'), other_labs=fits(dd, 'z_oth'))
    (OUT / 'ladder.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=str(OUT / 'ladder.json'))


# ------------------------------------------------------------------ the narrower pool, within topic
def _conc(refk, ks):
    allr = np.concatenate([refk[k] for k in ks])
    _, c = np.unique(allr, return_counts=True)
    p = c / c.sum()
    cs = np.sort(c)[::-1]
    return float(np.exp(-(p * np.log(p)).sum()) / c.sum()), float(cs[:max(1, len(cs) // 100)].sum() / c.sum())


def _draw(g, refk, rng):
    """One pair of topic-matched pools and one pair of raw pools (same size) from a year's papers -> (n, topics, {(how, grp): (eff, top1)})."""
    cells = []
    for _, gt in g.groupby('topic_id'):
        h, z = gt.loc[gt['grp'] == 'heavy', 'k'].to_numpy(), gt.loc[gt['grp'] == 'zero', 'k'].to_numpy()
        m = min(len(h), len(z))
        if m >= 1:
            cells.append((h, z, m))
    n = sum(m for _, _, m in cells)
    H, Z = g.loc[g['grp'] == 'heavy', 'k'].to_numpy(), g.loc[g['grp'] == 'zero', 'k'].to_numpy()
    hk = np.concatenate([rng.choice(h, m, replace=False) for h, _, m in cells])
    zk = np.concatenate([rng.choice(z, m, replace=False) for _, z, m in cells])
    return n, len(cells), {('matched', 'heavy'): _conc(refk, hk), ('matched', 'zero'): _conc(refk, zk),
                           ('raw', 'heavy'): _conc(refk, rng.choice(H, n, replace=False)), ('raw', 'zero'): _conc(refk, rng.choice(Z, n, replace=False))}


def cmd_pool(a):
    """Per year: in every OpenAlex topic with both AI-heavy (>= 25%) and unflagged (0) papers, draw the same number m = min(n_heavy, n_zero) from
    each group; pool the draws across topics, so both pools have equal size and the same topic mix ('matched'). 'raw': pools of the same size
    drawn from the whole year, as C3 does, so the topic part shows. Levels: mean of D draws. Gaps (heavy - zero top-1% share) get a grouped
    jackknife over labs (G groups of the papers' first labs), and so does the topic part of the gap = 1 - matched gap / raw gap."""
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261201)
    r = X.refs()
    refk = {k: v for k, v in zip(r['k'], r['refs']) if len(v) >= 5}
    pp = X.paper_labs().drop_duplicates('k')[['k', 'lab', 'year', 'ai_share_main', 'topic_id']].dropna()
    pp = pp[pp['k'].isin(refk.keys())]
    pp['grp'] = np.where(pp['ai_share_main'] >= X.HEAVY, 'heavy', np.where(pp['ai_share_main'] == 0, 'zero', None))
    pp = pp.dropna(subset=['grp'])
    D, G, DJ, rows, gaps = 30, 20, 10, [], []
    for y, g in pp[pp['year'] >= LR.POST_FIRST].groupby('year'):
        g = g.reset_index(drop=True)
        res = {}
        for _ in range(D):
            n, nt, d = _draw(g, refk, rng)
            for key, v in d.items():
                res.setdefault(key, []).append(v)
        for (how, grp), v in res.items():
            v = np.array(v)
            rows.append(dict(year=int(y), how=how, group=grp, pool_papers=int(n), topics=nt,
                             eff_per_cite=float(v[:, 0].mean()), eff_lo=float(np.percentile(v[:, 0], 2.5)), eff_hi=float(np.percentile(v[:, 0], 97.5)),
                             top1_share=float(v[:, 1].mean()), top1_lo=float(np.percentile(v[:, 1], 2.5)), top1_hi=float(np.percentile(v[:, 1], 97.5))))
        lev = {k: float(np.mean([x[1] for x in v])) for k, v in res.items()}
        gm, gr = lev[('matched', 'heavy')] - lev[('matched', 'zero')], lev[('raw', 'heavy')] - lev[('raw', 'zero')]
        # grouped jackknife over labs: G random lab groups, each left out once (no paper is duplicated, unlike a bootstrap of pooled sets),
        # each replicate the mean of DJ draws; se = sqrt((G-1)/G * sum (theta_i - mean)^2); 95% interval = estimate +- 1.96 se
        labs = g['lab'].unique()
        grp_of = dict(zip(labs, rng.permutation(len(labs)) % G))
        gl = g['lab'].map(grp_of).to_numpy()
        jm, jr, jt = [], [], []
        for k in range(G):
            sub = g[gl != k]
            ds = [_draw(sub, refk, rng)[2] for _ in range(DJ)]
            m_ = np.mean([d[('matched', 'heavy')][1] - d[('matched', 'zero')][1] for d in ds])
            r_ = np.mean([d[('raw', 'heavy')][1] - d[('raw', 'zero')][1] for d in ds])
            jm.append(m_); jr.append(r_); jt.append(1 - m_ / r_ if r_ > 0 else np.nan)
        def ci(est_, v):
            v = np.asarray(v, float); se = float(np.sqrt((G - 1) / G * np.nansum((v - np.nanmean(v)) ** 2)))
            return [est_ - 1.96 * se, est_ + 1.96 * se]
        tp = 1 - gm / gr if gr > 0 else None
        gaps.append(dict(year=int(y), pool_papers=int(n), topics=nt, labs=int(len(labs)),
                         heavy_matched=lev[('matched', 'heavy')], zero_matched=lev[('matched', 'zero')], heavy_raw=lev[('raw', 'heavy')], zero_raw=lev[('raw', 'zero')],
                         gap_matched=gm, gap_matched_ci=ci(gm, jm), gap_raw=gr, gap_raw_ci=ci(gr, jr), topic_part=tp, topic_part_ci=ci(tp, jt) if tp is not None else None))
        log(year=int(y), gap_matched=round(gm, 4), ci=[round(x, 4) for x in gaps[-1]['gap_matched_ci']], gap_raw=round(gr, 4), raw_ci=[round(x, 4) for x in gaps[-1]['gap_raw_ci']],
            topic_part=tp and round(tp, 3), topic_ci=tp and [round(x, 3) for x in gaps[-1]['topic_part_ci']])
    (OUT / 'pool.json').write_text(json.dumps(dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), draws=D, jackknife_groups=G, jackknife_draws=DJ, heavy=X.HEAVY,
                                                   rows=rows, gaps=gaps), indent=1, default=float))
    log(wrote=str(OUT / 'pool.json'))


# ------------------------------------------------------------------ older citation measures on the 40
NOVELTY = {'rs_sub': 'Rao-Stirling diversity of cited subfields (higher = broader)', 'h_venue': 'entropy of cited venues, bits (higher = broader)',
           'h_sub': 'entropy of cited subfields, bits', 'z_med': 'Uzzi median z (higher = more conventional venue pairs)',
           'z_p10': 'Uzzi 10th-percentile z (lower = more atypical pairs)', 'cd1': 'disruption CD1 (higher = more disruptive)', 'ref_age_med': 'median reference age, years'}


def cmd_novelty(a):
    pm = pd.read_parquet(LR.OUT / 'citnovelty40' / 'results' / 'paper_measures.parquet')
    pl = X.paper_labs().merge(pm.drop(columns=['year', 'home_school'], errors='ignore'), on='paper_id', how='left')
    pl['log_refs'] = np.log1p(pl['n_refs'].fillna(0))
    res = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), coverage={}, measures={})
    for y, g in pl.drop_duplicates('paper_id').groupby('year'):
        res['coverage'][int(y)] = {m: float(g[m].notna().mean()) for m in NOVELTY}
    for m, label in NOVELTY.items():
        sd = pl.loc[pl['pre'], m].std()
        pl[m + '_sd'] = pl[m] / sd         # in SDs of the 2016-2022 spread, so the measures compare
        res['measures'][m] = dict(label=label, pre_sd=float(sd), post=X.fit(pl, m + '_sd', POST), refs_control=X.fit(pl, m + '_sd', POST, extra=('log_refs',)),
                                  topic_fe=X.fit(pl, m + '_sd', POST, fe=('lab', 'topic_id')), placebo=X.fit(pl, m + '_sd', PLAC))
        log(measure=m, post=X.b(res['measures'][m]['post']), topic=X.b(res['measures'][m]['topic_fe']), placebo=X.b(res['measures'][m]['placebo']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'novelty.json').write_text(json.dumps(res, indent=1, default=float))
    log(wrote=str(OUT / 'novelty.json'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'pool', 'novelty'])
    ap.add_argument('--only', nargs='+', choices=LAYERS, help='run: add these layers to the existing ladder.json')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
