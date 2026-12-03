"""L-code: the software layer of the layer ladder (owner 2026-12-01). Reuses ladder.py unchanged: its 5% document-frequency rule, own-lab and other-lab
Jaccard distances, lab-SD standardisation and the fits (post, topic FE, placebo; lab-clustered intervals).

Layers built here (item sets keyed by paper_id):
  code_deps   packages in the dependency manifests of the paper's own repository at the last commit <= paper date + 3 months   (needs codedeps_fetch.py)
  sw_named    software named in the paper's full text (dictionary scan, codedeps_sw.py): a proxy that exists for every paper with a full text

  codedeps.py run [--layers sw_named code_deps] [--common]     -> OUT/codedeps.json
Also in codedeps.json: coverage of the code-release indicator by year / field / AI band, the dose fit of the indicator itself, stack concentration by
year (HHI of package shares and shares of papers using key packages, equal-size draws per year), the items the 5% rule drops.
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import extras as X  # noqa: E402
import ladder as L  # noqa: E402

OUT = LR.OUT / 'codedeps'
DB = OUT / 'repos.sqlite'
KEYS = ['torch', 'tensorflow', 'jax', 'transformers', 'vllm', 'openai', 'openai-api', 'langchain', 'peft', 'deepspeed', 'numpy', 'scikit-learn', 'gym', 'cuda', 'llama', 'gpt4']
DRAWS, DRAW_N = 200, 1500


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def paper_flags(pl):
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    chosen = {r[0] for r in con.execute('select k from own where chosen=1')}
    anyl = {r[0] for r in con.execute('select distinct k from own')}
    con.close()
    pp = pl.drop_duplicates('k').copy()
    pp['code'] = pp['k'].isin(chosen).astype(float)
    pp['anylink'] = pp['k'].isin(anyl).astype(float)
    return pp, chosen


def coverage(pl):
    pp, _ = paper_flags(pl)
    pp = pp[pp['ai_share_main'].notna()]
    pp['band'] = pd.cut(pp['ai_share_main'], [-1, 0, 0.1, 0.25, 1.01], labels=['0', '(0,10)', '[10,25)', '>=25'])
    res = dict(papers=int(len(pp)), code_share=float(pp['code'].mean()),
               by_year={int(y): dict(n=int(len(g)), code=float(g['code'].mean())) for y, g in pp.groupby('year')},
               by_band={str(b): dict(n=int(len(g)), code=float(g['code'].mean())) for b, g in pp.groupby('band', observed=True)},
               by_field={str(f): dict(n=int(len(g)), code=float(g['code'].mean())) for f, g in pp.groupby('field') if len(g) >= 500},
               by_year_band={f'{int(y)}|{b}': dict(n=int(len(g)), code=float(g['code'].mean())) for (y, b), g in pp[pp['year'] >= 2019].groupby(['year', 'band'], observed=True)})
    d = pl.merge(pp[['k', 'code']], on='k', how='left')
    d['code'] = d['code'].astype(float)
    res['release_dose'] = dict(note='y = 1 if the paper has an own-code repository link; linear probability, per +10 AI points, weights 1/n_labs, SE on lab',
                               post=X.fit(d, 'code', X.POST), topic_fe=X.fit(d, 'code', X.POST, fe=('lab', 'topic_id')), placebo=X.fit(d, 'code', X.PLAC),
                               post_year_fe_only=X.fit(d, 'code', X.POST, fe=('year',)))
    # within the code-linked-or-ML-heavy subset the dose fit is also reported by field group
    for f, g in pp.groupby('field'):
        if len(g) >= 3000:
            dd = d[d['k'].isin(g['k'])]
            res['release_dose'].setdefault('by_field', {})[str(f)] = X.fit(dd, 'code', X.POST, min_rows=300, min_labs=20)
    return res


def sets_sw():
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    k2p = LR.papers().set_index('k')['paper_id']
    s = {}
    for k, pkg in con.execute('select k, pkg from sw'):
        if k in k2p.index:
            s.setdefault(k2p[k], set()).add(pkg)
    return s


def sets_deps():
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    ok = {(o, r) for o, r in con.execute("select owner, repo from fetch where status='ok'")}
    k2p = LR.papers().set_index('k')['paper_id']
    rep = {}
    for o, r, pkg in con.execute('select owner, repo, pkg from deps'):
        rep.setdefault((o, r), set()).add(pkg)
    flag = {(o, r): f for o, r, f in con.execute('select owner, repo, earliest_flag from fetch')}
    s = {}
    kk = {}
    for k, o, r in con.execute('select k, owner, repo from own where chosen=1'):
        kk.setdefault((o, r), []).append(k)
    for key, pk in rep.items():
        for k in kk.get(key, []):
            if k in k2p.index and key in ok:
                s[k2p[k]] = set(pk)
    return s, int(sum(1 for v in flag.values() if v and v & 1)), len(ok)


def concentration(sets, pl):
    """per year: HHI of package shares and share of papers using each key package, mean over DRAWS equal-size samples (kNN-style pool size effects are removed)."""
    yr = pl.drop_duplicates('paper_id').set_index('paper_id')['year']
    ids = pd.Series({p: yr.get(p) for p in sets}).dropna().astype(int)
    n = min(int((ids == y).sum()) for y in range(2019, 2026))
    n = min(n, DRAW_N)
    rng = np.random.default_rng(20261202)
    out = dict(draw_n=n, draws=DRAWS, years={})
    for y in range(2016, 2026):
        pid = ids.index[ids == y].to_numpy()
        if len(pid) < n:
            continue
        hh, sh, tot = [], {k: [] for k in KEYS}, {}
        for _ in range(DRAWS):
            ch = rng.choice(pid, n, replace=False)
            cnt = {}
            for p in ch:
                for t in sets[p]:
                    cnt[t] = cnt.get(t, 0) + 1
            for t, v in cnt.items():
                tot[t] = tot.get(t, 0) + v / n
            c = np.array(list(cnt.values()), float)
            hh.append(float(((c / c.sum()) ** 2).sum()))
            for k in KEYS:
                sh[k].append(cnt.get(k, 0) / n)
        out['years'][y] = dict(papers=int(len(pid)), hhi=float(np.mean(hh)), hhi_lo=float(np.percentile(hh, 2.5)), hhi_hi=float(np.percentile(hh, 97.5)),
                               key_share={k: float(np.mean(v)) for k, v in sh.items() if np.mean(v) > 0},
                               top={t: float(v / DRAWS) for t, v in sorted(tot.items(), key=lambda x: -x[1])[:15]})
    return out


def manifest_coverage(pl):
    """Who has a dependency manifest at all: among papers whose own repository was fetched (status ok) by year, field, AI band; the dose fit of 'has parsed dependencies'."""
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    fet = {(o, r): (json.loads(m), f) for o, r, m, f in con.execute("select owner, repo, manifests, earliest_flag from fetch where status='ok'")}
    gone = {(o, r) for o, r in con.execute("select owner, repo from fetch where status != 'ok'")}
    has_dep = {(o, r) for (o, r), in [((o, r),) for o, r in con.execute('select distinct owner, repo from deps')]}
    rows = []
    for k, o, r in con.execute('select k, owner, repo from own where chosen=1'):
        if (o, r) in fet:
            m, f = fet[(o, r)]
            rows.append(dict(k=k, fetched=1.0, any_manifest=float(bool(m)), has_deps=float((o, r) in has_dep), earliest=float(bool(f and f & 1))))
        elif (o, r) in gone:
            rows.append(dict(k=k, fetched=0.0, any_manifest=np.nan, has_deps=np.nan, earliest=np.nan))
    t = pd.DataFrame(rows)
    pp = pl.drop_duplicates('k')[['k', 'year', 'ai_share_main', 'field']].merge(t, on='k')
    pp = pp[pp['fetched'] == 1.0]
    pp['band'] = pd.cut(pp['ai_share_main'], [-1, 0, 0.1, 0.25, 1.01], labels=['0', '(0,10)', '[10,25)', '>=25'])
    out = dict(papers_fetched=int(len(pp)), repos_gone_or_blocked=int(len(gone)), has_deps=float(pp['has_deps'].mean()), any_manifest=float(pp['any_manifest'].mean()),
               earliest_commit_used=float(pp['earliest'].mean()),
               by_year={int(y): dict(n=int(len(g)), has_deps=float(g['has_deps'].mean())) for y, g in pp.groupby('year')},
               by_band={str(b): dict(n=int(len(g)), has_deps=float(g['has_deps'].mean())) for b, g in pp.groupby('band', observed=True)},
               by_field={str(f): dict(n=int(len(g)), has_deps=float(g['has_deps'].mean())) for f, g in pp.groupby('field') if len(g) >= 150})
    d = pl.merge(pp[['k', 'has_deps']], on='k', how='inner')
    out['dose_has_deps'] = dict(post=X.fit(d, 'has_deps', X.POST, min_rows=200, min_labs=20), topic_fe=X.fit(d, 'has_deps', X.POST, fe=('lab', 'topic_id'), min_rows=200, min_labs=20),
                                year_fe_only=X.fit(d, 'has_deps', X.POST, fe=('year',), min_rows=200, min_labs=20))
    return out


def ipw_fits(pl, cols, sets):
    """Refit the layer's dose estimates with weights x N(own-code papers in the lab-year) / n(papers in the layer sample in the lab-year): reweights to the full own-code population."""
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    chosen = {r[0] for r in con.execute('select k from own where chosen=1')}
    con.close()
    own = pl[pl['k'].isin(chosen)].groupby(['lab', 'year']).size().rename('N')
    have = pl[pl['paper_id'].isin(sets.keys())].groupby(['lab', 'year']).size().rename('n')
    ww = pl.join(own, on=['lab', 'year']).join(have, on=['lab', 'year'])
    ipw = (ww['N'] / ww['n']).fillna(1.0).clip(upper=50)
    dd = pl.copy(); dd['w'] = dd['w'] * ipw.to_numpy()
    dd['z_own'] = cols['z_own'].to_numpy(); dd['z_oth'] = cols['z_oth'].to_numpy()
    return dict(own_lab=L.fits(dd, 'z_own'), other_labs=L.fits(dd, 'z_oth'), note='weights x N(own-code papers)/n(in layer) per lab-year, capped at 50')


def run_layer(name, sets, pl, min_items):
    L.LAYERS.append(name); L.MIN_ITEMS[name] = min_items
    cnt = {}
    for v in sets.values():
        for t in v:
            cnt[t] = cnt.get(t, 0) + 1
    n = len(sets)
    dropped = sorted(((t, c / n) for t, c in cnt.items() if c > L.MAX_DF * n), key=lambda x: -x[1])
    s = L._filter({name: sets})[name]
    res, cols = L._layer(pl, s)
    res.update(items_total=len(cnt), dropped_items=[dict(item=t, df=float(f)) for t, f in dropped[:40]], dropped_n=len(dropped), papers_before_filter=n,
               concentration=concentration(sets, pl))
    return res, cols


def cmd_run(a):
    OUT.mkdir(parents=True, exist_ok=True)
    pl = X.paper_labs()
    f = OUT / 'codedeps.json'
    res = json.loads(f.read_text()) if f.exists() else {}
    res['generated'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    res['coverage'] = coverage(pl); log(coverage=res['coverage']['release_dose']['post'])
    res.setdefault('layers', {}); cols = {}
    for name in a.layers:
        if name == 'sw_named':
            sets = sets_sw(); extra = {}
        else:
            sets, early, nrepo = sets_deps(); extra = dict(repos_ok=nrepo, earliest_commit_flagged=early)
        if len(sets) < 500:
            res['layers'][name] = dict(skipped=f'only {len(sets)} papers with item sets', **extra); continue
        r, cols[name] = run_layer(name, sets, pl, 2 if name == 'code_deps' else 2)
        r.update(extra); res['layers'][name] = r
        if name == 'code_deps':
            r['manifest_coverage'] = manifest_coverage(pl)
            r['reweighted_to_own_code_population'] = ipw_fits(pl, cols[name], L._filter({name: sets})[name])
        log(layer=name, own=X.b(r['own_lab']['post']), other=X.b(r['other_labs']['post']), other_topic=X.b(r['other_labs']['topic_fe']), placebo=X.b(r['other_labs']['placebo']))
    if a.common and cols:
        # the words layer needs the abstracts of every paper and is the slow one: skipped here, so this common sample is software x concepts x methods x references
        L._words = lambda *a, **k: {}
        used = [n for n in L.COMMON if n != 'words']
        sets = L.item_sets()
        base = {n: L._layer(pl, sets[n])[1] for n in used}
        for name, c in cols.items():
            ok = np.ones(len(pl), bool)
            for n in used:
                ok &= base[n]['z_own'].notna().to_numpy() & base[n]['z_oth'].notna().to_numpy()
            ok &= c['z_own'].notna().to_numpy() & c['z_oth'].notna().to_numpy()
            cs = dict(layers=used + [name], rows=int(ok.sum()), papers=int(pl.loc[ok, 'paper_id'].nunique()), fits={})
            for n, cc in list(base.items()) + [(name, c)]:
                dd = pl[ok].copy(); dd['z_own'] = cc['z_own'][ok].to_numpy(); dd['z_oth'] = cc['z_oth'][ok].to_numpy()
                cs['fits'][n] = dict(own_lab=L.fits(dd, 'z_own'), other_labs=L.fits(dd, 'z_oth'))
                log(common=n, own=X.b(cs['fits'][n]['own_lab']['post']), other=X.b(cs['fits'][n]['other_labs']['post']))
            res['layers'][name]['common_sample'] = cs
        if len(cols) > 1:      # one sample with every layer built here (software named x manifest dependencies x concepts x methods x references)
            ok = np.ones(len(pl), bool)
            allc = dict(base, **cols)
            for cc in allc.values():
                ok &= cc['z_own'].notna().to_numpy() & cc['z_oth'].notna().to_numpy()
            cs = dict(layers=list(allc), rows=int(ok.sum()), papers=int(pl.loc[ok, 'paper_id'].nunique()), fits={})
            for n, cc in allc.items():
                dd = pl[ok].copy(); dd['z_own'] = cc['z_own'][ok].to_numpy(); dd['z_oth'] = cc['z_oth'][ok].to_numpy()
                cs['fits'][n] = dict(own_lab=L.fits(dd, 'z_own'), other_labs=L.fits(dd, 'z_oth'))
            res['common_all'] = cs
    f.write_text(json.dumps(res, indent=1, default=float))
    log(wrote=str(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--layers', nargs='+', default=['sw_named', 'code_deps'], choices=['sw_named', 'code_deps'])
    ap.add_argument('--common', action='store_true')
    a = ap.parse_args()
    cmd_run(a)


if __name__ == '__main__':
    main()
