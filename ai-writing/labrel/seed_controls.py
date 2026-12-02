"""X4 follow-up: are the lab-level slopes on the change in AI share field speed? Re-fit displacement, dispersion and the AI-heavy direction contrast (cos_ai_rel)
on dAI (per +10 pts) with (a) the lab's own pre-period displacement (2018 -> 2020/21, seed.py placebo), (b) dominant-subfield fixed effects, (c) the K1
ML-exposure tertile, (d) all three; one common sample for every column. Standard errors cluster on school.
  seed_controls.py [--space S ...]  -> OUT/controls.json (also merged into seed.json by seed_controls.py merge)"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import k1 as K  # noqa: E402
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'seed'
SPACES = ['abs_specter2_proximity', 'abs_specter2_proximity__allai', 'ft_specter2', 'cites']


def dominant_subfield():
    m = pd.read_parquet(K.META, columns=['k', 'subfield'])
    df = LR.papers()[['k', 'year', 'labs']]
    pl = df.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'}).merge(m, on='k', how='left')
    pre = pl[(pl['year'] <= LR.PRE_LAST) & pl['subfield'].notna()]
    return pre.groupby('lab')['subfield'].agg(lambda s: s.value_counts().index[0])


def fit(d, y, extra, fe):
    d = d.copy()
    xs = ['dai10'] + extra
    if fe:
        for c in [y] + xs:
            d[c] = d[c] - d.groupby('sub')[c].transform('mean')
    else:
        d['const'] = 1.0
        xs = xs + ['const']
    res, n = LR.ols_cluster(d, y, xs, 'school')
    r = res['dai10']
    return dict(slope=r['b'], lo=r['lo'], hi=r['hi'], n=n)


def main(spaces):
    e, _, _ = K.exposure()
    tert = pd.qcut(e, 3, labels=['lo', 'mid', 'hi'])
    sub = dominant_subfield()
    out = {}
    for sp in spaces:
        a = pd.read_parquet(OUT / f'lab_{sp}_main_2022_to_2024_25.parquet')
        p = pd.read_parquet(OUT / f'lab_{sp}_placebo_2018_to_2020_21.parquet')[['lab', 'd2n']].rename(columns={'d2n': 'pre_d2n'})
        d = a.merge(p, on='lab')
        d['expo'] = d['lab'].map(tert)
        d['sub'] = d['lab'].map(sub)
        d = d.dropna(subset=['pre_d2n', 'expo', 'sub', 'dai10', 'd2n', 'ddispn']).copy()
        vc = d['sub'].value_counts()
        d['sub'] = d['sub'].where(d['sub'].map(vc) >= 8, 'other')
        d['expo_mid'] = (d['expo'] == 'mid').astype(float); d['expo_hi'] = (d['expo'] == 'hi').astype(float)
        specs = {'none': ([], False), 'a_pre_displacement': (['pre_d2n'], False), 'b_subfield_fe': ([], True), 'c_exposure_tertile': (['expo_mid', 'expo_hi'], False),
                 'd_all': (['pre_d2n', 'expo_mid', 'expo_hi'], True)}
        o = dict(labs=int(len(d)), subfields=int(d['sub'].nunique()), schools=int(d['school'].nunique()))
        for y in ('d2n', 'ddispn', 'cos_ai_rel'):
            dd = d.dropna(subset=[y])
            o[y] = {k: fit(dd, y, ex, fe) for k, (ex, fe) in specs.items()}
        dd = d.dropna(subset=['cos_ai_rel'])
        o['cos_ai_rel_mean_by_exposure'] = {str(k): dict(labs=int(len(g)), mean=float(g['cos_ai_rel'].mean())) for k, g in dd.groupby('expo', observed=True)}
        o['d2n_mean_by_exposure'] = {str(k): dict(labs=int(len(g)), mean=float(g['d2n'].mean()), dai_points=float(g['dai'].mean() * 100)) for k, g in d.groupby('expo', observed=True)}
        out[sp] = o
        print(sp, o['labs'], flush=True)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, default=float))
    s = json.load(open(OUT / 'seed.json'))
    s['lab_slope_controls'] = out
    (OUT / 'seed.json').write_text(json.dumps(s, default=float))
    return out


if __name__ == '__main__':
    main(SPACES)
