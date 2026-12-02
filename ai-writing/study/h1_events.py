"""H1 event comparison and figures from series/<variant>.npz (CPU, seconds).

Event = change over the 3 years after the shock year, relative to the pre-window linear trend:
  delta = (m[s+3] - m[s]) - 3 * slope(pre window),   z = sign * delta / SD,   SD = pooled SD of year-to-year changes inside the two pre windows (2005-2011, 2016-2021),
  fixed from the point estimate. sign makes a positive z mean narrowing (more similar / more concentrated). DL event: s = 2012, pre 2005-2011. LLM event: s = 2022, pre 2016-2021.
Intervals: percentile over the institution-cluster bootstrap replicates (same replicate in both events; the difference LLM - DL is taken per replicate).
Outputs: h1.json, figures/*.png, tables.txt in work/h1-dlwave-20261201/.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
F300 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/field300-2026-11-08')
MEAS = [  # name, label, sign (+1: an increase is narrowing), group
    ('ent_sub', 'Subfield entropy', -1, 'topic'), ('hhi_sub', 'Subfield HHI', 1, 'topic'), ('ent_top', 'Topic entropy', -1, 'topic'), ('hhi_top', 'Topic HHI', 1, 'topic'),
    ('jsd_sub', 'Institution JSD (subfield)', -1, 'topic'), ('jsd_top', 'Institution JSD (topic)', -1, 'topic'),
    ('e2_k10', 'E2: distance to 10 nearest other-institution papers', -1, 'meaning'), ('e2_k1', 'E2 (nearest 1)', -1, 'meaning'), ('e2_k5', 'E2 (nearest 5)', -1, 'meaning'),
    ('e2_k20', 'E2 (nearest 20)', -1, 'meaning'), ('disp', 'Mean pairwise distance', -1, 'meaning'), ('vendi', 'Vendi score', -1, 'meaning'),
    ('ref_overlap', 'Reference overlap between institutions', 1, 'refs'), ('top1_share', 'Top-1% cited-work share', 1, 'refs'), ('ref_age_med', 'Median reference age (descriptive)', -1, 'refs'),
    ('share_dl', 'Share deep-learning papers', 1, 'method'), ('share_llm', 'Share LLM papers', 1, 'method'),
]
EV = dict(DL=dict(s=2012, h=3, pre=list(range(2005, 2012))), LLM=dict(s=2022, h=3, pre=list(range(2016, 2022))),
          DL_ext=dict(s=2012, h=6, pre=list(range(2005, 2012))), DL_late=dict(s=2015, h=3, pre=list(range(2005, 2012))))   # DL_ext, DL_late: sensitivities (the DL share keeps rising to 2018)
HORIZON = 3


def slope(X, years):
    t = np.asarray(years, float)
    t = t - t.mean()
    return (X * t).sum(1) / (t ** 2).sum()


def events(R, yrs, sign):
    """R (B+1, years) -> dict(DL=(B+1,) z, LLM=(B+1,) z, raw deltas, sd)."""
    yi = {y: i for i, y in enumerate(yrs)}
    diffs = []
    for k in ('DL', 'LLM'):
        ix = [yi[y] for y in EV[k]['pre']]
        diffs.append(np.diff(R[0, ix]))
    sd = np.concatenate(diffs).std(ddof=1)
    out = dict(sd=float(sd))
    for k, e in EV.items():
        ix = [yi[y] for y in e['pre']]
        d = (R[:, yi[e['s'] + e['h']]] - R[:, yi[e['s']]]) - e['h'] * slope(R[:, ix], e['pre'])
        out[k] = d
        out[k + '_z'] = sign * d / sd
    return out


def ci(x):
    return [float(np.percentile(x[1:], 2.5)), float(np.percentile(x[1:], 97.5))]


def pack(x):
    return dict(est=float(x[0]), lo=ci(x)[0], hi=ci(x)[1])


def main():
    sets = {v: np.load(H1 / 'series' / f'{v}.npz') for v in ('main', 'nodl', 'nollm') if (H1 / 'series' / f'{v}.npz').exists()}
    out = dict(meta=dict(horizon=HORIZON, events={k: dict(shock=e['s'], horizon=e['h'], pre=[e['pre'][0], e['pre'][-1]]) for k, e in EV.items()}), variants={})
    lines = []
    for v, Z in sets.items():
        yrs = list(Z['years'])
        res = {}
        for name, lab, sg, grp in MEAS:
            R = Z[name]
            if np.isnan(R[0]).all():
                continue
            ev = events(R, yrs, sg)
            diff_z = ev['LLM_z'] - ev['DL_z']
            res[name] = dict(label=lab, group=grp, sign=sg, sd=ev['sd'], series=[float(x) for x in R[0]], series_lo=[float(x) for x in np.nanpercentile(R[1:], 2.5, 0)],
                             series_hi=[float(x) for x in np.nanpercentile(R[1:], 97.5, 0)],
                             DL_delta=pack(ev['DL']), LLM_delta=pack(ev['LLM']), DL_z=pack(ev['DL_z']), LLM_z=pack(ev['LLM_z']), LLM_minus_DL_z=pack(diff_z),
                             p_llm_gt_dl=float((diff_z[1:] > 0).mean()),
                             DL_ext_z=pack(ev['DL_ext_z']), DL_late_z=pack(ev['DL_late_z']), LLM_minus_DLext_z=pack(ev['LLM_z'] - ev['DL_ext_z']), LLM_minus_DLlate_z=pack(ev['LLM_z'] - ev['DL_late_z']))
        out['variants'][v] = dict(years=[int(y) for y in yrs], measures=res)
        lines.append(f'== variant {v}')
        lines.append('(sensitivity columns after P: DL 2012->2018 z, DL 2015->2018 z)')
        lines.append(f"{'measure':44s} {'DL-wave z':>22s} {'LLM-era z':>22s} {'LLM - DL z':>22s}  P(LLM>DL)")
        for name, r in res.items():
            f = lambda p: f"{p['est']:+6.2f} [{p['lo']:+6.2f},{p['hi']:+6.2f}]"  # noqa: E731
            lines.append(f"{r['label'][:44]:44s} {f(r['DL_z']):>22s} {f(r['LLM_z']):>22s} {f(r['LLM_minus_DL_z']):>22s}  {r['p_llm_gt_dl']:.2f}  {f(r['DL_ext_z'])}  {f(r['DL_late_z'])}")
    # density gradient of E2 (pool size)
    dens = {}
    for v in ('main', 'half', 'quarter'):
        f = H1 / 'knn' / f'{v}.npz'
        if f.exists():
            z = np.load(f)
            S = pd.read_parquet(H1 / 'sample.parquet', columns=['year']).iloc[z['rows']]
            dens[v] = dict(n_per_year=int(z['n']), e2_k10_by_year={int(y): float(np.nanmean(z['e2'][S['year'].to_numpy() == y, 2])) for y in range(2005, 2026)})
    out['density'] = dens
    # coverage
    pe = pd.read_parquet(H1 / 'tables' / 'papers_early.parquet', columns=['year', 'abs_ok', 'n_refs', 'venue_type', 'subfield'])
    pl = pd.read_parquet(F300 / 'papers.parquet', columns=['year', 'abs_ok', 'n_refs', 'venue_type', 'subfield'])
    P = pd.concat([pe, pl])
    P['jc'] = P['venue_type'].isin(['journal', 'conference'])
    g = P.groupby('year')
    cov = pd.DataFrame(dict(corpus_papers=g.size(), abstract50_en=g['abs_ok'].sum(), abstract_share=g['abs_ok'].mean(),
                            jc_with_refs_share=(P['n_refs'].gt(0) & P['jc']).groupby(P['year']).sum() / P['jc'].groupby(P['year']).sum(), topic_share=g['subfield'].apply(lambda x: x.notna().mean())))
    for v in sets:
        c = pd.read_csv(H1 / 'series' / f'coverage_{v}.csv', index_col='year')
        out['variants'][v]['coverage'] = c.reset_index().to_dict('records')
    out['coverage_corpus'] = cov.reset_index().to_dict('records')
    lines.append('\ncoverage per year (full corpus)\n' + cov.round(3).to_string())
    if 'main' in sets:
        lines.append('\nmain-sample coverage\n' + pd.read_csv(H1 / 'series' / 'coverage_main.csv').round(3).to_string())
    (H1 / 'h1.json').write_text(json.dumps(out, indent=1))
    (H1 / 'tables.txt').write_text('\n'.join(lines))
    print('\n'.join(lines))
    figures(out)


def figures(out):
    fd = H1 / 'figures'
    fd.mkdir(exist_ok=True)
    cols = dict(DL='#0072B2', LLM='#D55E00')
    for v, V in out['variants'].items():
        yrs = np.array(V['years'])
        names = [n for n in ('ent_sub', 'hhi_sub', 'jsd_sub', 'e2_k10', 'disp', 'vendi', 'ref_overlap', 'top1_share', 'ref_age_med', 'share_dl', 'share_llm') if n in V['measures']]
        fig, axs = plt.subplots(3, 4, figsize=(15, 8.5), sharex=True)
        for ax, n in zip(axs.ravel(), names):
            r = V['measures'][n]
            ax.fill_between(yrs, r['series_lo'], r['series_hi'], color='#999999', alpha=.25, lw=0)
            ax.plot(yrs, r['series'], color='#222222', lw=1.6)
            for k, x in (('DL', 2012), ('LLM', 2022)):
                ax.axvline(x, color=cols[k], ls='--', lw=1)
            ax.set_title(r['label'], fontsize=9)
            ax.set_xlim(2005, 2025)
        for ax in axs.ravel()[len(names):]:
            ax.axis('off')
        fig.suptitle(f'Field-300 CS, fixed-size yearly samples ({v}); dashed: 2012 (AlexNet), 2022 (ChatGPT); bands: 95% institution bootstrap', fontsize=10)
        fig.tight_layout()
        fig.savefig(fd / f'series_{v}.png', dpi=130)
        plt.close(fig)
        ms = [n for n, *_ in MEAS if n in V['measures'] and n not in ('share_dl', 'share_llm', 'ref_age_med')]
        fig, ax = plt.subplots(figsize=(9, 0.42 * len(ms) + 1.5))
        for i, n in enumerate(ms):
            r = V['measures'][n]
            for k, off in (('DL', -.18), ('LLM', .18)):
                z = r[k + '_z']
                ax.errorbar(z['est'], i + off, xerr=[[z['est'] - z['lo']], [z['hi'] - z['est']]], fmt='o', color=cols[k], ms=4, capsize=2, label=('2012-15 deep-learning wave' if k == 'DL' else '2022-25 LLM era') if i == 0 else None)
        ax.axvline(0, color='k', lw=.8)
        ax.set_yticks(range(len(ms)), [V['measures'][n]['label'] for n in ms], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel('change over 3 years vs own pre-trend, SD of yearly changes (positive = narrowing)')
        ax.legend(fontsize=8, loc='lower right')
        ax.set_title(f'Event comparison ({v})', fontsize=10)
        fig.tight_layout()
        fig.savefig(fd / f'events_{v}.png', dpi=130)
        plt.close(fig)


if __name__ == '__main__':
    main()
