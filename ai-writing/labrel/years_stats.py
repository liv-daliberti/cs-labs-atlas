"""S2 part A: the papers of each year. Descriptive per-year tables for the 40-school atlas corpus (2016-2025) and the field-300 corpus (2005-2025). No 2026.

  years_stats.py      -> OUT/stats40.json, OUT/stats300.json   (OUT = labrel/years/; inputs: work/paper40.parquet from years_prep.py, the H1 tables, site-data/ai_hist_schools.json)

Definitions (40 schools): a paper counts once; a lab row is (paper, lab). labs active = labs with >= 1 paper that year; entering = first year of the lab's papers in the corpus, exiting = last
year (2025 is never an exit; 2024 exits are partly indexing lag); venue class = OpenAlex venue_type of the source (journal, conference, repository = preprint server such as arXiv, other),
missing filled from the lab_papers type (preprint -> repository, conference-paper -> conference, article -> journal); outside-school co-author = a byline author not matched to any school;
company co-author = in the OpenAlex company-affiliated CS set (target_industry.py), shown among papers whose primary field is Computer Science with an abstract >= 50 words (a lower
bound: papers outside that filter are not in the company set); topic concentration = entropy / HHI of the OpenAlex topic (and subfield) mix on a fixed-size random subsample
(smallest year, 20 draws) so the number of papers does not move it; AI bands = the site's: share of full-text papers by AI-share band (bin 0-9, 10-24, 25-49, 50+), corrected for
detector false positives by subtracting the 2016-2021 out-of-sample band shares (ai_hist_schools.json hist_out_of_sample) from the three upper bands (the lowest band takes the remainder).
"""
import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'years'
WORK = OUT / 'work'
H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
F300 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/field300-2026-11-08')
AI40 = LR.OUT.parent
Y40 = list(range(2016, 2026))
Y300 = list(range(2005, 2026))
BAND_EDGES = [(0, 9, '<10%'), (10, 24, '10-25%'), (25, 49, '25-50%'), (50, 100, '50%+')]


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def ent_hhi(codes):
    c = np.bincount(codes)
    p = c[c > 0] / c.sum()
    return float(-(p * np.log(p)).sum()), float((p ** 2).sum())


def lp_types():
    """{W id: type} from every school's lab_papers table (the venue-class fallback)."""
    out = {}
    for s in LR.AS.ALL40:
        f = LR.P.data('lab_papers.jsonl.gz', s)
        if not f.exists():
            continue
        with gzip.open(f, 'rt') as fh:
            for line in fh:
                r = json.loads(line)
                oa = (r.get('oa') or '').rsplit('/', 1)[-1]
                if oa and oa not in out:
                    out[oa] = r.get('type')
    return out


def venue_class(vt, lpt):
    m = {'journal': 'journal', 'conference': 'conference', 'repository': 'preprint server'}
    c = vt.map(m)
    fb = lpt.map({'preprint': 'preprint server', 'conference-paper': 'conference', 'proceedings-article': 'conference', 'article': 'journal'})
    c = c.where(c.notna() | vt.isna(), 'other')       # a known venue type that is not journal / conference / repository
    return c.fillna(fb).fillna('unknown')


def band_cells():
    d = json.loads((AI40 / 'site-data' / 'ai_hist_schools.json').read_text())['series']['all']
    return d


def bands_of(hist):
    h = np.asarray(hist, float)
    tot = h.sum()
    return [float(h[a:b + 1].sum() / tot) for a, b, _ in BAND_EDGES], tot


def stats40():
    P = pd.read_parquet(WORK / 'paper40.parquet')
    P['lpt'] = P['k'].astype(str).map(lp_types())
    P['venue_cls'] = venue_class(P['venue_type'], P['lpt'])
    rows = P[['k', 'year', 'labs']].copy()
    rows['labs'] = rows['labs'].map(json.loads)
    lr = rows.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab'})
    lab_first = lr.groupby('lab')['year'].min()
    lab_last = lr.groupby('lab')['year'].max()
    lr['school'] = lr['lab'].str.split('::').str[0]
    cells = band_cells()
    floor = np.zeros(101)
    for y in range(2016, 2022):
        floor += np.asarray(cells[str(y)].get('hist_out_of_sample') or np.zeros(101), float)
    floor_b, floor_n = bands_of(floor)
    fl_mean = float((floor[1:] * (np.arange(1, 101) / 100 + 0.005)).sum() / floor.sum())
    top8 = P['subfield'].value_counts().head(8).index.tolist()
    rng = np.random.default_rng(20261202)
    tv = P[P['topic_id'].notna()]
    nsub = int(tv.groupby('year').size().min())
    fixed_pw = {}
    V = np.load(WORK / 'V40.npy', mmap_mode='r')
    out = dict(years=Y40, definitions=__doc__, ai_floor=dict(band_shares=floor_b, n=float(floor_n), mean_oos_approx=fl_mean, bands=[b[2] for b in BAND_EDGES]), subfield_top8=top8,
               fixed_subsample_topics=nsub, rows=[])
    for y in Y40:
        g = P[P['year'] == y]
        gl = lr[lr['year'] == y]
        pl = gl.groupby('lab').size()
        v = g[g['has_vec']]
        ft = g[g['usable']]
        cs = g[g['cs_eligible']]
        cell = cells[str(y)]
        ob, nft = bands_of(cell['hist'])
        cb = [None] * 4
        up = [max(0.0, ob[i] - floor_b[i]) for i in (1, 2, 3)]
        cb = [1 - sum(up)] + up
        mean_obs = float(sum(cell['sum']) / sum(cell['hist']))
        tsub = [ent_hhi(pd.factorize(x['topic_id'])[0]) for x in (tv[tv['year'] == y].sample(nsub, random_state=int(rng.integers(1 << 30))) for _ in range(20))]
        ssub = [ent_hhi(pd.factorize(x['subfield'].fillna('(none)'))[0]) for x in (g.sample(min(len(g), nsub), random_state=int(rng.integers(1 << 30))) for _ in range(20))]
        vr = v['vec_row'].to_numpy()
        X = np.asarray(V[np.sort(vr)])
        s = X.sum(0)
        n = len(X)
        pw_raw = float(1 - ((s ** 2).sum() - n) / (n * (n - 1)))
        fx = []
        for _ in range(5):
            Xi = X[rng.choice(n, nsub if nsub < n else n, replace=False)]
            s2 = Xi.sum(0)
            fx.append(float(1 - ((s2 ** 2).sum() - len(Xi)) / (len(Xi) * (len(Xi) - 1))))
        row = dict(
            year=y, papers=len(g), papers_with_abstract_vector=int(len(v)), papers_with_full_text=int(len(ft)), full_text_share=float(len(ft) / len(g)), abstract_share=float(g['has_abs'].mean()),
            lab_rows=int(len(gl)), labs_active=int(gl['lab'].nunique()), schools_active=int(gl['school'].nunique()),
            papers_per_lab_median=float(pl.median()), papers_per_lab_p90=float(pl.quantile(0.9)), papers_per_lab_mean=float(pl.mean()),
            labs_entering=int((lab_first == y).sum()) if y > 2016 else None, labs_exiting=int((lab_last == y).sum()) if y < 2025 else None,
            multi_lab_share=float((g['n_labs'] > 1).mean()), multi_school_share=float((g['n_schools'] > 1).mean()),
            authors_mean=float(g['n_auth'].mean()), authors_median=float(g['n_auth'].median()), authors_p90=float(g['n_auth'].quantile(0.9)),
            outside_school_coauthor_share=float(g['outside_school'].astype(float).mean()),
            company_coauthor_share=float(cs['company'].mean()), company_denominator=int(len(cs)),
            venue_mix={c: float((g['venue_cls'] == c).mean()) for c in ['journal', 'conference', 'preprint server', 'other', 'unknown']},
            refs_per_paper_mean=float(g.loc[g['has_refs'], 'n_refs'].mean()), refs_coverage=float(g['has_refs'].mean()),
            subfield_shares={**{s_: float((g['subfield'] == s_).mean()) for s_ in top8}, 'other': float((~g['subfield'].isin(top8)).mean())},
            topic_entropy_fixed=float(np.mean([t[0] for t in tsub])), topic_hhi_fixed=float(np.mean([t[1] for t in tsub])),
            subfield_entropy_fixed=float(np.mean([t[0] for t in ssub])), subfield_hhi_fixed=float(np.mean([t[1] for t in ssub])),
            dl_share=float(g.loc[g['has_abs'], 'dl_text'].mean()), llm_share_text=float(g.loc[g['has_abs'], 'llm_text'].mean()), llm_share_title=float(g['llm_title'].mean()),
            ai_full_text_papers=float(nft), ai_mean_share_observed=mean_obs, ai_mean_share_corrected=max(0.0, mean_obs - fl_mean),
            ai_bands_observed=dict(zip([b[2] for b in BAND_EDGES], ob)), ai_bands_corrected=dict(zip([b[2] for b in BAND_EDGES], cb)),
            ai_share_ge25_observed=float(ob[2] + ob[3]), ai_share_ge25_corrected=float(up[1] + up[2]),
            mean_pairwise_distance_raw=pw_raw, mean_pairwise_distance_fixed_pool=float(np.mean(fx)),
        )
        out['rows'].append(row)
        log(year=y, papers=row['papers'], labs=row['labs_active'])
    (OUT / 'stats40.json').write_text(json.dumps(out, indent=1, default=float))
    return out


def stats300():
    from_h1 = json.loads((H1 / 'h1.json').read_text())
    cov = {r['year']: r for r in from_h1['coverage_corpus']}
    Z = np.load(H1 / 'series' / 'main.npz')
    yi = {int(y): i for i, y in enumerate(Z['years'])}
    pe = pd.read_parquet(H1 / 'tables' / 'papers_early.parquet')
    pl = pd.read_parquet(F300 / 'papers.parquet')
    P = pd.concat([pe, pl], ignore_index=True)
    pi = pd.concat([pd.read_parquet(H1 / 'tables' / 'paper_inst_early.parquet'), pd.read_parquet(F300 / 'paper_inst.parquet')], ignore_index=True)
    ind = pd.read_parquet(LR.OUT / 'target' / 'industry' / 'industry_all.parquet', columns=['w'])
    comp = set(ind['w'].astype('int64'))
    mx = pi.groupby('work')['n_auth_inst'].max()
    P['outside_prim'] = P['n_auth'] > P['work'].map(mx)
    P['company'] = P['work'].isin(comp)
    pop = P['cs_primary'] & P['abs_ok']
    oam = pd.read_parquet(LR.E32 / 'oameta' / 'oameta.parquet', columns=['subfield_id', 'subfield']).drop_duplicates('subfield_id')
    sfn = {float(a): b for a, b in zip(oam['subfield_id'].astype(float), oam['subfield'])}
    S = pd.read_parquet(H1 / 'sample.parquet', columns=['year', 'subfield', 'topic', 'dl', 'llm'])
    top8 = S['subfield'].value_counts().head(8).index.tolist()
    per_inst = pi.groupby(['year', 'inst']).size().rename('n').reset_index()
    out = dict(years=Y300, top8_subfield_names=[sfn.get(float(t), str(t)) for t in top8], rows=[])
    for y in Y300:
        g = P[P['year'] == y]
        pp = per_inst[per_inst['year'] == y]['n']
        s = S[S['year'] == y]
        i = yi[y]
        row = dict(
            year=y, papers=len(g), abstract_en_50w=int(g['abs_ok'].sum()), abstract_share=float(g['abs_ok'].mean()), sample_n=int(len(s)), institutions_active=int(len(pp)),
            papers_per_institution_median=float(pp.median()), papers_per_institution_p90=float(pp.quantile(0.9)),
            authors_mean=float(g['n_auth'].mean()), authors_median=float(g['n_auth'].median()), outside_primary_institution_share=float(g['outside_prim'].mean()),
            company_coauthor_share=float(g.loc[pop[g.index], 'company'].mean()) if y >= 2016 else None,
            venue_mix={c: float((g['venue_type'] == c).mean()) for c in ['journal', 'conference', 'repository', 'book series', 'ebook platform']},
            venue_unknown=float((g['venue_type'].fillna('') == '').mean()),
            refs_per_paper_mean=float(g.loc[g['n_refs'] > 0, 'n_refs'].mean()), refs_coverage=float((g['n_refs'] > 0).mean()), jc_with_refs_share=cov[y]['jc_with_refs_share'],
            subfield_shares={**{sfn.get(float(t), str(t)): float((s['subfield'] == t).mean()) for t in top8}, 'other': float((~s['subfield'].isin(top8)).mean())},
            topic_entropy_fixed=float(Z['ent_top'][0][i]), topic_hhi_fixed=float(Z['hhi_top'][0][i]), subfield_entropy_fixed=float(Z['ent_sub'][0][i]), subfield_hhi_fixed=float(Z['hhi_sub'][0][i]),
            dl_share=float(s['dl'].mean()), llm_share=float(s['llm'].mean()),
            mean_pairwise_distance_fixed_pool=float(Z['disp'][0][i]), vendi_fixed_pool=float(Z['vendi'][0][i]), e2_fixed_pool=float(Z['e2_k10'][0][i]),
        )
        out['rows'].append(row)
    out['note'] = ('fixed pool = the H1 40,000-papers-per-year institution-stratified sample; the unmatched full-pool E2 series was not stored by H1 (not shown). '
                   'Company co-author share exists from 2016 only (the company-affiliated set was built for 2016-2025). Institutions: all 300 are active every year, so entering/exiting is not defined. Authors per paper = OpenAlex authorship count. No full-text layer exists for field-300.')
    (OUT / 'stats300.json').write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == '__main__':
    stats40()
    stats300()
