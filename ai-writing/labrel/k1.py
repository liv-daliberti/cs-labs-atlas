"""K1 (owner notes 2026-11-30: "DiD for releases"): event study of AI share and lab-relative distance around model releases, with exposure = how
ML / language-heavy a lab's own 2016-2022 work was (share of its pre papers in OpenAlex's Artificial Intelligence + Computational Linguistics-like
subfields; tertiles). Paper-lab rows weighted 1/n_labs; lab and period fixed effects; SE cluster on lab.

  k1.py dates_chunk <i>   one OpenAlex snapshot chunk -> OUT/k1/dates/dates-<i>.parquet (work id, publication_date), no API
  k1.py dates_merge       -> OUT/k1/dates.parquet (paper key k -> publication date)
  k1.py run               yearly event study (2016-2025, reference 2022) and, with dates, half-year bins around ChatGPT (2022-11-30) and GPT-4
                          (2023-03-14) -> OUT/k1/k1.json

Event-study model: y = sum_t beta_t (period_t x high_exposure) + lab FE + period FE, for t != reference; beta_t traces how far high-exposure labs move
from low-exposure labs in each period. Outcomes: ai_share_main (points), z_lab and z_field_lab in the original-abstract space and citations.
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

OUT = LR.OUT / 'k1'
META = LR.OUT / 'appendix' / 'meta40.parquet'
EXPOSED_SUBFIELDS = ('Artificial Intelligence', 'Computer Vision and Pattern Recognition', 'Language and Linguistics', 'Linguistics and Language')
CHATGPT, GPT4 = pd.Timestamp('2022-11-30'), pd.Timestamp('2023-03-14')
SPACES = ['abs:specter2_proximity', 'cites']


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def cmd_dates_chunk(a):
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    d = OUT / 'dates'
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f'dates-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    lat = pd.read_parquet(LR.E32 / 'papers_latest.parquet', columns=['oa'])
    want = {int(x[1:]) for x in lat['oa'].dropna() if re.match(r'^W\d+$', x)}
    idrx = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
    dtrx = re.compile(rb'"publication_date":"(\d{4}-\d{2}-\d{2})"')
    rows, t0 = [], time.time()
    for url, size, _ in AF.chunks()[a.i]:
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = idrx.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    dm = dtrx.search(line)
                    pr.append((int(m.group(1)), dm.group(1).decode() if dm else None))
                break
            except Exception as e:  # noqa: BLE001  a network or gzip error restarts the part
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['w', 'date']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, papers=len(rows), minutes=round((time.time() - t0) / 60, 1))


def cmd_dates_merge(a):
    fs = sorted((OUT / 'dates').glob('dates-*.parquet'))
    t = pd.concat([pd.read_parquet(f) for f in fs]).dropna().drop_duplicates('w')
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'oa'])
    sc = sc[sc['oa'].fillna('').str.match(r'^W\d+$')]
    sc['w'] = sc['oa'].str[1:].astype('int64')
    t = sc.merge(t, on='w')[['k', 'date']]
    t.to_parquet(OUT / 'dates.parquet', index=False)
    log(chunks=len(fs), papers_with_date=len(t))


def exposure():
    """Lab -> share of its 2016-2022 papers in the exposed subfields (OpenAlex primary topic), and tertile (high = top third)."""
    m = pd.read_parquet(META, columns=['k', 'subfield'])
    df = LR.papers()[['k', 'year', 'labs']]
    pl = df.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'}).merge(m, on='k', how='left')
    pre = pl[(pl['year'] <= LR.PRE_LAST) & pl['subfield'].notna()]
    e = pre.groupby('lab')['subfield'].agg(lambda s: float(s.isin(EXPOSED_SUBFIELDS).mean())).rename('exposure')
    n = pre.groupby('lab').size()
    e = e[n.reindex(e.index) >= LR.MIN_PRE]
    hi = e >= e.quantile(2 / 3)
    lo = e <= e.quantile(1 / 3)
    return e, hi, lo


def event(d, y, period, ref, hi):
    """beta_t for period_t x high, with lab and period FE (alternating projections), weights w, SE on lab. d: rows of high and low labs only."""
    x = d[d[y].notna() & d[period].notna()].copy()
    x['high'] = x['lab'].map(hi).astype(float)
    periods = sorted(p for p in x[period].unique() if p != ref)
    cols = []
    for p in periods:
        c = f'h_{p}'
        x[c] = ((x[period] == p) & (x['high'] == 1)).astype(float)
        cols.append(c)
    x[y] = x[y].astype(float)
    x = LR.within(x, [y] + cols, ['lab', period])
    res, n = LR.ols_cluster(x, y, cols, 'lab', 'w')
    return dict(ref=str(ref), n=n, labs=int(x['lab'].nunique()), betas={c[2:]: dict(b=r['b'], lo=r['lo'], hi=r['hi']) for c, r in res.items()})


def did(d, y, period_post, hi):
    """Simple DiD: high x post (post = 2023-2025), lab + year FE."""
    x = d[d[y].notna()].copy()
    x['hp'] = ((x['lab'].map(hi) == True) & period_post(x)).astype(float)  # noqa: E712
    x[y] = x[y].astype(float)
    x = LR.within(x, [y, 'hp'], ['lab', 'year'])
    res, n = LR.ols_cluster(x, y, ['hp'], 'lab', 'w')
    return dict(b=res['hp']['b'], lo=res['hp']['lo'], hi=res['hp']['hi'], n=n)


def cmd_run(a):
    e, hi, lo = exposure()
    keep = set(hi[hi].index) | set(lo[lo].index)
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), exposed_subfields=list(EXPOSED_SUBFIELDS),
               labs=dict(high=int(hi.sum()), low=int(lo.sum()), cut_high=float(e.quantile(2 / 3)), cut_low=float(e.quantile(1 / 3))))
    dates = pd.read_parquet(OUT / 'dates.parquet') if (OUT / 'dates.parquet').exists() else None
    # outcome rows: AI share per paper-lab (all papers), and the distance measures per space
    df = LR.papers()[['k', 'year', 'labs', 'ai_share_main']]
    pl = df.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    pl['w'] = 1.0 / pl['k'].map(df.set_index('k')['labs'].map(len))
    pl['ai_pts'] = 100 * pl['ai_share_main']
    sets = {'ai_share': (pl, 'ai_pts')}
    for sp in SPACES:
        lp = pd.read_parquet(LR.OUT / f'measures_{LR.safe(sp)}.parquet', columns=['k', 'lab', 'year', 'w', 'z_lab', 'z_field_lab'])
        sets[f'{sp}|z_lab'] = (lp, 'z_lab'); sets[f'{sp}|z_field_lab'] = (lp, 'z_field_lab')
    res = {}
    for name, (d, y) in sets.items():
        d = d[d['lab'].isin(keep) & d['year'].between(LR.FIRST, LR.LAST)].copy()
        r = dict(yearly=event(d, y, 'year', LR.PRE_LAST, hi), did=did(d, y, lambda x: x['year'] >= LR.POST_FIRST, hi))
        if dates is not None:
            x = d.merge(dates, on='k', how='inner')
            t = pd.to_datetime(x['date'], errors='coerce')
            x = x[t.notna()]; t = t[t.notna()]
            x['half'] = t.dt.year.astype(str) + 'H' + np.where(t.dt.month <= 6, '1', '2')
            x = x[t.dt.year.between(2019, LR.LAST)]
            r['half_year'] = event(x, y, 'half', '2022H2', hi)
            r['dated_rows'] = int(len(x))
        res[name] = r
        log(outcome=name, did=round(r['did']['b'], 4), lo=round(r['did']['lo'], 4), hi=round(r['did']['hi'], 4))
    out['results'] = res
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'k1.json').write_text(json.dumps(out, indent=1, default=float))
    log(wrote=str(OUT / 'k1.json'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['dates_chunk', 'dates_merge', 'run'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
