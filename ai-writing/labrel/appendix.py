"""Do appendices grow with the amount of AI in papers? (owner 2026-11-30: "appendices in papers (appendix growth) <- barriers to robustness")

Inputs: the e32 split of every full text (main body / appendix words, appendix found, detector flags on main and appendix passages), the e32 lab
memberships, and OpenAlex venue + subfield (oameta.parquet for the November list; the rest streamed from the same snapshot by meta_chunk).
Outcomes per paper: has_app (an appendix was found), app_share = appendix words / (main + appendix words), log_app_words (papers with an
appendix), log_main_words (for contrast). Exposure: ai_share_main (main-body passages flagged), per 10 points.
  meta_chunk I / meta_merge    venue (primary source id, name, type), topic, subfield, field, cited_by, fwci for lab papers oameta lacks -> OUT/meta40.parquet
  analyze                      trends by year and venue type; fits (paper-lab rows, weight 1/n_labs, SE clustered on lab):
                                 lab + year FE | + venue FE | + venue + subfield FE | placebo 2019-2022; dose bands -> OUT/appendix.json
Venue fixed effects matter: page limits (and so appendices) are venue rules, and AI use differs by venue.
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
import labrel as LR  # noqa: E402  (paths, within(), ols_cluster(), BANDS)

OUT = LR.OUT / 'appendix'
OAMETA = LR.E32 / 'oameta' / 'oameta.parquet'


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def cmd_meta_chunk(a):
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    (OUT / 'meta').mkdir(parents=True, exist_ok=True)
    dest = OUT / 'meta' / f'meta-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    lat = pd.read_parquet(LR.E32 / 'papers_latest.parquet', columns=['oa'])
    have = set(pd.read_parquet(OAMETA, columns=['k'])['k'])
    want = {int(x[1:]) for x in lat['oa'].dropna() if re.match(r'^W\d+$', x) and x not in have}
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
                    w = json.loads(line)
                    src = ((w.get('primary_location') or {}).get('source') or {})
                    pt = w.get('primary_topic') or {}
                    pr.append(dict(k=f'W{m.group(1)}', source_id=(src.get('id') or '').rsplit('/', 1)[-1] or None, venue=src.get('display_name'), venue_type=src.get('type'),
                                   subfield=(pt.get('subfield') or {}).get('display_name'), topic=pt.get('display_name'), topic_id=(pt.get('id') or '').rsplit('/', 1)[-1] or None,
                                   field=(pt.get('field') or {}).get('display_name'), cited_by=w.get('cited_by_count'), fwci=w.get('fwci')))
                break
            except Exception as e:  # noqa: BLE001  network or gzip error: the part restarts
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['k', 'source_id', 'venue', 'venue_type', 'subfield', 'topic', 'topic_id', 'field', 'cited_by', 'fwci']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, papers=len(rows), minutes=round((time.time() - t0) / 60, 1))


def cmd_meta_merge(a):
    old = pd.read_parquet(OAMETA, columns=['k', 'source_id', 'venue', 'venue_type', 'subfield', 'topic', 'topic_id', 'field', 'cited_by', 'fwci'])
    new = pd.concat([pd.read_parquet(f) for f in sorted((OUT / 'meta').glob('meta-*.parquet'))])
    m = pd.concat([old, new]).drop_duplicates('k')
    m.to_parquet(OUT / 'meta40.parquet', index=False)
    log(meta=len(m), from_oameta=len(old), streamed=len(new))


def frame():
    d = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'year', 'labs', 'usable', 'kind', 'main_words', 'appendix_words', 'appendix_found',
                                                                   'ai_share_main', 'n_app_scored', 'n_app_flagged'])
    d = d[d['usable'] & d['year'].between(LR.FIRST, LR.LAST) & d['ai_share_main'].notna()].copy()
    d['appendix_words'] = d['appendix_words'].fillna(0)
    d['has_app'] = (d['appendix_found'].fillna(0) > 0) & (d['appendix_words'] > 0)
    d['app_share'] = d['appendix_words'] / (d['main_words'] + d['appendix_words'])
    d['log_app_words'] = np.where(d['has_app'], np.log(d['appendix_words'].clip(lower=1)), np.nan)
    d['log_main_words'] = np.log(d['main_words'].clip(lower=1))
    d['ai_app'] = d['n_app_flagged'] / d['n_app_scored'].where(d['n_app_scored'] > 0)
    meta = pd.read_parquet(OUT / 'meta40.parquet') if (OUT / 'meta40.parquet').exists() else pd.read_parquet(OAMETA, columns=['k', 'source_id', 'venue', 'venue_type', 'subfield'])
    d = d.merge(meta[['k', 'source_id', 'venue', 'venue_type', 'subfield']], on='k', how='left')
    d['venue_type'] = d['venue_type'].fillna('unknown')
    d['labs'] = d['labs'].map(json.loads)
    lp = d.explode('labs').rename(columns={'labs': 'lab'}).dropna(subset=['lab'])
    lp['w'] = 1.0 / lp['k'].map(d.set_index('k')['labs'].map(len))
    return d, lp


def fit(lp, y, years, fe):
    x = lp[lp['year'].isin(years) & lp[y].notna()].copy()
    for f in fe:
        x = x[x[f].notna()]
    x['ai10'] = x['ai_share_main'] * 10
    yd = pd.get_dummies(x['year'], prefix='y', drop_first=True, dtype=float)
    x = pd.concat([x, yd], axis=1)
    xs = ['ai10'] + list(yd.columns)
    x[y] = x[y].astype(float)
    x = LR.within(x, [y] + xs, list(fe) if len(fe) > 1 else fe[0])
    res, n = LR.ols_cluster(x, y, xs, 'lab', 'w')
    return dict(ai_per_10pts=res['ai10'], n=n, labs=int(x['lab'].nunique()), fe=list(fe))


def cmd_analyze(a):
    d, lp = frame()
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    trend = d.groupby('year').agg(papers=('k', 'size'), has_app=('has_app', 'mean'), app_share=('app_share', 'mean'),
                                  app_words_median=('appendix_words', lambda s: float(s[s > 0].median())), main_words_median=('main_words', 'median')).reset_index()
    by_type = d.groupby(['year', 'venue_type']).agg(papers=('k', 'size'), has_app=('has_app', 'mean'), app_share=('app_share', 'mean')).reset_index()
    fits = {}
    for y in ('has_app', 'app_share', 'log_app_words', 'log_main_words'):
        fits[y] = dict(lab_year=fit(lp, y, post, ('lab',)), venue=fit(lp, y, post, ('lab', 'source_id')),
                       venue_subfield=fit(lp, y, post, ('lab', 'source_id', 'subfield')), placebo_2019_2022=fit(lp, y, plac, ('lab', 'source_id')))
        log(outcome=y, venue=fits[y]['venue']['ai_per_10pts'])
    p = d[d['year'] >= LR.POST_FIRST].copy()
    p['band'] = pd.cut(p['ai_share_main'], [b[0] for b in LR.BANDS] + [LR.BANDS[-1][1]], labels=[b[2] for b in LR.BANDS])
    bands = p.groupby('band', observed=True).agg(papers=('k', 'size'), has_app=('has_app', 'mean'), app_share=('app_share', 'mean'),
                                                 ai_in_appendix=('ai_app', 'mean'), ai_in_main=('ai_share_main', 'mean')).reset_index()
    bands['band'] = bands['band'].astype(str)
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), papers=int(len(d)), venue_coverage=float(d['source_id'].notna().mean()),
               trend=trend.round(5).to_dict('records'), by_venue_type=by_type.round(5).to_dict('records'), bands_post=bands.round(5).to_dict('records'), fits=fits)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'appendix.json').write_text(json.dumps(out, indent=1))
    log(wrote=str(OUT / 'appendix.json'), papers=len(d))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['meta_chunk', 'meta_merge', 'analyze'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
