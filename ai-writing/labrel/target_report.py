"""X3: collect fit_*.json / llm_*.json into OUT/target/target.json and markdown tables (tables.md) for REPORT.md."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

T = LR.OUT / 'target'
SPACES = [('abs:specter2_proximity__allai', 'abstract, all AI-rewritten'), ('abs:specter2_proximity', 'abstract, original wording'), ('ft_specter2', 'whole paper')]
NAMES = {'top10': 'GRAS top-10 schools', 'topcite': 'top-decile cited labs', 'ind': 'company-affiliated collaborations (all)', 'big5': 'big five (OpenAI, Google/DeepMind, Meta, Microsoft, Anthropic)',
         'indlead': 'company-led (company first/last author)'}


def c(x, d=3):
    if not x:
        return 'n/a'
    r = x['ai_per_10pts']
    return f"{r['b']:+.{d}f} [{r['lo']:+.{d}f}, {r['hi']:+.{d}f}]"


def sh(m):
    return f"{100 * m['share_removed']:.0f}% [{100 * m['share_ci'][0]:.0f}, {100 * m['share_ci'][1]:.0f}]"


def main():
    out, md = {}, []
    for sp, label in SPACES:
        f = T / f'fit_{LR.safe(sp)}.json'
        if not f.exists():
            continue
        r = json.loads(f.read_text()); out[sp] = dict(fit=r)
        e = r['E2_reference']['z_field_lab']
        md.append(f"\n### {label} (`{sp}`)\n\nE2 reference (z_field_lab, lab SD per +10 pts): topic FE {c(e['post_topic_fe'])}; lab+year FE {c(e['post'])}; placebo 2019-22 topic FE {c(e['placebo_topic_fe'])}.\n")
        md.append('| attractor | pull, same year (topic FE) | pull, previous year | pull, centroid | placebo 2019-22 (same-year pull) | no-LLM-title | coverage |\n|---|---|---|---|---|---|---|')
        for A in NAMES:
            z = f'z_{A}_pull'
            if z not in r['attractors']:
                continue
            a, p, pc = r['attractors'][z], r['attractors'].get(z + '_prev', {}), r['attractors'].get(f'z_{A}_pullc', {})
            md.append(f"| {NAMES[A]} | {c(a['post_topic_fe'])} | {c(p.get('post_topic_fe'))} | {c(pc.get('post_topic_fe'))} | {c(a['placebo_topic_fe'])} | {c(a['post_topic_fe_no_llm'])} | {r['coverage'][z]:.2f} |")
        a = r['attractors']['z_field_cent']
        md.append(f"| year centroid of all papers (cosine) | {c(a['post_topic_fe'])} | | | {c(a['placebo_topic_fe'])} | {c(a['post_topic_fe_no_llm'])} | {r['coverage']['z_field_cent']:.2f} |")
        md.append('\nMediation of E2 (share of the AI coefficient removed by adding the control; lab-bootstrap 95% interval)\n')
        md.append('| control | topic FE: b without -> with | share removed | lab FE: share removed |\n|---|---|---|---|')
        for g in ['field_centroid', 'top10', 'topcite', 'ind', 'big5', 'indlead', 'all_pulls_jointly', 'top10_rand_benchmark', 'ind_rand_benchmark', 'ind_raw_knn']:
            m, m2 = r['mediation'].get(f'{g}|topic_fe'), r['mediation'].get(f'{g}|lab_fe')
            if m:
                md.append(f"| {g} | {m['b_without']:+.4f} -> {m['b_with']:+.4f} | {sh(m)} | {sh(m2)} |")
    for sp, label in SPACES:
        f = T / f'llm_{LR.safe(sp)}.json'
        if not f.exists():
            continue
        r = json.loads(f.read_text()); out.setdefault(sp, {})['llm'] = r
        md.append(f"\n### (d) LLM proposals, 2025 only, {label}: {r['rows']} paper-lab rows, {r['labs']} labs\n")
        md.append('| proposals | outcome | lab FE | lab + topic FE | lab FE, no LLM titles | lab FE net of year centroid | lab+topic FE net of centroid | permutation p |\n|---|---|---|---|---|---|---|---|')
        for mode, v in r['modes'].items():
            for o, ff in v['fits'].items():
                md.append(f"| {mode} ({v['n_keys']} sets, {v['n_props']} proposals) | {o} | {c(ff['lab_fe'])} | {c(ff['lab_topic_fe'])} | {c(ff['lab_fe_no_llm'])} | {c(ff.get('net_of_centroid'))} | {c(ff.get('net_of_centroid_topic'))} | {ff['perm_p']:.3f} |")
    (T / 'target.json').write_text(json.dumps(out, indent=1))
    (T / 'tables.md').write_text('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
