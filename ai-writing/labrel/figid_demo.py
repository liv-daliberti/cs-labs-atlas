"""I2b "guess the lab" demo and lab-fingerprint gallery (site data), from per-figure embeddings (figid_feat.py) and open-licence copies only.
  plan    choose groups of 6-8 labs per subfield, grouped-CV image probe (held-out authors), the demo papers, the gallery labs/figures; write
          site/demo_plan.json (+ site/thumb_request.json). Licence: reader export 'host' copies with an explicit CC / public-domain licence whose stored PDF is the
          licensed file (file name = sha256); ND licences are left out when avoidable.
  thumbs  render the requested figures (figid_thumbs.py) -> site/thumbs/*.webp (only place images are written)
  build   merge into site/demo.json and site/gallery.json
usage: figid_demo.py plan|thumbs|build"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import atlas_paths as P  # noqa: E402
import figid as F  # noqa: E402
import figid_fig as G  # noqa: E402

SITE = F.OUT / 'site'
ND = {'cc-by-nd', 'cc-by-nc-nd'}
GROUP = 8
NDEMO_PER_GROUP = 9
EARLY, LATE = range(2016, 2020), range(2021, 2026)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=float), flush=True)


def components(sub):
    """connected components of papers that share an author (PI-like authors dropped), within a lab; returns array of component ids."""
    comp = np.arange(len(sub))

    def find(x):
        while comp[x] != x:
            comp[x] = comp[comp[x]]
            x = comp[x]
        return x
    for _, g in sub.groupby('lab'):
        seen = {}
        for i, au in zip(g.index, g['authors_x']):
            for a in au:
                if a in seen:
                    comp[find(i)] = find(seen[a])
                else:
                    seen[a] = i
    return np.array([find(i) for i in range(len(sub))])


def cv_proba(Z, y, comp, nclass, folds=5, C=10.0, seed=1):
    from sklearn.linear_model import LogisticRegression
    rng = np.random.default_rng(seed)
    uc = np.unique(comp)
    fm = dict(zip(uc, rng.integers(0, folds, len(uc))))
    fold = np.array([fm[c] for c in comp])
    P_ = np.zeros((len(y), nclass))
    for f in range(folds):
        tr, te = fold != f, fold == f
        if len(np.unique(y[tr])) < nclass:
            P_[te] = 1.0 / nclass
            continue
        clf = LogisticRegression(C=C, max_iter=500).fit(Z[tr], y[tr])
        P_[te] = clf.predict_proba(Z[te])
    return P_


def names(labs):
    out, sch = {}, {}
    for s in sorted({l.split('::')[0] for l in labs}):
        d = json.loads((Path(P.school_dir(s)) / 'school.json').read_text())
        sch[s] = d['name']
    for l in labs:
        s, pi = l.split('::', 1)
        out[l] = dict(lab_key=l, lab=f'{pi} research group', pi=pi, school=sch[s], school_id=s)
    return out


def figure_choice(df, E, lab_cent, k, lab, n, rng, prefer_centroid=False):
    """up to n figure rows of paper k: text-free crops with a usable size; largest page share first (demo) or closest to the lab centroid (gallery)."""
    f = df[(df['k'] == k) & (df['caps'] == 0) & (df['paras'] == 0) & (df['words'] <= 60) & (df['page_share'] >= 0.03)]
    if len(f) == 0:
        return []
    if prefer_centroid:
        sims = np.asarray(E[f.index.to_numpy()], np.float32) @ lab_cent[lab]
        f = f.assign(score=sims).sort_values('score', ascending=False)
    else:
        f = f.sort_values('page_share', ascending=False)
    f = f.drop_duplicates('page') if len(f) > n else f
    return f.head(n)


def cmd_plan(a):
    SITE.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261212)
    df, er, ec = G.load_fig()
    sub, X = G.base_sub()
    kk, M = G.paper_means(df, ec)
    sub, X2 = G.with_space(sub, X, 'imgc', kk, M, other=())
    Z = X2['imgc']
    sub['comp'] = components(sub)
    nfig = df[(df['caps'] == 0) & (df['paras'] == 0) & (df['words'] <= 60) & (df['page_share'] >= 0.03)].groupby('k').size()
    sub['usable_figs'] = sub['k'].map(nfig).fillna(0).astype(int)
    pdfmap = pd.read_parquet(F.OUT / 'sample.parquet').set_index('k')['pdf'].to_dict()
    sub['pdf'] = sub['k'].map(pdfmap)
    sub['lic_ok'] = sub['license'].notna() & ~sub['license'].isin(ND) & np.array([isinstance(s, str) and s in p for s, p in zip(sub['sha256'], sub['pdf'])]) & (sub['usable_figs'] >= 2)
    log(papers=len(sub), licensed_ok=int(sub['lic_ok'].sum()))
    lab_cent = {}
    for l, g in sub.groupby('lab'):
        c = Z[g.index.to_numpy()].sum(0)
        lab_cent[l] = c / max(np.linalg.norm(c), 1e-12)
    # ---- demo groups
    groups, demo = [], []
    by_sf = sub[sub['subfield'].notna()].groupby('subfield')
    cands = []
    for sf, g in by_sf:
        c = g.groupby('lab').size()
        labs = c[c >= 12].index
        lic = g[g['lic_ok'] & g['lab'].isin(labs)].groupby('lab').size()
        lic = lic[lic >= 3].sort_values(ascending=False)
        if len(lic) >= 6:
            cands.append((sf, lic))
    cands.sort(key=lambda t: -len(t[1]))
    for sf, lic in cands[:7]:
        pick, per_school = [], {}
        for lab in lic.index:
            sc_ = lab.split('::')[0]
            if per_school.get(sc_, 0) < 2:
                pick.append(lab)
                per_school[sc_] = per_school.get(sc_, 0) + 1
            if len(pick) == GROUP:
                break
        if len(pick) < 6:
            continue
        g = sub[(sub['subfield'] == sf) & sub['lab'].isin(pick)]
        yv = pd.Categorical(g['lab'], categories=pick).codes
        pr = cv_proba(Z[g.index.to_numpy()], yv, g['comp'].to_numpy(), len(pick))
        acc = float((pr.argmax(1) == yv).mean())
        log(subfield=sf, labs=len(pick), papers=len(g), top1=round(acc, 3), chance=round(1 / len(pick), 3))
        groups.append(dict(subfield=sf, labs=pick, papers=int(len(g)), top1=acc, chance=1 / len(pick)))
        gg = g.assign(pos=np.arange(len(g)))
        el = gg[gg['lic_ok']].sample(frac=1, random_state=int(rng.integers(1e9)))
        chosen, cnt = [], {}
        for r in el.itertuples():
            if cnt.get(r.lab, 0) < 2 and len(chosen) < NDEMO_PER_GROUP:
                chosen.append(r)
                cnt[r.lab] = cnt.get(r.lab, 0) + 1
        for r in chosen:
            p = pr[r.pos]
            order = np.argsort(-p)[:5]
            figs = figure_choice(df, ec, lab_cent, r.k, r.lab, 4, rng)
            demo.append(dict(k=r.k, group=sf, year=int(r.year), true_lab=r.lab, top5=[dict(lab=pick[i], p=round(float(p[i]), 4)) for i in order],
                             correct=bool(pick[int(order[0])] == r.lab), rank_of_true=int(np.argsort(np.argsort(-p))[pick.index(r.lab)] + 1),
                             license=r.license, source_url=r.source_url, title=r.title_r, pdf=r.pdf, sha256=r.sha256, fig_idx=[int(i) for i in figs['idx']] if len(figs) else []))
    # ---- gallery: large probe across labs with >= 25 sample papers
    cnt = sub.groupby('lab').size()
    big = cnt[cnt >= 25].index
    g = sub[sub['lab'].isin(big)]
    yv = pd.Categorical(g['lab'], categories=big).codes
    pr = cv_proba(Z[g.index.to_numpy()], yv, g['comp'].to_numpy(), len(big), C=10.0)
    ptrue = pr[np.arange(len(g)), yv]
    g = g.assign(ptrue=ptrue, top1=(pr.argmax(1) == yv))
    log(gallery_labs=len(big), top1=round(float(g['top1'].mean()), 3), chance=round(1 / len(big), 3))
    cand = g[g['lic_ok']]
    gal = []
    for lab, h in cand.groupby('lab'):
        e, l = h[h['year'].isin(list(EARLY))], h[h['year'].isin(list(LATE))]
        if len(e) >= 3 and len(l) >= 3:
            gal.append((lab, float(pd.concat([e.nlargest(4, 'ptrue'), l.nlargest(4, 'ptrue')])['ptrue'].mean()), h))
    gal.sort(key=lambda t: -t[1])
    chosen_labs, used_sf, used_sc = [], {}, {}
    for lab, sc_, h in gal:
        sf = h['subfield'].mode().iloc[0] if h['subfield'].notna().any() else 'none'
        s = lab.split('::')[0]
        if used_sf.get(sf, 0) >= 2 or used_sc.get(s, 0) >= 2:
            continue
        chosen_labs.append((lab, sc_, h))
        used_sf[sf] = used_sf.get(sf, 0) + 1
        used_sc[s] = used_sc.get(s, 0) + 1
        if len(chosen_labs) == 6:
            break
    gallery, req = [], []
    for lab, sc_, h in chosen_labs:
        items = []
        for per, yrs in (('early', EARLY), ('late', LATE)):
            hh = h[h['year'].isin(list(yrs))].nlargest(4, 'ptrue')
            for r in hh.itertuples():
                f = figure_choice(df, ec, lab_cent, r.k, lab, 1, rng, prefer_centroid=True)
                if len(f):
                    items.append(dict(period=per, k=r.k, year=int(r.year), idx=int(f['idx'].iloc[0]), p_true=round(float(r.ptrue), 4), license=r.license, source_url=r.source_url,
                                      title=r.title_r, pdf=r.pdf, sha256=r.sha256))
        gallery.append(dict(lab=lab, mean_p_true=sc_, items=items, lab_top1=float(g.loc[g['lab'] == lab, 'top1'].mean())))
    for d in demo:
        for i in d['fig_idx']:
            req.append(dict(k=d['k'], idx=i, name=f"d_{d['k']}_{i}", pdf=d['pdf'], sha256=d['sha256'], license=d['license']))
    for gl in gallery:
        for it in gl['items']:
            req.append(dict(k=it['k'], idx=it['idx'], name=f"g_{it['k']}_{it['idx']}", pdf=it['pdf'], sha256=it['sha256'], license=it['license']))
    seen, req2 = set(), []
    for r in req:
        if r['name'] not in seen:
            seen.add(r['name'])
            req2.append(r)
    (SITE / 'demo_plan.json').write_text(json.dumps(dict(groups=groups, demo=demo, gallery=gallery, probe_top1_large=float(g['top1'].mean())), indent=1, default=float))
    (SITE / 'thumb_request.json').write_text(json.dumps(req2, indent=1))
    log(demo=len(demo), gallery_labs=len(gallery), thumbs=len(req2))


def cmd_thumbs(a):
    req = json.loads((SITE / 'thumb_request.json').read_text())
    assert len(req) <= 250, len(req)
    r = subprocess.run([sys.executable, str(HERE / 'figid_thumbs.py'), str(SITE / 'thumb_request.json'), str(SITE / 'thumbs')], capture_output=True, text=True)
    print(r.stdout[-500:], r.stderr[-500:])


def cmd_build(a):
    plan = json.loads((SITE / 'demo_plan.json').read_text())
    written = {w['name']: w for w in json.loads((SITE / 'thumbs' / '_written.json').read_text())}
    labs = set()
    for d in plan['demo']:
        labs |= {d['true_lab']} | {t['lab'] for t in d['top5']}
    for gl in plan['gallery']:
        labs.add(gl['lab'])
    for g in plan['groups']:
        labs |= set(g['labs'])
    nm = names(sorted(labs))
    demo = []
    for d in plan['demo']:
        th = [dict(file=f"thumbs/d_{d['k']}_{i}.webp", w=written[f"d_{d['k']}_{i}"]['w'], h=written[f"d_{d['k']}_{i}"]['h'], license=d['license'], source_url=d['source_url'])
              for i in d['fig_idx'] if f"d_{d['k']}_{i}" in written]
        if not th:
            continue
        demo.append(dict(id=d['k'], group=d['group'], year=d['year'], title=d['title'], true_lab=d['true_lab'], correct=d['correct'], rank_of_true=d['rank_of_true'],
                         top5=[dict(lab=t['lab'], p=t['p']) for t in d['top5']], license=d['license'], source_url=d['source_url'], thumbnails=th))
    groups = [dict(subfield=g['subfield'], labs=g['labs'], held_out_top1=g['top1'], chance=g['chance'], papers=g['papers']) for g in plan['groups']]
    out = dict(note='Held-out predictions of an image-only logistic-regression probe (DINOv2 crop embeddings), 5-fold CV with papers of one author cluster held out together. '
                    'Only open-licence papers (CC BY/BY-SA/BY-NC/BY-NC-SA, CC0, public domain; ND licences left out) carry thumbnails.',
               labs={l: nm[l] for l in sorted(labs)}, groups=groups, papers=demo)
    (SITE / 'demo.json').write_text(json.dumps(out, indent=1))
    gal = []
    for gl in plan['gallery']:
        its = []
        for it in gl['items']:
            n = f"g_{it['k']}_{it['idx']}"
            if n in written:
                its.append(dict(period=it['period'], year=it['year'], file=f'thumbs/{n}.webp', w=written[n]['w'], h=written[n]['h'], p_true=it['p_true'], title=it['title'],
                                license=it['license'], source_url=it['source_url']))
        gal.append(dict(**nm[gl['lab']], lab_key=gl['lab'], mean_p_true_selected=gl['mean_p_true'], lab_top1_heldout=gl['lab_top1'], items=its))
    (SITE / 'gallery.json').write_text(json.dumps(dict(note='Selected by the probe held-out probability of the true lab, not by eye. Same licence rules.', labs=gal), indent=1))
    log(demo=len(demo), gallery=[(g['lab_key'], len(g['items'])) for g in gal])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'thumbs', 'build'])
    a = ap.parse_args()
    {'plan': cmd_plan, 'thumbs': cmd_thumbs, 'build': cmd_build}[a.cmd](a)
