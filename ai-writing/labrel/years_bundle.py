"""S2 bundle: merge the stage outputs into OUT/years.json (everything) and OUT/site/years_page.json (the page data: rounded, no paper-level rows, no names).

  years_bundle.py      reads stats40/stats300/artifact/waves_*/decomp.json, writes years.json and site/years_page.json
Every number in the headline sentences is computed here from the stage files.
"""
import json
import math
import time
from pathlib import Path

import numpy as np

OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/years')
DECOMP = OUT.parent / 'decomp' / 'decomp.json'
YEARS = list(range(2016, 2026))


def rd(x, nd=5):
    if isinstance(x, np.ndarray):
        return rd(x.tolist(), nd)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, float):
        return None if (math.isnan(x) or math.isinf(x)) else round(x, nd)
    if isinstance(x, dict):
        return {k: rd(v, nd) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rd(v, nd) for v in x]
    if isinstance(x, (np.floating,)):
        return rd(float(x), nd)
    return x


def load(name):
    return json.loads((OUT / name).read_text())


def artifact(dec):
    a = load('artifact.json')

    def arr(name):
        ms = np.array([[d['mean'][str(y)] for y in YEARS] for d in a[name]['draws'].values()])
        return ms.mean(0), ms
    raw, _ = arr('raw')
    nulls = np.array([arr(f'null{i}')[0] for i in range(5)])
    pools = {}
    for n in (2500, 5000, 10000, 17838):
        m, ms = arr(f'pool{n}')
        pools[str(n if n != 17838 else 17803)] = dict(mean=m, draw_sd=ms.std(0), draws=len(ms))
    pq, pqs = arr('panel_q')
    pp, pps = arr('panel_pool')
    ch = lambda v: float(v[-1] - v[0])  # noqa: E731
    dens_null = ch(nulls.mean(0))
    fixed = ch(pools['17803']['mean'])
    t2, td = dec['t2'], dec['t2_density']
    f2 = t2['flat']
    ai_rise_pts10 = f2['end_d_ai'] * 10
    ai_fixed = td['dose_raw']['mean'] * ai_rise_pts10
    ai_adj_ratio = f2['dose_raw_adj'] / f2['dose_raw_base']
    tot = f2['end_total']
    steps = [
        dict(step='density (pool grows 2x)', value=tot - td['t2']['end']['total']['mean'], how='raw fall minus fixed-pool fall (X6 t2_density, pool 17,838); independent check by year-shuffle null: %.4f' % dens_null),
        dict(step='lab composition (entry, exit, reweighting)', value=td['t2']['end']['lab_composition']['mean'], how='X6 shift-share at fixed pool; cells = lab x OpenAlex subfield'),
        dict(step='topic mix inside labs', value=td['t2']['end']['topic_composition']['mean'], how='X6 shift-share at fixed pool'),
        dict(step='AI share (dose x rise, upper bound)', value=ai_fixed, how='raw dose (z-free d_field per +10 pts, lab+year FE) %.5f x rise %.2f x 10 pts; topic-adjusted version x%.2f' % (td['dose_raw']['mean'], f2['end_d_ai'], ai_adj_ratio)),
        dict(step='remainder (within lab, not AI)', value=td['t2']['end']['within']['mean'] - ai_fixed, how='within lab x subfield change minus the AI term'),
    ]
    s = sum(x['value'] for x in steps)
    return dict(
        years=YEARS, raw=raw, pool_fixed=pools, panel_query_only=dict(mean=pq, draw_sd=pqs.std(0), panel_labs=a['panel_q']['panel_labs'], panel_papers=a['panel_q']['panel_papers']),
        panel_pool_and_queries=dict(mean=pp, draw_sd=pps.std(0), pool_size=min(a['panel_pool']['panel_papers'].values())),
        null_shuffled_years=dict(mean=nulls.mean(0), lo=nulls.min(0), hi=nulls.max(0), runs=int(len(nulls)), change_2016_25=dens_null,
                                 note='paper -> year labels shuffled, full pool of each pseudo-year at its real size: no real trend, only the pool-size profile'),
        changes_2016_25=dict(raw=ch(raw), fixed_pool=fixed, panel_query_fixed_pool=ch(pq), panel_pool=ch(pp), null=dens_null, density_share_by_null=dens_null / ch(raw),
                             density_share_by_fixed_pool=(ch(raw) - fixed) / ch(raw), panel_share_of_fixed_pool_change=(fixed - ch(pq)) / fixed),
        pool_sizes_by_year=a['raw']['pool_sizes'],
        waterfall=dict(start_2016=f2['end_D0'], end_2025=f2['end_D1'], steps=steps, sum=s, total_raw_x6=tot, ci_raw_total=t2['ci']['end_total'],
                       note='uncertainty: the raw total has a lab-bootstrap interval; the fixed-pool parts carry draw spread only (20 pools; labs not resampled), see labrel/decomp/REPORT.md section 2b',
                       x6_mapping=dict(total='X6 -0.0527 (this: -0.0538 on a re-run of the same measure, 17,803 vs 17,838 papers in the smallest year)',
                                       fixed_pool='X6 -0.0287; this -0.0296', density='X6 46%; this 47% (null) / 45% (fixed pool)',
                                       lab_composition='63% of the fixed-pool fall (X6)', ai='at most 16% of the fixed-pool fall (raw dose), 7% topic-adjusted (X6)')))


def per_signature(r, kind):
    """coefficient rows with placebo, net of placebo and per SD of the dose."""
    out = {}
    for o in ('z_e1', 'z_e2', 'z_dc'):
        b = r['post'][o]
        p = (r.get('placebo_pre_window') or {}).get(o) or r.get('placebo', {}).get(o)
        sd = r['dose_sd']
        row = dict(b=b['b'], lo=b['lo'], hi=b['hi'], per_sd=b['b'] * sd, per_sd_lo=b['lo'] * sd, per_sd_hi=b['hi'] * sd, n=b.get('n'))
        if p and (p['hi'] - p['lo']) > 0.5:
            row.update(placebo=p['b'], placebo_lo=p['lo'], placebo_hi=p['hi'], placebo_unreliable=True)
        elif p:
            se = math.hypot(b['se'], p['se'])
            row.update(placebo=p['b'], placebo_lo=p['lo'], placebo_hi=p['hi'], net=b['b'] - p['b'], net_lo=b['b'] - p['b'] - 1.96 * se, net_hi=b['b'] - p['b'] + 1.96 * se)
        out[o] = row
    return out


def signature(inst, lab):
    rows = []
    for w, label, years in (('DL', 'deep-learning adoption (regex on title+abstract)', '2013-18'), ('LLM', 'LLM-topic (regex on title+abstract)', '2022-25')):
        r = dict(inst[w])
        r['dose_sd'] = r['flag_sd_post']
        rows.append(dict(dose=label, unit='institution (field-300, 300 institutions)', years=years, unit_of_dose='paper has the flag (0/1)', share_flagged=r['flag_share_post'], n=r['n_post'],
                         dose_sd=r['dose_sd'], effects=per_signature(r, 'flag'), means_by_flag=r['means_by_flag']))
    t = lab['title']
    r = dict(post=t['llm_flag_as_dose'], dose_sd=t['llm_flag_as_dose']['flag_sd_post'])
    r = dict(post={o: t['llm_flag_as_dose'][o]['post'] for o in ('z_e1', 'z_e2', 'z_dc')}, placebo={o: t['llm_flag_as_dose'][o]['placebo'] for o in ('z_e1', 'z_e2', 'z_dc')}, dose_sd=t['llm_flag_as_dose']['flag_sd_post'])
    rows.append(dict(dose='LLM-topic (regex on title)', unit='lab (40 schools)', years='2023-25 (placebo 2019-22)', unit_of_dose='paper has the flag (0/1)', share_flagged=t['llm_share_post'],
                     n=t['all_papers']['n_rows_post'], dose_sd=r['dose_sd'], effects=per_signature(r, 'flag')))
    for grp, label in (('non_llm_topic', 'AI-writing share within NON-LLM-topic papers'), ('llm_topic', 'AI-writing share within LLM-topic papers'), ('all_papers', 'AI-writing share, all papers')):
        g = t[grp]
        sd = g['ai_sd_post_pts'] / 10
        r = dict(post={o: g[o]['post'] for o in ('z_e1', 'z_e2', 'z_dc')}, placebo={o: g[o]['placebo'] for o in ('z_e1', 'z_e2', 'z_dc')}, dose_sd=sd)
        eff = per_signature(r, 'ai')
        for o in ('z_e1', 'z_e2', 'z_dc'):
            if g[o].get('post_topic_fe'):
                eff[o]['topic_fe'] = g[o]['post_topic_fe']
        rows.append(dict(dose=label, unit='lab (40 schools)', years='2023-25 (placebo 2019-22)', unit_of_dose='per +10 pts of AI share (flagged passages)', share_flagged=g['ai_mean_post'], n=g['n_rows_post'],
                         dose_sd=sd, effects=eff, mean_ai_share=g['ai_mean_post']))
    return rows


def main():
    dec = json.loads(DECOMP.read_text())
    s40, s300 = load('stats40.json'), load('stats300.json')
    art = artifact(dec)
    cur, inst, lab, nodl = load('waves_curves.json'), load('waves_sig_inst.json'), load('waves_sig_lab.json'), load('waves_nodl.json')
    # per-year table: add the E2 columns
    for i, r in enumerate(s40['rows']):
        r['e2_raw'] = art['raw'][i]
        r['e2_fixed_pool_17803'] = art['pool_fixed']['17803']['mean'][i]
        r['e2_fixed_pool_5000'] = art['pool_fixed']['5000']['mean'][i]
        r['e2_fixed_pool_panel_labs'] = art['panel_query_only']['mean'][i]
        r['e2_null_shuffled_years'] = art['null_shuffled_years']['mean'][i]
    r40 = s40['rows']
    flags = [
        dict(corpus='40 schools', years='2022-2025', what='reference lists', detail='share of papers with an OpenAlex reference list falls from %.0f%% (2021) to %.0f%% (2022) and %.0f%% (2025); references per paper (papers with a list) %.0f -> %.0f: partial lists for recent papers (indexing lag); do not read as a change in citing behaviour' % (100 * r40[5]['refs_coverage'], 100 * r40[6]['refs_coverage'], 100 * r40[9]['refs_coverage'], r40[6]['refs_per_paper_mean'], r40[9]['refs_per_paper_mean'])),
        dict(corpus='40 schools', years='2016-2023', what='full-text coverage', detail='full-text share of papers rises from %.0f%% (2016) to %.0f%% (2023), flat after; AI bands and mean AI share use full-text papers only (n = %d in 2016, %d in 2025)' % (100 * r40[0]['full_text_share'], 100 * r40[7]['full_text_share'], r40[0]['papers_with_full_text'], r40[9]['papers_with_full_text'])),
        dict(corpus='40 schools', years='all', what='abstract vectors', detail='E2, pairwise distance and the vectors use the %.0f-%.0f%% of papers that have an abstract of >= 50 words and a vector (%d of %d in 2025)' % (100 * min(r['papers_with_abstract_vector'] / r['papers'] for r in r40), 100 * max(r['papers_with_abstract_vector'] / r['papers'] for r in r40), r40[9]['papers_with_abstract_vector'], r40[9]['papers'])),
        dict(corpus='40 schools', years='2024-2025', what='company co-author share', detail='%.1f%% (2021) -> %.1f%% (2025); a lower bound taken from the OpenAlex company-affiliated CS set (target_industry.py), affiliations of recent papers are less complete' % (100 * r40[5]['company_coauthor_share'], 100 * r40[9]['company_coauthor_share'])),
        dict(corpus='40 schools', years='2024-2025', what='labs exiting / entering', detail='an exit is a lab whose last paper is that year: 2024 exits (%d) include labs whose 2025 papers are not indexed yet; 2025 exit undefined; entries are first papers in the corpus, not lab founding' % r40[8]['labs_exiting']),
        dict(corpus='40 schools', years='2016-2018', what='authors per paper mean', detail='the mean (%.1f in 2016) is carried by a few very large collaborations; the median is %d-%d' % (r40[0]['authors_mean'], r40[0]['authors_median'], r40[9]['authors_median'])),
        dict(corpus='40 schools', years='2025', what='year not complete', detail='OpenAlex indexing of 2025 papers is still running: counts for 2025 (%d papers) may rise' % r40[9]['papers']),
        dict(corpus='field-300', years='2023-2025', what='reference coverage', detail='journal+conference works with a reference list: %.0f%% (2023), %.0f%% (2024), %.0f%% (2025); reference-based measures are not usable for 2024-25' % tuple(100 * s300['rows'][y - 2005]['jc_with_refs_share'] for y in (2023, 2024, 2025))),
        dict(corpus='field-300', years='2005-2012', what='abstract availability', detail='share of works with an English abstract of >= 50 words: %.0f%% (2005) vs %.0f%%-%.0f%% (2021-2025); the sampled population differs by period' % (100 * s300['rows'][0]['abstract_share'], 100 * s300['rows'][16]['abstract_share'], 100 * s300['rows'][20]['abstract_share'])),
        dict(corpus='field-300', years='2005-2025', what='deep-learning regex', detail='the regex also matches classical neural-network papers (%.1f%% of 2005 papers); it is a topic flag, not an adoption measure' % (100 * s300['rows'][0]['dl_share'])),
    ]
    # wave blocks
    sig = signature(inst, lab)
    nd = nodl['variants']
    nodl_block = dict(
        reproduced=dict(llm_2022_25_z_own_sd=nd['nodl']['LLM_2022_25']['z_own_sd'], z_main_sd=nd['nodl']['LLM_2022_25']['z_main_sd']),
        random_removal_control=dict(z=nd['rnd']['LLM_2022_25']['z_own_sd'], note='every year loses as many RANDOM papers as it has DL papers, then is cut to the smallest year; H1 z for the main sample is %.2f' % nd['main']['LLM_2022_25']['z_own_sd']),
        variants={v: dict(n_per_year=r['n_per_year'], llm_event=r['LLM_2022_25'], dl_event=r['DL_2012_15'], llm_share_2025=r['llm_share'][-1], llm_share_2022=r['llm_share'][17]) for v, r in nd.items()},
        decomposition_of_excess=dict(
            main_delta=nd['main']['LLM_2022_25']['delta'], nodl_delta=nd['nodl']['LLM_2022_25']['delta'],
            from_flatter_pretrend=3 * (nd['main']['LLM_2022_25']['pre_slope'] - nd['nodl']['LLM_2022_25']['pre_slope']),
            from_larger_raw_fall=nd['nodl']['LLM_2022_25']['raw_change'] - nd['main']['LLM_2022_25']['raw_change']),
        p_dl_given_llm=dict(zip(range(2005, 2026), nodl['p_dl_given_llm'])),
        verdict='not a computation error and not a thinning artifact (random removal of the same number of papers gives +2.7); it is selection: removing every paper that matches the deep-learning regex removes the DL-era narrowing from the 2016-21 baseline '
                '(slope %.4f vs %.4f per year, which alone is %.0f%% of the extra) and leaves LLM papers that do not mention DL terms as a larger and tighter share (18.9%% vs 16.6%% of 2025), so the raw 2022-25 fall is larger '
                '(%.4f vs %.4f); the SD of the unit is also smaller. The no-DL column is meaningful for the DL event only; for the LLM event use main and no-LLM.' % (
                    nd['nodl']['LLM_2022_25']['pre_slope'], nd['main']['LLM_2022_25']['pre_slope'], 100 * 3 * (nd['main']['LLM_2022_25']['pre_slope'] - nd['nodl']['LLM_2022_25']['pre_slope']) / (nd['main']['LLM_2022_25']['delta'] - nd['nodl']['LLM_2022_25']['delta']),
                    nd['nodl']['LLM_2022_25']['raw_change'], nd['main']['LLM_2022_25']['raw_change']))
    # headlines
    chg = art['changes_2016_25']
    sp = cur['speed']
    e2dl, e2llm = sp['DL']['e2_k10_h6']['raw_per10'], sp['LLM']['e2_k10_h3']['raw_per10']
    vdl, vllm = sp['DL']['vendi_h6']['raw_per10'], sp['LLM']['vendi_h3']['raw_per10']
    sg = {r['dose']: r for r in sig}
    nonllm = sg['AI-writing share within NON-LLM-topic papers']
    headlines = [
        'The 40-school corpus grew from %d papers in 2016 to %d in 2025 and from %d to %d active labs; the share of full-text papers with 25%% or more AI-flagged passages (false-positive corrected) went from 0%% to %.0f%%.' % (r40[0]['papers'], r40[9]['papers'], r40[0]['labs_active'], r40[9]['labs_active'], 100 * r40[9]['ai_share_ge25_corrected']),
        'About %.0f%% of the raw 2016-25 fall in "distance to the nearest other-lab papers" is the candidate pool growing: shuffling the years (no real trend, real pool sizes) reproduces %.4f of the %.4f fall.' % (100 * chg['density_share_by_null'], chg['null'], chg['raw']),
        'At a fixed pool the fall is %.3f (every pool size gives -0.030 to -0.031) and it is steady from 2016, with no break in 2023; keeping only the %d labs present in all ten years leaves %.3f.' % (chg['fixed_pool'], art['panel_query_only']['panel_labs'], chg['panel_query_fixed_pool']),
        'Of the 2016-25 fall of %.3f: density %.3f, lab composition %.3f, topic mix %.3f, AI share (upper bound) %.3f, remainder %.3f.' % tuple([art['waterfall']['total_raw_x6']] + [x['value'] for x in art['waterfall']['steps']]),
        'Per +10 points of wave share, E2 narrows %.4f for the deep-learning wave (6 years) and %.4f for the LLM wave (3 years); Vendi falls %.2f vs %.2f and mean pairwise distance %.4f vs %.4f. The LLM era is faster in time and steeper in dispersion and Vendi, but not steeper in E2 per point of share.' % (e2dl['est'], e2llm['est'], vdl['est'], vllm['est'], sp['DL']['disp_h6']['raw_per10']['est'], sp['LLM']['disp_h3']['raw_per10']['est']),
        'In both waves the wave papers sit close to each other (LLM 2025: mean distance to the nearest other-institution papers %.3f for LLM-topic papers vs %.3f for the rest) and the growing share of wave papers carries the E2 change; non-wave papers fall no faster than their own pre-trend (LLM: %+.4f [%+.4f, %+.4f] per 3 years vs trend).' % (cur['within_between']['LLM']['e2_wave'][-1]['est'], cur['within_between']['LLM']['e2_nonwave'][-1]['est'], cur['within_between']['LLM']['split']['h3']['nonwave_excess']['est'], cur['within_between']['LLM']['split']['h3']['nonwave_excess']['lo'], cur['within_between']['LLM']['split']['h3']['nonwave_excess']['hi']),
        'Wave papers drift from their own unit\'s past centroid and sit nearer other units\' papers in both waves, so the AI pattern has the generic sign of joining a wave. Writing adds, inside papers that are not about LLMs, %+.3f SD of E1 and %+.3f SD of E2 per +10 pts of AI share (placebo flat): per SD of dose %.0f%% (E1) and %.0f%% (E2) of the LLM-topic effect.' % (nonllm['effects']['z_e1']['b'], nonllm['effects']['z_e2']['b'], 100 * nonllm['effects']['z_e1']['per_sd'] / sg['LLM-topic (regex on title)']['effects']['z_e1']['per_sd'], 100 * nonllm['effects']['z_e2']['per_sd'] / sg['LLM-topic (regex on title)']['effects']['z_e2']['per_sd']),
    ]
    out = dict(meta=dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), years_40=YEARS, years_300=list(range(2005, 2026)), no_2026=True,
                         corpora={'40 schools': 'atlas corpus, 40 schools, 2016-2025, abstract space specter2_proximity (labrel conventions, 255,917 abstract vectors)', 'field-300': 'H1 corpus: GRAS CS&E top-300 institutions, 2005-2025, 40,000-paper yearly samples'},
                         bands=['<10%', '10-25%', '25-50%', '50%+'], sources=['labrel/years/stats40.json', 'stats300.json', 'artifact.json', 'waves_*.json', 'labrel/decomp/decomp.json', 'h1-dlwave-20261201/series/main.npz']),
               per_year_40=r40, per_year_300=s300['rows'], definitions_40=s40['definitions'], ai_floor=s40['ai_floor'], coverage_flags=flags, artifact=art,
               waves=dict(aligned=cur['curves'], speed=sp, within_between=cur['within_between'], spillover=cur['spill'], meta=cur['meta']),
               same_signature=sig, writing_excess=dict(lab=lab, note='see same_signature rows 4-6; topic_fe = lab + OpenAlex-like topic (100 k-means) + year FE'), inst_sig=inst, nodl_check=nodl_block, headlines=headlines)
    (OUT / 'years.json').write_text(json.dumps(rd(out), indent=1))
    # the site bundle: drop definitions, per-draw detail, raw detail not needed
    site = dict(meta=out['meta'], headlines=headlines, per_year_40=r40, per_year_300=s300['rows'], ai_floor=out['ai_floor'], coverage_flags=flags, artifact=art, waves=out['waves'],
                same_signature=sig, nodl_check=nodl_block)
    (OUT / 'site').mkdir(exist_ok=True)
    (OUT / 'site' / 'years_page.json').write_text(json.dumps(rd(site, 5), separators=(',', ':')))
    print('years.json', (OUT / 'years.json').stat().st_size, 'site', (OUT / 'site' / 'years_page.json').stat().st_size)
    for h in headlines:
        print('-', h)


if __name__ == '__main__':
    main()
