"""The "How much AI" page's histograms for every school with stored copies (owner 2026-11-30: "all 40 schools", every newly
downloaded paper, and cutoff stops at 1% then every 5%).

Source: the uniform detector-v3 build over every school store (ai-writing/entropy32/e32.py; base run plus every delta round,
merged by `e32.py paper` into WORK/papers_scored.parquet). It is the same detector, operating point (0.3% passage false-alarm rate on
z), abstain rule (passages under 100 words or heading-heavy) and main-body split as the 11-06 v3 container dose_site.py reads; on the
1,691 papers the two builds share, ai_share_main agrees at r = 0.99995. This script writes the same ai_hist.json schema dose_site.py
writes, as ai_hist_schools.json (the site's ai-math.js reads it unchanged; ai_hist.json stays the nine-school file the AI-words page and the two-lenses panel are cross-checked against), plus meta.schools (id and display name, page order) and the denser band cutoffs.

  dose_site40.py [--e32 WORK] [--out DIR] [--prev site/atlas/data/ai/ai_hist.json]

Per school (a paper counts at every school it belongs to; "all" counts it once) and year 2016-2025:
  hist / sum     101-bin histogram of ai_share_main over usable full-text papers (main body >= 1,000 words, >= 1 scored passage)
  band           95% lab-cluster bootstrap (300 draws, one set of draws for every cutoff, so a band moves smoothly with t) of the share
                 >= t at t in CI_T = 1, 5, 10, ..., 100; cells under 20 full-text papers get none
  hist_out_of_sample (2016-2021)  the same histogram without the detector-v3 training papers: the false-positive floor population
  abstract_only  papers with no usable full text but an abstract score (v1 abstract detector, flag p >= 1.246e-6, the 1% rule), as (n, flagged)
  passages_scored / passages_abstained / abstained_share
Abstract scores: the sealed 2026-11-08 study table (12 schools), else the field-300 snapshot's abstract table, else the fill of every
remaining lab paper (entropy32/absfill.py, same detector and rules; by OpenAlex id). Papers with none (no OpenAlex abstract of >= 50
English words) are in `papers` but in no share; meta.coverage counts them.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import atlas_paths as P  # noqa: E402

NB = 101
FIRST, LAST = 2016, 2025
FLOOR_LAST = 2021
CI_T = [1] + list(range(5, 101, 5))
MIN_BAND = 20
B = 300
V1_THRESHOLD = 1.2460367611311106e-06        # dcommon.V1_THRESHOLD: 1% of validation human abstracts
STUDY = Path(P.HOMOGENIZATION_STUDY)
E32 = STUDY / 'work' / 'entropy32-20261123'
SNAP_V3 = STUDY / 'snapshots' / '2026-11-08' / 'ai'
SNAP_F300 = STUDY / 'snapshots' / 'field300-2026-11-08' / 'ai' / 'abstract_scores.parquet'

# Page order: the original nine first (as before), then the rest alphabetically by display name.
NAMES = {
    'princeton': 'Princeton', 'cmu': 'Carnegie Mellon', 'epfl': 'EPFL', 'mit': 'MIT', 'berkeley': 'UC Berkeley', 'stanford': 'Stanford',
    'michigan': 'Michigan', 'uchicago': 'UChicago', 'gatech': 'Georgia Tech',
    'cambridge': 'Cambridge', 'cornell': 'Cornell', 'cuhk': 'CUHK', 'ethz': 'ETH Zurich', 'harvard': 'Harvard', 'hit': 'Harbin Inst. of Technology',
    'hkust': 'HKUST', 'jhu': 'Johns Hopkins', 'kaist': 'KAIST', 'northeastern': 'Northeastern', 'ntu': 'NTU Singapore', 'nus': 'NUS', 'nyu': 'NYU',
    'oxford': 'Oxford', 'pku': 'Peking University', 'purdue': 'Purdue', 'seu': 'Southeast University', 'sjtu': 'Shanghai Jiao Tong', 'toronto': 'Toronto',
    'tsinghua': 'Tsinghua', 'ucsd': 'UC San Diego', 'uestc': 'UESTC', 'uiuc': 'UIUC', 'umd': 'Maryland', 'ustc': 'USTC', 'utaustin': 'UT Austin',
    'uwashington': 'U. Washington', 'vt': 'Virginia Tech', 'washu': 'WashU', 'whu': 'Wuhan University', 'zju': 'Zhejiang University',
}
FIRST9 = ['princeton', 'cmu', 'epfl', 'mit', 'berkeley', 'stanford', 'michigan', 'uchicago', 'gatech']


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def dose_bin(x):
    x = np.asarray(x, float)
    return np.minimum(np.floor(100 * x + 1e-9), 100).astype(int)


def hist(d):
    d = np.asarray(d, float)
    b = dose_bin(d)
    return np.bincount(b, minlength=NB), np.bincount(b, weights=d, minlength=NB)


def bands(bins, labs, seed):
    """{t: [lo, hi]} for every t in CI_T: lab-cluster bootstrap of share(bin >= t), the same draws for every t."""
    if len(bins) < MIN_BAND:
        return {}
    codes, _ = pd.factorize(labs)
    nl = codes.max() + 1
    den = np.bincount(codes, minlength=nl).astype(float)
    num = np.stack([np.bincount(codes, weights=(bins >= t).astype(float), minlength=nl) for t in CI_T], axis=1)   # labs x cutoffs
    if nl < 2:
        return {}
    w = np.random.default_rng(seed).multinomial(nl, np.full(nl, 1.0 / nl), size=B).astype(float)                  # draws x labs
    est = (w @ num) / np.maximum(w @ den, 1e-12)[:, None]
    lo, hi = np.percentile(est, [2.5, 97.5], axis=0)
    return {str(t): [round(float(a), 5), round(float(b), 5)] for t, a, b in zip(CI_T, lo, hi)}


def load(e32):
    df = pd.read_parquet(e32 / 'papers_scored.parquet', columns=['k', 'paper_id', 'oa', 'year', 'home_school', 'schools', 'labs', 'path', 'usable',
                                                                 'ai_share_main', 'n_main_scored', 'n_main_abstained'])
    df = df[df['year'].between(FIRST, LAST)].copy()
    df['schools'] = df['schools'].map(json.loads)
    df['lab0'] = df['labs'].map(lambda s: (json.loads(s) or [None])[0]).fillna('none')
    df['ft'] = df['ai_share_main'].notna()
    # detector-v3 training papers (2016-2021 only) and the 12-school abstract scores: the sealed study table, by paper id then OpenAlex id
    v3 = pd.read_parquet(SNAP_V3 / 'papers_v3.parquet', columns=['paper_id', 'trained_on_v3', 'p_ai_abstract', 'flag_abstract'])
    ids = pd.read_parquet(SNAP_V3 / 'paper_ai_v3.parquet', columns=['paper_id', 'oa_id']).dropna().drop_duplicates('paper_id')
    v3 = v3.merge(ids, on='paper_id', how='left')
    by_pid = v3.drop_duplicates('paper_id').set_index('paper_id')
    by_oa = v3.dropna(subset=['oa_id']).drop_duplicates('oa_id').set_index('oa_id')
    tr = df['paper_id'].map(by_pid['trained_on_v3'])
    tr = tr.where(tr.notna(), df['oa'].map(by_oa['trained_on_v3']))
    df['trained'] = tr.fillna(False).astype(bool) & df['year'].le(FLOOR_LAST)
    fa = df['paper_id'].map(by_pid['flag_abstract'])
    fa = fa.where(fa.notna(), df['oa'].map(by_oa['flag_abstract']))
    for src in (SNAP_F300, e32 / 'absfill' / 'abstract_scores.parquet'):     # field-300 snapshot, then the fill of every remaining lab paper (absfill.py)
        if not src.exists():
            log(abstract_source_missing=str(src))
            continue
        f3 = pd.read_parquet(src, columns=['paper_id', 'p_v1']).drop_duplicates('paper_id').set_index('paper_id')['p_v1']
        p = df['oa'].map(f3)
        fa = fa.where(fa.notna(), (p >= V1_THRESHOLD).where(p.notna()))
    df['flag_abstract'] = fa
    log(papers=len(df), full_text=int(df.ft.sum()), trained=int(df.trained.sum()), abstract_scored=int(df.flag_abstract.notna().sum()),
        abstract_only=int((~df.ft & df.flag_abstract.notna()).sum()))
    return df


def cells(g, seed):
    years = {}
    for y in range(FIRST, LAST + 1):
        c = g[g['year'] == y]
        if c.empty:
            continue
        ft = c[c['ft']]
        ab = c[~c['ft'] & c['flag_abstract'].notna()]
        h, s = hist(ft['ai_share_main'])
        sc, na = int(ft['n_main_scored'].sum()), int(ft['n_main_abstained'].fillna(0).sum())
        cell = dict(n_ft=int(len(ft)), hist=h.tolist(), sum=[round(float(v), 4) for v in s],
                    abstract_only=dict(n=int(len(ab)), flagged=int(ab['flag_abstract'].astype(bool).sum())), papers=int(len(c)),
                    passages_scored=sc, passages_abstained=na, abstained_share=round(na / (sc + na), 5) if sc + na else None)
        if y <= FLOOR_LAST:
            h2, s2 = hist(ft.loc[~ft['trained'], 'ai_share_main'])
            cell['hist_out_of_sample'] = h2.tolist()
            cell['sum_out_of_sample'] = [round(float(v), 4) for v in s2]
        cell['band'] = bands(dose_bin(ft['ai_share_main']), ft['lab0'].to_numpy(), seed + y)
        years[str(y)] = cell
    return years


def run(a):
    e32 = Path(a.e32)
    df = load(e32)
    present = sorted({s for ss in df['schools'] for s in ss})
    unknown = sorted(set(present) - set(NAMES))
    if unknown:
        raise SystemExit(f'no display name for {unknown}: add them to NAMES')
    order = [s for s in FIRST9 if s in present] + sorted((s for s in present if s not in FIRST9), key=lambda s: NAMES[s].lower())
    ex = df.explode('schools').rename(columns={'schools': 'school'})
    series = {'all': cells(df, 0)}
    for i, s in enumerate(order):
        series[s] = cells(ex[ex['school'] == s], 1000 * (i + 1))
        n = sum(c['n_ft'] for c in series[s].values())
        log(school=s, full_text=n, post_ft=sum(c['n_ft'] for y, c in series[s].items() if int(y) >= 2023))
    prev = json.loads(Path(a.prev).read_text())['meta'] if a.prev and Path(a.prev).exists() else {}
    run_json = json.loads((e32 / 'RUN.json').read_text())
    meta = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), bins=NB,
                bin_rule='bin = floor(100*dose + 1e-9), bin 100 = exactly 1.0; AI at cutoff t percent <=> bin >= t', last_year=LAST,
                global_threshold=prev.get('global_threshold'), recalibrated_groups={}, ci_cutoffs=CI_T,
                ci_method=f'bootstrap over labs ({B} draws, 95% percentile; the same draws at every cutoff) of the share >= t among full-text papers; '
                          'with abstract-only papers included use Wilson from counts',
                default_cutoff=25, cutoff_stops=CI_T, ticks=[t for t in CI_T if t not in (1, 100)],
                schools=[dict(id=s, name=NAMES[s]) for s in order],
                source=dict(build='ai-writing/entropy32 (detector v3, uniform over every school store)', run=str(e32.name),
                            rounds=[run_json['id']] + sorted(p.name.replace('entropy32-', '') for p in e32.parent.glob(e32.name + '-d*')),
                            papers=int(len(df)), full_text=int(df.ft.sum())))
    def cov(g):
        ab = ~g['ft'] & g['flag_abstract'].notna()
        return dict(papers=int(len(g)), full_text=int(g['ft'].sum()), abstract_only=int(ab.sum()), uncounted=int((~g['ft'] & ~ab).sum()))
    meta['coverage'] = dict(all=cov(df), **{s: cov(ex[ex['school'] == s]) for s in order})
    log(coverage_all=meta['coverage']['all'])
    if 'detector' in prev:
        meta['detector'] = prev['detector']
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(dict(meta=meta, series=series), separators=(',', ':'))
    (out / 'ai_hist_schools.json').write_text(raw)
    log(wrote=str(out / 'ai_hist_schools.json'), bytes=len(raw), schools=len(order))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--e32', default=str(E32))
    ap.add_argument('--out', required=True)
    ap.add_argument('--prev', default=str(Path(P.CODE).parent / 'site' / 'atlas' / 'data' / 'ai' / 'ai_hist.json'),
                    help='the published ai_hist.json: its detector block and global threshold carry over (same detector)')
    run(ap.parse_args())
