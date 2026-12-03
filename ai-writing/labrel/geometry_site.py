"""S1: assemble the site bundle labrel/geometry/site/geometry_page.json (and geometry.json, the full numbers) from the part A / part B outputs.

Public labs only for per-lab arrows: a lab is public when it is in the released site data (atlas/data/ai/ai_labs_schools.json of the publish checkout);
every other lab enters only through the aggregates.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry_common as G  # noqa: E402

O = G.OUT


def J(name):
    f = O / name
    return json.loads(f.read_text()) if f.exists() else None


def r4(x):
    return None if x is None else round(float(x), 4)


def fit(f):
    if not f:
        return None
    b = f['ai_per_10pts']
    return dict(b=r4(b['b']), lo=r4(b['lo']), hi=r4(b['hi']), n=f['n'])


def tug_space(name, label):
    t = J(f'tug_{name}.json')
    if t is None:
        return None
    out = dict(label=label, hist_axis=t['hist_axis'], n_post=t['n_post'], n_post_scored=t['n_post_scored'], n_placebo=t['n_placebo'], bands={}, fits={})
    for part in ('post', 'placebo'):
        out['bands'][part] = {}
        for i, b in enumerate(G.BAND_NAMES):
            row = {c: next((x for x in t['bands'][part][c] if x['cat'] == b), None) for c in ('t', 't_w', 'orth', 'cos_ua', 'd_lab')}
            h = t['hist'][part].get(b)
            if not h or row['t'] is None:
                continue
            out['bands'][part][b] = dict(n=h['n'], t_mean=r4(row['t']['mean']), t_lo=r4(row['t']['lo']), t_hi=r4(row['t']['hi']),
                                         t_diff=r4(row['t'].get('diff')), t_diff_lo=r4(row['t'].get('diff_lo')), t_diff_hi=r4(row['t'].get('diff_hi')),
                                         tw_mean=r4(row['t_w']['mean']) if row['t_w'] else None, tw_lo=r4(row['t_w']['lo']) if row['t_w'] else None,
                                         tw_hi=r4(row['t_w']['hi']) if row['t_w'] else None,
                                         heading_cos=r4(row['cos_ua']['mean']), orth_mean=r4(row['orth']['mean']), d_lab_mean=r4(row['d_lab']['mean']),
                                         q10_90=[r4(x) for x in h['q_t']], share_past_halfway=None,
                                         hist=[round(x, 4) for x in h['t']], hist_within=h['t_w'])
    for part in ('post', 'placebo'):
        out['fits'][part] = {c: dict(lab_year=fit(t['fits'][part][c]['lab_year']), topic_fe=fit(t['fits'][part][c]['topic_fe'])) for c in ('t', 't_w', 'orth', 'cos_ua', 'd_lab', 't_fz', 'theta')}
    return out


def radial_summary(name):
    r = J(f'radial_{name}.json')
    if r is None:
        return None
    keep = ('m', 'labs', 'floor', 'mean_radius', 'mean_inward', 'pca_explained')
    o = {k: r[k] for k in keep}
    for k in ('slope_raw', 'slope_ctrl_r1', 'slope_ctrl_r1_school', 'slope_ctrl_r1_prior', 'pretrend_slope', 'placebo_2016_18_to_2019_22'):
        if r.get(k):
            o[k] = {a: r4(b) if isinstance(b, float) else b for a, b in r[k].items()}
    o['bands'] = [{a: (r4(b) if isinstance(b, float) else b) for a, b in x.items()} for x in r['bands']]
    return o


def arrows():
    lab = pd.read_parquet(O / 'radial_labs_abs.parquet')
    pub = G.site_labs()
    lab['public'] = lab['lab'].isin(set(pub))
    rows = []
    for _, x in lab[lab['public']].iterrows():
        p = pub[x['lab']]
        rows.append(dict(id=p['lab_id'], name=p['name'], school=p['school_name'], r0=r4(x['r_p1']), th0=r4(np.arctan2(x['y_p1'], x['x_p1'])),
                         r1=r4(x['r_p2']), th1=r4(np.arctan2(x['y_p2'], x['x_p2'])), ai=r4(x['ai2025']), n0=int(x['n1']), n1=int(x['n2'])))
    # aggregate of the labs that are not public (counts only)
    return rows, int((~lab['public']).sum()), int(len(lab))


def ci(x):
    return f"[{x['lo']:+.3f}, {x['hi']:+.3f}]" if x else ''


def headlines(o):
    h = []
    t = o['tug']['abs_raw']
    b = t['bands']['post']
    h.append(f"Between 2023 and 2025, papers whose text is mostly AI-written (50%+) sit {b['50%+']['t_mean']:.0%} of the way from their own lab's usual position to the centre of the field; "
             f"papers with under 10% AI text sit {b['<10%']['t_mean']:.0%} of the way (abstract embeddings, native space).")
    f = t['fits']['post']['t']['lab_year']
    h.append(f"Inside the same lab and year, every extra 10 points of AI share moves a paper {f['b']:.3f} of the lab-to-centre distance toward the centre {ci(f)}; "
             f"in 2019-22, before the AI wave, the same slope is {t['fits']['placebo']['t']['lab_year']['b']:+.3f} {ci(t['fits']['placebo']['t']['lab_year'])} (almost no papers were flagged then, so the interval is wide).")
    al = o['tug']['allai_raw']['fits']['post']['t']['lab_year']
    h.append(f"With every abstract rewritten by the same AI (wording held fixed) the pull is {al['b']:.3f} per 10 points {ci(al)}, about {al['b'] / f['b']:.0%} of the original: it is about what papers say, not only how they are worded.")
    c = o['tug'].get('cites')
    if c:
        cf = c['fits']['post']['t']['lab_year']
        h.append(f"In reference lists the pull is much smaller ({cf['b']:+.3f} per 10 points {ci(cf)}): AI-heavy papers' reference lists move sideways, away from the lab's own, rather than toward the centre.")
    r = o['radial']['summary']['abs']
    bb = {x['band']: x for x in r['bands']}
    h.append(f"Labs whose 2025 papers are 50%+ AI-written moved {bb['50%+']['mean_inward']:.3f} closer to the field centre between 2019-22 and 2025, against {bb['<10%']['mean_inward']:.3f} for labs under 10% "
             f"(slope {r['slope_raw']['b']:+.4f} per 10 points {ci(r['slope_raw'])}, lab bootstrap; labs that later adopted AI were already drifting inward a little, {r['pretrend_slope']['b']:+.4f} {ci(r['pretrend_slope'])}).")
    m = o['mechanism']
    ch = {x['key']: x for x in m['channels']}
    h.append(f"Own-lab drift grows {m['slope']['base']:.3f} lab SD per 10 points of AI share. Topic change accounts for {ch['topic']['share']:.0%} of it, new first authors {ch['people']['share']:.0%}, "
             f"AI wording {ch['wording']['share']:.0%}, collaboration {ch['collab']['share']:.0%}; {ch['residual']['share']:.0%} is not explained by any of these.")
    pv = m['paper_vs_lab']
    h.append(f"About {pv['slope_share_within']:.0%} of the drift slope is paper-level (the AI-heavy papers of a lab-year are its drifters) and {1 - pv['slope_share_within']:.0%} is lab-level (a lab that writes more with AI in a year drifts as a whole).")
    d = o['direction']['native']
    h.append(f"The extra drift is directed, not scattered: squared drift along the year-centre and LLM-topic directions (two axes with cosine 0.75, so not separable) rises {d['fits']['post']['along_cm']['lab_year']['b']:.4f} per 10 points, "
             f"drift in all other directions {d['fits']['post']['perp_cm']['lab_year']['b']:+.4f}.")
    p = o['persistence']['post']
    h.append(f"Labs follow their AI-heavy papers: a lab's 2025 centroid moves toward where its AI-heavy 2023-24 papers went (cosine excess {p['mean_excess']:+.3f} {ci(dict(lo=p['lo'], hi=p['hi']))}), "
             f"against {o['persistence']['placebo']['mean_excess']:+.3f} {ci(dict(lo=o['persistence']['placebo']['lo'], hi=o['persistence']['placebo']['hi']))} in the 2019-22 placebo.")
    return h


def main():
    G.SITE.mkdir(parents=True, exist_ok=True)
    spaces = [('abs_raw', 'Abstracts, native embedding space (stable field centre)'), ('abs', 'Abstracts, centred on the corpus mean (the project space)'),
              ('allai_raw', 'Abstracts all AI-rewritten, native space (wording held fixed)'), ('allai', 'Abstracts all AI-rewritten, centred'), ('cites', 'Reference lists (citation space)')]
    tug = {n: tug_space(n, l) for n, l in spaces}
    tug = {k: v for k, v in tug.items() if v}
    rad = {n: radial_summary(n) for n in ('abs', 'allai', 'cites')}
    rad = {k: v for k, v in rad.items() if v}
    arr, n_hidden, n_all = arrows()
    cloud = J('cloud_abs_raw.json')
    cl = None
    if cloud:
        cl = dict(pool=cloud['pool'], draws=cloud['draws'], n_by_year=cloud['n_by_year'],
                  by_year={c: [dict(year=x['year'], mean=r4(x['mean']), lo=r4(x['lo']), hi=r4(x['hi']), q=[r4(v) for v in x['q']], sd=r4(x['sd'])) for x in cloud['by_year'][c]] for c in cloud['by_year']},
                  by_band={c: {k: [{a: (r4(b) if isinstance(b, float) else b) for a, b in z.items()} for z in v] for k, v in cloud['by_band'][c].items() if k in ('2023', '2024', '2025', '2023-25')} for c in cloud['by_band']},
                  quantiles_2023_25={c: cloud['by_band'][c]['quantiles_2023-25'] for c in cloud['by_band']},
                  fits={c: dict(post=fit(cloud['fits'][c]['post']), placebo=fit(cloud['fits'][c]['placebo']), post_topic_fe=fit(cloud['fits'][c]['post_topic_fe'])) for c in cloud['fits']})
    sh = J('b_shapley.json')
    mech = None
    if sh:
        comps = []
        for c in sh['components']:
            comps.append(dict(key=c, name=sh['names'][c], share=r4(sh['point']['share_' + c]), lo=r4(sh['ci']['share_' + c][0]), hi=r4(sh['ci']['share_' + c][1]),
                              sequential_share=r4(sh['boot_point']['seqshare_' + c]), coef_removed=r4(sh['point']['phi_' + c])))
        comps.append(dict(key='residual', name='Not explained by any channel', share=r4(sh['point']['share_residual']), lo=r4(sh['ci']['share_residual'][0]), hi=r4(sh['ci']['share_residual'][1])))
        mech = dict(slope=dict(base=r4(sh['point']['base_post']), lo=r4(sh['ci']['base_post'][0]), hi=r4(sh['ci']['base_post'][1]), full=r4(sh['point']['full_post']),
                               full_lo=r4(sh['ci']['full_post'][0]), full_hi=r4(sh['ci']['full_post'][1]), placebo=r4(sh['point']['base_placebo']), unit='lab SD per +10 pts AI share'),
                    channels=comps,
                    sequential={c: dict(share=r4(sh['boot_point']['seqshare_' + c]), lo=r4(sh['ci']['seqshare_' + c][0]), hi=r4(sh['ci']['seqshare_' + c][1])) for c in sh['components']},
                    paper_vs_lab=dict(b_within=r4(sh['sens']['mundlak']['b_within']), b_between=r4(sh['sens']['mundlak']['b_between']),
                                      slope_share_within=r4(sh['sens']['mundlak']['slope_share_within']), slope_share_within_ci=[r4(x) for x in sh['ci']['slope_share_within']],
                                      var_share_within_ci=[r4(x) for x in sh['ci']['share_var_within']],
                                      ai_variance_within_lab_year=r4(sh['sens']['ai_variance']['within_lab_year_share']), z_variance_within_lab_year=r4(sh['sens']['z_variance_within_lab_year_share'])),
                    strata={k: dict(n=v['n'], share_of_papers=r4(v['share_of_all_post']), share_of_ai_heavy=r4(v['share_of_ai_heavy_papers']), mean_ai=r4(v['mean_ai']),
                                    slope=fit(v['fit']), slope_topic_fe=fit(v['fit_topic_fe'])) for k, v in sh['strata'].items()})
    shc = J('b_shapley_cites.json')
    refs = None
    if shc:
        refs = dict(slope=dict(base=r4(shc['point']['base_post']), lo=r4(shc['ci']['base_post'][0]), hi=r4(shc['ci']['base_post'][1]), full=r4(shc['point']['full_post'])),
                    channels=[dict(key=c, share=r4(shc['point']['share_' + c]), lo=r4(shc['ci']['share_' + c][0]), hi=r4(shc['ci']['share_' + c][1])) for c in shc['components']]
                    + [dict(key='residual', share=r4(shc['point']['share_residual']), lo=r4(shc['ci']['share_residual'][0]), hi=r4(shc['ci']['share_residual'][1]))])
    dr = {n: J(f'b_direction{n}.json') for n in ('', '_raw')}
    direction = {}
    for n, d in dr.items():
        if not d:
            continue
        direction['native' if n else 'centred'] = dict(
            means=d['means'], fits={p: {c: dict(lab_year=fit(f['lab_year']), topic_fe=fit(f['topic_fe'])) for c, f in d['fits'][p].items()} for p in d['fits']},
            bands={p: {c: [{a: (r4(b) if isinstance(b, float) else b) for a, b in z.items()} for z in v] for c, v in d['bands'][p].items()} for p in d['bands']})
    pers = J('b_persist.json')
    out = dict(meta=dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), bands=G.BAND_NAMES, post_years=[2023, 2025], placebo_years=[2019, 2022],
                         conventions='per +10 pts detector AI share, lab + year FE, weights 1/n_labs, lab-clustered 95% CIs; band means use a 400-draw lab bootstrap',
                         public_labs_rule='labs in the released site data (atlas/data/ai/ai_labs_schools.json); other labs only in aggregates',
                         radial_labs_hidden=n_hidden, radial_labs_total=n_all),
               tug=tug, radial=dict(summary=rad, arrows=arr), cloud=cl, mechanism=mech, mechanism_references=refs, direction=direction, persistence=pers)
    out['headlines'] = headlines(out)
    return out


if __name__ == '__main__':
    out = main()
    s = json.dumps(out, separators=(',', ':'), default=float)
    (G.SITE / 'geometry_page.json').write_text(s)
    print(len(s) / 1e6, 'MB')
    full = {n: json.loads(f.read_text()) for n, f in ((p.stem, p) for p in sorted(O.glob('*.json')))}
    (O / 'geometry.json').write_text(json.dumps(dict(generated=out['meta']['generated'], files=full), default=float))
    for hl in out['headlines']:
        print('-', hl)
