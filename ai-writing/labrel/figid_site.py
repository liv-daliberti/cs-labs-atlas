"""I2b: assemble site/figures_page.json from the deep-dive outputs (deep/*.json, figid.json, figid_extra.json) and run the AI-dose margin on the image-space E2 (Q8).
Every number is copied from a stored result; nothing is typed here."""
import json
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extras as EX  # noqa: E402
import figid as F  # noqa: E402
import figid_fig as G  # noqa: E402

OUT = F.OUT
SITE = OUT / 'site'


def J(p):
    return json.loads((OUT / p).read_text())


def ci(v):
    return dict(mean=v[0], lo=v[1], hi=v[2])


def dose(Z, years):
    r = EX.fit(Z, 'y', years, min_rows=200, min_labs=30)
    if r is None:
        return None
    b = r['ai_per_10pts']
    return dict(b=b['b'], lo=b['lo'], hi=b['hi'], n=r['n'], labs=r['labs'])


def main():
    SITE.mkdir(exist_ok=True)
    a, ex = J('figid.json'), J('figid_extra.json')
    q1, q23, q4, q5, q6, q6b = (J(f'deep/{n}.json') for n in ('q1', 'q23', 'q4', 'q5', 'q6', 'q6b'))
    fc, ff, ft = J('deep/fig_clean.json'), J('deep/fig_feats.json'), J('deep/fig_types.json')
    names = {'cap': 'captions', 'img': 'images', 'text': 'whole-paper text', 'cap+img': 'captions + images'}
    curves = {}
    for k, nm in names.items():
        curves[nm] = {y: dict(top1=v['top1'], lo=v['boot_lo'], hi=v['boot_hi'], eligible_labs=v['eligible_labs']) for y, v in a[k]['accuracy_by_year'].items()}
    period = {names.get(k, k): ex[k]['period'] for k in ('cap', 'img', 'text', 'cap+img')}
    rel = {}
    for k, nm in names.items():
        p = ex[k]['period']
        rel[nm] = dict(pre=p['pre'], post=p['post'], abs_change=p['diff'], rel_change=p['diff'] / p['pre'], chance=0.02)
    # Q8: AI dose on image-space E2 (fixed-pool neighbour distance, per paper), lab + year FE, post vs placebo
    pp = pd.read_parquet(OUT / 'deep' / 'q6_papers.parquet')
    dose_e2 = {}
    for s in ('cap', 'img', 'text'):
        Z = pp[['lab', 'year', 'ai_share_main']].copy()
        Z['w'] = 1.0
        e = pp[f'e2_{s}']
        Z['y'] = (e - e.groupby(pp['year']).transform('mean')) / e.groupby(pp['year']).transform('std')
        Z = Z[Z['y'].notna()]
        dose_e2[s] = dict(post=dose(Z, G.POST), placebo=dose(Z, G.PLAC))
    keep = ['whitespace', 'chromatic_share', 'colour_entropy', 'mean_saturation', 'tab10_share', 'mpl_default', 'colourful', 'raster_share', 'vector_log', 'page_share', 'n_figs',
            'aspect_log', 'words_in_crop_log']
    feats = {f: {k: ff[f][k] for k in ('lab_share', 'subfield_share', 'lab_share_within_subfield', 'period_change_sd', 'by_year', 'ai_post', 'ai_placebo')} for f in keep}
    types = {t: ft[t] for t in ft if t.startswith('type_')}
    top_lab = sorted(feats, key=lambda f: -feats[f]['lab_share'])[:4]
    r1 = q1['by_period']
    o = dict(
        generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        sample=dict(papers=a['n_common'], design='50 random labs x 6 papers per year, nearest lab centroid, chance .02 (I2)', figs_per_paper=a['figs_per_paper']),
        accuracy_curves_by_year=curves, period_change=period, relative_change=rel,
        controls=dict(
            shared_authors=dict(note='per period: own-lab centroid from all other lab-year papers / without papers sharing an author with the test paper / without as many random papers; '
                                     'same-first-author vs different-first-author centroids of equal size', by_period=r1),
            venue_and_topic=dict(task50_plain=q23['task50_plain'], task50_venue_resid=q23['task50_venue_resid'], within_venue_8labs=q23['within_venue'], within_subfield_8labs=q23['within_subfield'],
                                 within_topic_8labs=q23['within_topic'], within_subfield_venue_resid=q23['within_subfield_venue_resid'], subfield_table=q23['subfield_table']),
            crops=dict(contamination_by_year=fc['crop_contamination_by_year'], accuracy_variants=fc['accuracy'], yearly_variants=fc['yearly']),
        ),
        persistence=q4, probe_vs_centroid=q5,
        image_e2=dict(note='mean cosine distance to the 10 nearest same-year papers of other labs, fixed pool per year (draws averaged)', sample_pool=q6, figure_variants=fc['e2_fixed_pool'],
                      abstract_and_text_fixed_pool=q6b, ai_dose=dose_e2),
        features=feats, figure_types=types, figure_type_share_by_year=ft['_share_by_year'], most_lab_specific_features=top_lab,
        demo_file='demo.json', gallery_file='gallery.json',
    )
    (SITE / 'figures_page.json').write_text(json.dumps(o, indent=1, default=float))
    print('wrote', SITE / 'figures_page.json')


if __name__ == '__main__':
    main()
