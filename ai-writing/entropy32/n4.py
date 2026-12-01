"""N4 (owner notes 2026-11-30: "three panels: embedding space / clusters fitted on pre only, post only, everything - how much is an artefact
of the space"). Re-runs analyze.py's paper, lab and entropy-scale stages with the 50 topic clusters fitted on 2016-2022 papers only ('pre'),
2023-2025 only ('post', what analyze.py does), or every year ('all'). Nothing in the real work folder is touched: each fit runs in a shadow folder
work/entropy32-<id>/n4/<fit>/ that links every input of the real folder and has its own analysis/ and figures/.

  n4.py run --fit pre|post|all [--stages paper,lab,entropy_scale]   -> n4/<fit>/analysis/{paper,lab,entropy_scale}.json
  n4.py summary                                                      -> n4/summary.json (the three fits side by side)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as AN  # noqa: E402
import e32  # noqa: E402

FITS = {'pre': AN.PRE, 'post': AN.POST, 'all': (e32.FIRST, e32.LAST)}


def shadow(run_id, fit):
    real = e32.work_dir(run_id)
    d = real / 'n4' / fit
    for sub in ('analysis', 'figures'):
        (d / sub).mkdir(parents=True, exist_ok=True)
    for p in real.iterdir():
        if p.name in ('analysis', 'figures', 'n4', 'logs'):
            continue
        link = d / p.name
        if not link.exists():
            link.symlink_to(p)
    return d


def run(a):
    d = shadow(a.id, a.fit)
    lo, hi = FITS[a.fit]
    e32.work_dir = lambda run_id: d          # analyze.load and the stages read and write through this

    def clusters(w, df, X, metric):
        from sklearn.cluster import KMeans
        f = d / 'analysis' / f'clusters_{metric}.npz'
        fit = df.year.between(lo, hi).values
        tag = f'{a.fit}-{len(df)}-{int(fit.sum())}-{AN.K}-{AN.SEED}'
        if f.exists():
            z = np.load(f)
            if str(z['tag']) == tag:
                return z['labels'], z['centers']
        Z = AN.space(X[df.row.values], metric)
        km = KMeans(AN.K, n_init=3, random_state=AN.SEED).fit(Z[fit])
        lab = km.predict(Z)
        np.savez(f, labels=lab, centers=km.cluster_centers_, tag=tag, keys=df.k.values.astype(str))
        return lab, km.cluster_centers_
    AN.clusters = clusters
    for st in a.stages.split(','):
        print(json.dumps(dict(fit=a.fit, stage=st)), flush=True)
        try:
            getattr(AN, 'stage_' + st)(a)
        except Exception as e:  # noqa: BLE001  a figure helper failing must not lose the numbers already written
            if st == 'entropy_scale' and (d / 'analysis' / 'entropy_scale.json').exists():
                print(json.dumps(dict(figure_skipped=str(e)[:200])), flush=True)
            else:
                raise


def summary(a):
    real = e32.work_dir(a.id)
    out = {}
    for fit in FITS:
        A = real / 'n4' / fit / 'analysis'
        r = {}
        if (A / 'paper.json').exists():
            p = json.loads((A / 'paper.json').read_text())
            r['paper'] = {m: dict(b=v['slope_per_10pts_school_year_lab_fe'], ci=v['ci']) for m, v in p.items()}
        if (A / 'lab.json').exists():
            l_ = json.loads((A / 'lab.json').read_text())
            r['lab'] = {m: dict(b=v['slope_dh_per_10pts'], ci=v['boot_ci'], labs=v['labs']) for m, v in l_.items()}
        if (A / 'entropy_scale.json').exists():
            s = json.loads((A / 'entropy_scale.json').read_text())
            r['scale'] = {m: dict(eff_0=v['0%']['eff_topics'], eff_50=v['50%+']['eff_topics'], gap=v['_yardsticks']['gap_50plus_vs_0'],
                                  gap_in_school_sds=v['_yardsticks']['gap_in_school_sds']) for m, v in s.items()}
        out[fit] = r
    (real / 'n4' / 'summary.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def site(a):
    """n4/topic-space.json for the Distinct page's topic section: the same three results under topics fitted on 2016-2022, 2023-2025 (the published
    map) and all years. Effective topics = exp(entropy) of 1,000-paper draws (school x year re-weighted), paper topic rarity per 10 points of AI share
    (within labs and school-years), lab change in topic entropy per 10 points of lab AI share."""
    real = e32.work_dir(a.id)
    out = dict(schema=1, years=[e32.FIRST, e32.LAST], k=AN.K, fits={})
    for fit, (lo, hi) in FITS.items():
        A = real / 'n4' / fit / 'analysis'
        p = json.loads((A / 'paper.json').read_text()); l_ = json.loads((A / 'lab.json').read_text()); s = json.loads((A / 'entropy_scale.json').read_text())
        out['fits'][fit] = dict(years=[lo, hi], geometries={m: dict(
            eff_topics={b: s[m][b]['eff_topics'] for b in ('0%', '25–50%', '50%+')},
            gap_nats=s[m]['_yardsticks']['gap_50plus_vs_0'], gap_in_school_sds=s[m]['_yardsticks']['gap_in_school_sds'],
            paper=dict(b=p[m]['slope_per_10pts_school_year_lab_fe'], lo=p[m]['ci'][0], hi=p[m]['ci'][1], papers=p[m]['papers'], labs=p[m]['labs']),
            lab=dict(b=l_[m]['slope_dh_per_10pts'], lo=l_[m]['boot_ci'][0], hi=l_[m]['boot_ci'][1], labs=l_[m]['labs'])) for m in AN.METRICS})
    txt = json.dumps(out, separators=(',', ':'))
    (real / 'n4' / 'topic-space.json').write_text(txt)
    print(json.dumps(dict(wrote=str(real / 'n4' / 'topic-space.json'), bytes=len(txt))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'summary', 'site'])
    ap.add_argument('--fit', choices=list(FITS), default='post')
    ap.add_argument('--stages', default='paper,lab,entropy_scale')
    ap.add_argument('--id', default='20261123')
    a = ap.parse_args()
    {'run': run, 'summary': summary, 'site': site}[a.cmd](a)


if __name__ == '__main__':
    main()
