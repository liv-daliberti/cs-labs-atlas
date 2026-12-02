"""Waterfall figure for X6 (run with the paper310 interpreter; reads decomp.json only).
Panel A: T1, abstract space: baseline E2 coefficient, then what each component takes away (Shapley), then the residual; bars carry lab-bootstrap intervals.
Panel B: T2: the 2016 -> 2025 change in mean d_field split into within lab x subfield, lab composition, topic composition; the dose-implied part as a marker.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

D = json.loads(Path(sys.argv[1]).read_text())
OUTPNG = sys.argv[2]
t1 = D['t1']['abs:specter2_proximity']
comps = t1['components']
lab = dict(topic='Topic mix', wording='Wording', exposure='Field / ML\nexposure', panel='Lab\ncomposition')
pt, ci = t1['point'], t1['ci']
C_BASE, C_STEP, C_RES, C_NEG = '#4a4a4a', '#2a7ab0', '#c0562b', '#8a8a8a'

fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw=dict(width_ratios=[1.35, 1]))
# ---- A
x, cur = 0, pt['base_post']
a.bar(x, cur, color=C_BASE, width=0.6)
a.errorbar(x, cur, yerr=[[cur - ci['base_post'][0]], [ci['base_post'][1] - cur]], color='k', capsize=3, lw=1)
a.text(x, cur - 0.0035, f'{cur:+.3f}', ha='center', va='top', fontsize=9, color='white' if abs(cur) > 0.02 else 'k')
names = ['Baseline']
for c in comps:
    x += 1
    ph = -pt[f'phi_{c}']           # stored phi = v(S) - v(S+i) (negative when the component removes convergence); the bar moves the coefficient by -phi
    new = cur + ph
    a.bar(x, ph, bottom=cur, color=C_STEP if ph >= 0 else C_NEG, width=0.6)
    lo, hi = -ci[f'phi_{c}'][1], -ci[f'phi_{c}'][0]
    a.errorbar(x, new, yerr=[[max(new - (cur + lo), 0)], [max(cur + hi - new, 0)]], color='k', capsize=3, lw=1)
    a.text(x, max(cur, new) + 0.002, f'{ph:+.3f}\n({100 * pt[f"share_{c}"]:.0f}%)', ha='center', va='bottom', fontsize=8.5)
    cur = new
    names.append(lab[c])
x += 1
a.bar(x, pt['full_post'], color=C_RES, width=0.6)
lo, hi = ci['full_post']
a.errorbar(x, pt['full_post'], yerr=[[pt['full_post'] - lo], [hi - pt['full_post']]], color='k', capsize=3, lw=1)
a.text(x, pt['full_post'] - 0.0035, f'{pt["full_post"]:+.3f}', ha='center', va='top', fontsize=9, color='white')
names.append('Residual')
a.axhline(0, color='k', lw=0.8)
a.set_xticks(range(len(names)), names, fontsize=9)
a.set_ylabel('E2 coefficient: lab SD per +10 pts AI share\n(negative = closer to other labs)', fontsize=9)
a.set_title('A. Dose: what the headline coefficient is made of', fontsize=10.5, loc='left')
a.set_ylim(ci['base_post'][0] - 0.008, 0.012)
# ---- B
t2 = D['t2']['flat']
ciT = D['t2']['ci']
parts = [('Total\nchange', 'end_total'), ('Within lab\nx subfield', 'end_within'), ('Lab\ncomposi-\ntion', 'end_lab_composition'), ('Topic\ncomposi-\ntion', 'end_topic_composition')]
for i, (n, k) in enumerate(parts):
    v = t2[k]
    b.bar(i, v, color=C_BASE if i == 0 else C_STEP, width=0.6)
    b.errorbar(i, v, yerr=[[v - ciT[k][0]], [ciT[k][1] - v]], color='k', capsize=3, lw=1)
    b.text(i, v + (-0.0008 if v < 0 else 0.0008), f'{v:+.4f}', ha='center', va='top' if v < 0 else 'bottom', fontsize=8.5)
i = len(parts)
for k, col, nm in (('end_ai_dose_base', C_RES, 'Dose x\nAI rise\n(baseline)'), ('end_ai_dose_adj', C_NEG, 'Dose x\nAI rise\n(adjusted)')):
    v = t2[k]
    b.bar(i, v, color=col, width=0.6)
    b.errorbar(i, v, yerr=[[v - ciT[k][0]], [ciT[k][1] - v]], color='k', capsize=3, lw=1)
    b.text(i, v - 0.0008, f'{v:+.4f}', ha='center', va='top', fontsize=8.5)
    parts.append((nm, k)); i += 1
b.axhline(0, color='k', lw=0.8)
b.set_xticks(range(len(parts)), [p[0] for p in parts], fontsize=8.5)
b.set_ylabel('change in mean d_field, 2016 to 2025\n(cosine distance to other labs)', fontsize=9)
b.set_title('B. Trend: the raw fall, 2016 to 2025', fontsize=10.5, loc='left')
for ax in (a, b):
    ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout()
fig.savefig(OUTPNG, dpi=180)
print('wrote', OUTPNG)
