"""AI inequality across venues (owner notes 2026-11-30: "number that are AI papers over the total number of papers... G over all venues in the field
... a measure of AI-inequality... the more ubiquitous AI is in a field, the higher G").

For each (OpenAlex subfield, year): the AI share of every venue with >= MIN_VENUE papers, then the Gini coefficient of those shares across venues
(unweighted, and weighted by papers), next to the subfield's overall AI share (its ubiquity). The question: does G rise with ubiquity, and over
time? Two corpora:
  field300   CS papers of the 300 GRAS universities (field-300 snapshot 2026-11-08), AI = abstract detector flag (p_v1 >= 1.246e-6, the study's
             operating point); venue = OpenAlex primary source, pulled for these works by src_chunk (the same snapshot stream, no API)
  labs40     the 40 schools' lab papers with a usable full text, AI = >= 25% of main-body passages flagged; venue from appendix.py meta40
  gini.py src_chunk I | src_merge | compute     -> OUT/gini/gini.json (per subfield-year rows, CS-wide by year, ubiquity fits, venue-bootstrap CIs)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'gini'
SNAP = LR.STUDY / 'snapshots' / 'field300-2026-11-08'
V1_THR = 1.2460367611311106e-06
MIN_VENUE, MIN_VENUES, B = 30, 5, 300


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def cmd_src_chunk(a):
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    (OUT / 'src').mkdir(parents=True, exist_ok=True)
    dest = OUT / 'src' / f'src-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    want = set(pd.read_parquet(SNAP / 'tables' / 'papers.parquet', columns=['work'])['work'].astype('int64').tolist())
    idrx = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
    rows, t0 = [], time.time()
    for url, size, _ in AF.chunks()[a.i]:
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = idrx.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    src = ((json.loads(line).get('primary_location') or {}).get('source') or {})
                    pr.append((int(m.group(1)), (src.get('id') or '').rsplit('/', 1)[-1] or None, src.get('type')))
                break
            except Exception as e:  # noqa: BLE001  network or gzip error: the part restarts
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['work', 'source_id', 'source_type']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, works=len(rows), minutes=round((time.time() - t0) / 60, 1))


def cmd_src_merge(a):
    s = pd.concat([pd.read_parquet(f) for f in sorted((OUT / 'src').glob('src-*.parquet'))]).drop_duplicates('work')
    s.to_parquet(OUT / 'field300_sources.parquet', index=False)
    log(works=len(s), with_source=int(s['source_id'].notna().sum()))


def gini(x, w=None):
    x = np.asarray(x, float)
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    if len(x) < 2 or (x * w).sum() == 0:
        return np.nan
    o = np.argsort(x); x, w = x[o], w[o]
    cw = np.cumsum(w); cxw = np.cumsum(x * w)
    # weighted Gini via the Lorenz curve (trapezoids)
    L = np.concatenate([[0], cxw / cxw[-1]]); P = np.concatenate([[0], cw / cw[-1]])
    return float(1 - np.sum((P[1:] - P[:-1]) * (L[1:] + L[:-1])))


def null_gini(sizes, p, rng, B=B):
    """Paper-weighted Gini the venues would show if every venue had the same AI rate p (binomial counts at the observed venue sizes): the
    inequality that sampling noise alone produces. Mean and SD over B draws."""
    n = np.asarray(sizes, int)
    g = [gini(rng.binomial(n, p) / n, n) for _ in range(B)]
    return float(np.nanmean(g)), float(np.nanstd(g))


def table(d, rng):
    """d: paper rows (subfield, year, source_id, ai bool). -> per subfield-year: venues, papers, ubiquity, G (unweighted, paper-weighted) + CIs."""
    rows = []
    for (sf, y), g in d.dropna(subset=['source_id', 'subfield']).groupby(['subfield', 'year']):
        v = g.groupby('source_id')['ai'].agg(['mean', 'size'])
        v = v[v['size'] >= MIN_VENUE]
        if len(v) < MIN_VENUES:
            continue
        G, Gw = gini(v['mean']), gini(v['mean'], v['size'])
        bt = []
        for _ in range(B):
            s = v.iloc[rng.integers(0, len(v), len(v))]
            bt.append(gini(s['mean'], s['size']))
        lo, hi = np.nanpercentile(bt, [2.5, 97.5])
        u = float((v['mean'] * v['size']).sum() / v['size'].sum())
        nm, ns = null_gini(v['size'], u, rng)
        rows.append(dict(subfield=sf, year=int(y), venues=int(len(v)), papers=int(v['size'].sum()), ubiquity=u,
                         gini=G, gini_w=Gw, gini_w_lo=float(lo), gini_w_hi=float(hi), null_gini_w=nm, null_sd=ns,
                         excess_gini=Gw - nm, excess_lo=float(lo) - nm, excess_hi=float(hi) - nm, z_vs_null=(Gw - nm) / ns if ns > 0 else None))
    return pd.DataFrame(rows)


def ubiquity_fit(t, years, y='gini_w'):
    """Across subfield-years: paper-weighted Gini (or its excess over the null) on ubiquity (per 10 points) with year fixed effects; SE on subfield."""
    x = t[t['year'].isin(years)].copy()
    if len(x) < 20:
        return None
    x['u10'] = x['ubiquity'] * 10
    yd = pd.get_dummies(x['year'], prefix='y', drop_first=True, dtype=float)
    x = pd.concat([x, yd], axis=1); x['c'] = 1.0; x['w'] = 1.0
    res, n = LR.ols_cluster(x, y, ['u10', 'c'] + list(yd.columns), 'subfield', 'w')
    return dict(gini_per_10pts_ubiquity=res['u10'], subfield_years=n, subfields=int(x['subfield'].nunique()))


def cmd_compute(a):
    rng = np.random.default_rng(20261130)
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), min_venue_papers=MIN_VENUE, min_venues=MIN_VENUES)
    # field300: abstract flag, OpenAlex source
    P = pd.read_parquet(SNAP / 'tables' / 'papers.parquet', columns=['work', 'year', 'subfield'])
    ab = pd.read_parquet(SNAP / 'ai' / 'abstract_scores.parquet', columns=['paper_id', 'p_v1'])
    ab['work'] = ab['paper_id'].str[1:].astype('int64')
    src = pd.read_parquet(OUT / 'field300_sources.parquet')
    d = P.merge(ab[['work', 'p_v1']], on='work').merge(src, on='work', how='left')
    d['ai'] = d['p_v1'] >= V1_THR
    d = d[d['year'].between(LR.FIRST, LR.LAST)]
    t = table(d, rng)
    cs = []
    for y, g in d.dropna(subset=['source_id']).groupby('year'):
        v = g.groupby('source_id')['ai'].agg(['mean', 'size']); v = v[v['size'] >= MIN_VENUE]
        u = float((v['mean'] * v['size']).sum() / v['size'].sum()); gw = gini(v['mean'], v['size']); nm, ns = null_gini(v['size'], u, rng)
        cs.append(dict(year=int(y), venues=int(len(v)), ubiquity=u, gini=gini(v['mean']), gini_w=gw, null_gini_w=nm, excess_gini=gw - nm, z_vs_null=(gw - nm) / ns if ns > 0 else None))
    out['field300'] = dict(rows=t.round(5).to_dict('records'), cs_by_year=cs, fit_post=ubiquity_fit(t, range(LR.POST_FIRST, LR.LAST + 1)),
                           fit_all=ubiquity_fit(t, range(LR.FIRST, LR.LAST + 1)), fit_post_excess=ubiquity_fit(t, range(LR.POST_FIRST, LR.LAST + 1), 'excess_gini'),
                           fit_all_excess=ubiquity_fit(t, range(LR.FIRST, LR.LAST + 1), 'excess_gini'), papers=int(len(d)), source_coverage=float(d['source_id'].notna().mean()))
    log(field300_rows=len(t), fit_post=out['field300']['fit_post'])
    # labs40: main-body heavy AI, meta40 venue + subfield
    meta = pd.read_parquet(LR.OUT / 'appendix' / 'meta40.parquet', columns=['k', 'source_id', 'subfield'])
    L = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'year', 'ai_share_main'])
    L = L[L['ai_share_main'].notna() & L['year'].between(LR.FIRST, LR.LAST)].merge(meta, on='k', how='left')
    L['ai'] = L['ai_share_main'] >= 0.25
    t2 = table(L, rng)
    out['labs40'] = dict(rows=t2.round(5).to_dict('records'), fit_post=ubiquity_fit(t2, range(LR.POST_FIRST, LR.LAST + 1)), papers=int(len(L)))
    log(labs40_rows=len(t2), fit_post=out['labs40']['fit_post'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'gini.json').write_text(json.dumps(out, indent=1, default=float))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['src_chunk', 'src_merge', 'compute'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
