"""Papers on Wikipedia's map of research, version 2 (owner 2026-12-01: "improve our wikipedia <-> research finding ... robust it ... better + clearer").

Version 1 (wiki.py) matched papers against all 6M article leads: only 24% of matches were research concepts (the rest products, projects, events)
and a few "hub" articles sat near thousands of unrelated papers. Version 2:
  concepts   the candidate map = OpenAlex's 65,026 research concepts, each a Wikipedia article with a level (0-5) and ancestors in a hierarchy;
             mapped to article ids by title, then through the redirect dump
  match      GPU: papers (Qwen3-0.6B abstract vectors) against the concept articles' lead vectors (same model and text form), scored by CSLS
             (2 cos - r_paper - r_article, r = mean cosine to the 10 nearest of the other side): the standard hubness correction; top K kept
  oatags     OpenAlex's own concept tags of every lab paper (works snapshot, score >= 0.3, level >= 2) -> an independent check of the matching
  validate   precision@5 / recall of v1 and v2 against the OpenAlex tags; hub statistics; a 30-paper readable sample
  graph      links among concept articles (pagelinks dump, both directions) + parent-child edges of the hierarchy
  measures   per paper-lab row: E1 (Jaccard distance from the lab's 2016-2022 concept profile; hierarchy distance), E2 (Jaccard and hierarchy
             distance to the k nearest same-year papers of other labs), concept generality (mean level), concept conventionality; fits with
             lab + year FE, topic FE and placebos; concepts whose use rises with AI share (within year) -> OUT/wiki2/wiki2.json
  wiki2.py concepts | match | oatags_chunk I | oatags_merge | validate | graph | measures
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'embeddings'))
import labrel as LR  # noqa: E402
import wiki as W1  # noqa: E402

# WIKI_MAP selects the map directory: wiki2 (symmetric Qwen3-Embedding-0.6B, the default) or wiki3 (owner 2026-12-01: instructed
# Qwen3-Embedding-4B retrieval + CSLS; stages embed4b / match4b). Every later stage reads and writes OUT, so it reruns unchanged on either map.
MAP = os.environ.get('WIKI_MAP', 'wiki2')
OUT = LR.OUT / MAP
CONCEPTS = Path('/n/fs/resemble/homogenizing-science/external/openalex-concepts/concepts.parquet')
K, CSLS_K, TAG_MIN, MIN_LEVEL = 10, 10, 0.3, 2
rng = np.random.default_rng(20261201)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def slug(t):
    from urllib.parse import unquote
    return unquote(str(t)).replace('_', ' ').strip().lower()


def cmd_concepts(a):
    """OpenAlex concepts -> Wikipedia article ids of the text dump (title, else through the redirect dump)."""
    C = pd.read_parquet(CONCEPTS)
    leads = pd.concat([pd.read_parquet(f, columns=['id', 'title']) for f in sorted((W1.OUT / 'leads').glob('lead-*.parquet'))])
    by_title = dict(zip(leads['title'].str.lower(), leads['id']))
    C['art'] = C['wikipedia'].map(lambda w: by_title.get(slug(w)))
    miss = C['art'].isna()
    log(direct=int((~miss).sum()), missing=int(miss.sum()))
    # redirects: a concept slug that is a redirect page in the dump -> its target title -> a lead
    want = {slug(w).replace(' ', '_').encode() for w in C.loc[miss, 'wikipedia']}
    pid_of = {}
    for pid, ns, title, isr in W1.rows('page'):
        if ns == b'0' and isr == b'1' and title.lower() in want:
            pid_of[int(pid)] = title.lower()
    tgt = {}
    for fr, ns, title in W1.rows('redirect'):
        if int(fr) in pid_of and ns == b'0':
            tgt[pid_of[int(fr)].decode()] = title.decode().replace('_', ' ').lower()
    C.loc[miss, 'art'] = C.loc[miss, 'wikipedia'].map(lambda w: by_title.get(tgt.get(slug(w).replace(' ', '_'), ''), None))
    C['art'] = C['art'].astype('Int64')
    OUT.mkdir(parents=True, exist_ok=True)
    C.to_parquet(OUT / 'concepts_mapped.parquet', index=False)
    log(mapped=int(C['art'].notna().sum()), of=len(C), by_level=C[C['art'].notna()].groupby('level').size().to_dict())


def cmd_match(a):
    import torch
    import emb_load as L
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet').dropna(subset=['art'])
    want = set(C['art'].astype('int64'))
    aid, AX = [], []
    for f in sorted((W1.OUT / 'vec').glob('vec-*.npz')):
        z = np.load(f); m = np.isin(z['ids'], list(want))
        aid.append(z['ids'][m]); AX.append(z['X'][m])
    aid = np.concatenate(aid)
    store = W1.MODEL + ('__allai' if a.vectors == 'allai' else '')      # allai: the AI-rewritten abstracts (wording control)
    ids, M, _ = L.vectors(store, 'abstract')
    # each side centred on its own mean before cosine (papers and article leads are different text kinds; their shared mean direction
    # made a few generic leads near-universal neighbours even after CSLS), then unit length
    A = torch.tensor(np.concatenate(AX).astype(np.float32)).cuda(); A = torch.nn.functional.normalize(A - A.mean(0, keepdim=True), dim=1)
    P = torch.tensor(np.asarray(M, np.float32)).cuda(); P = torch.nn.functional.normalize(P - P.mean(0, keepdim=True), dim=1)
    log(papers=len(ids), concept_articles=len(aid))
    # r_article: mean cosine of each article to its CSLS_K nearest papers; r_paper: to its CSLS_K nearest articles
    r_a = torch.full((len(aid),), -1.0, device='cuda'); topA = torch.full((len(aid), CSLS_K), -2.0, device='cuda')
    r_p = torch.empty(len(ids), device='cuda')
    for s in range(0, len(ids), 4096):
        S = P[s:s + 4096] @ A.T
        r_p[s:s + 4096] = S.topk(CSLS_K, dim=1).values.mean(1)
        v = S.topk(min(CSLS_K, S.shape[0]), dim=0).values.T
        topA = torch.cat([topA, v], 1).topk(CSLS_K, dim=1).values
    r_a = topA.mean(1)
    rows = []
    for s in range(0, len(ids), 4096):
        S = P[s:s + 4096] @ A.T
        csls = 2 * S - r_p[s:s + 4096, None] - r_a[None, :]
        v, j = csls.topk(K, dim=1); cs = S.gather(1, j)
        rows.append((np.repeat(np.arange(s, s + len(v)), K), aid[j.cpu().numpy()].ravel(), v.cpu().numpy().ravel(), cs.cpu().numpy().ravel()))
    pi = np.concatenate([r[0] for r in rows])
    df = pd.DataFrame(dict(paper_id=np.array(ids)[pi], art=np.concatenate([r[1] for r in rows]), csls=np.concatenate([r[2] for r in rows]),
                           cos=np.concatenate([r[3] for r in rows]), rank=np.tile(np.arange(K), len(pi) // K)))
    df = df.merge(C[['art', 'cid', 'name', 'level']].astype({'art': 'int64'}), on='art', how='left')
    df.to_parquet(OUT / ('match_allai.parquet' if a.vectors == 'allai' else 'match.parquet'), index=False)
    u = df.groupby('art').size()
    log(papers=len(ids), concepts_used=int(df['art'].nunique()), max_papers_one_concept=int(u.max()), top20_share=float(u.nlargest(20).sum() / len(df)))


def cmd_oatags_chunk(a):
    """OpenAlex's own concept tags (works snapshot, streamed as absfill.py) for every lab paper with an OpenAlex id."""
    sys.path.insert(0, str(HERE.parent / 'entropy32'))
    import absfill as AF
    import oa_snapshot as OA
    (OUT / 'oatags').mkdir(parents=True, exist_ok=True)
    dest = OUT / 'oatags' / f'tags-{a.i:03d}.parquet'
    if dest.exists():
        log(chunk=a.i, skipped='done'); return
    lat = pd.read_parquet(LR.E32 / 'papers_latest.parquet', columns=['oa'])
    want = {int(x[1:]) for x in lat['oa'].dropna() if re.match(r'^W\d+$', x)}
    idrx = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
    rows = []
    for url, size, _ in AF.chunks()[a.i]:
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = idrx.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    for c in json.loads(line).get('concepts') or []:
                        pr.append((f'W{m.group(1).decode()}', c['id'].rsplit('/', 1)[-1], c.get('level'), c.get('score')))
                break
            except Exception as e:  # noqa: BLE001
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed: {url}')
        rows += pr
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows, columns=['k', 'cid', 'level', 'score']).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=a.i, tags=len(rows))


def cmd_oatags_merge(a):
    t = pd.concat([pd.read_parquet(f) for f in sorted((OUT / 'oatags').glob('tags-*.parquet'))])
    t.to_parquet(OUT / 'oatags.parquet', index=False)
    log(tags=len(t), papers=int(t['k'].nunique()))


def tag_sets(min_level=MIN_LEVEL):
    t = pd.read_parquet(OUT / 'oatags.parquet')
    t['k'] = t['k'].str.replace(r"^Wb'(\d+)'$", r'W\1', regex=True)   # the chunk writer stored the id's bytes repr (2026-12-01)
    t = t[(t['score'] >= TAG_MIN) & (t['level'] >= min_level)]
    k2p = LR.papers().set_index('k')['paper_id']
    t['paper_id'] = t['k'].map(k2p)
    return t.dropna(subset=['paper_id']).groupby('paper_id')['cid'].apply(set).to_dict()


def cmd_validate(a):
    """Agreement of the matching with OpenAlex's own tags (an independent classifier): of a paper's top-5 matched concepts, the share among its
    OpenAlex tags (precision@5), and of its tags the share found in our top 10 (recall@10). v1 is scored on the concept articles it hit."""
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet').dropna(subset=['art'])
    art2cid = dict(zip(C['art'].astype('int64'), C['cid']))
    tags = tag_sets()
    v2 = pd.read_parquet(OUT / 'match.parquet')
    v1 = pd.read_parquet(W1.OUT / 'match.parquet'); v1['cid'] = v1['art'].map(art2cid)
    res = {}
    runs = [('v1_all_articles', v1)]
    if (OUT / 'match_csls_only.parquet').exists():
        runs.append(('v2_csls_only', pd.read_parquet(OUT / 'match_csls_only.parquet')))
    runs.append(('v2_centred_csls', v2))
    for name, m in runs:
        top5 = m[m['rank'] < 5].groupby('paper_id')['cid'].apply(lambda s: [c for c in s if isinstance(c, str)])
        top10 = m.groupby('paper_id')['cid'].apply(lambda s: {c for c in s if isinstance(c, str)})
        p5, r10, n = [], [], 0
        for p, tg in tags.items():
            if p not in top5.index:
                continue
            n += 1
            t5 = top5[p]
            p5.append(sum(c in tg for c in t5) / 5.0)
            r10.append(len(tg & top10[p]) / len(tg))
        u = m.groupby('art').size()
        res[name] = dict(papers=n, precision_at5=float(np.mean(p5)), recall_at10=float(np.mean(r10)), concept_share_of_matches=float(m['cid'].notna().mean()),
                         max_papers_one_article=int(u.max()), top20_share=float(u.nlargest(20).sum() / len(m)))
        log(validate=name, **{k: round(v, 3) if isinstance(v, float) else v for k, v in res[name].items()})
    # random baseline: 5 random concepts of the same levels
    allc = C['cid'].to_numpy()
    rb = [sum(c in tg for c in rng.choice(allc, 5)) / 5 for tg in list(tags.values())[:20000]]
    res['random_baseline_precision_at5'] = float(np.mean(rb))
    # readable sample
    tx = __import__('sqlite3').connect(f'file:{LR.STUDY / "work" / "ai40-20261130" / "emb" / "texts.sqlite"}?mode=ro', uri=True)
    name_of = dict(zip(C['cid'], C['name']))
    sample = []
    for p in rng.choice(sorted(set(v2['paper_id']) & set(tags)), 30, replace=False):
        t = tx.execute('select title from abstracts where paper_id = ?', (p,)).fetchone()
        sample.append(dict(paper_id=p, title=t[0] if t else '', v2=list(v2[(v2['paper_id'] == p) & (v2['rank'] < 5)].sort_values('rank')['name']),
                           v1=[x for x in v1[(v1['paper_id'] == p) & (v1['rank'] < 5)].sort_values('rank')['art'].map(lambda a_: str(a_))],
                           openalex=sorted(name_of.get(c, c) for c in tags[p])[:8]))
    res['sample'] = sample
    (OUT / 'validate.json').write_text(json.dumps(res, indent=1, default=float))


def cmd_graph(a):
    """Undirected links among the mapped concept articles (pagelinks, through linktarget and redirects) + hierarchy parent-child edges."""
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet').dropna(subset=['art'])
    M = set(C['art'].astype('int64'))
    title_id = {}
    for pid, ns, title, isr in W1.rows('page'):
        if ns == b'0':
            title_id[title] = (int(pid), isr == b'1')
    redir = {}
    for fr, ns, title in W1.rows('redirect'):
        if ns == b'0':
            redir[int(fr)] = title
    def resolve(t):
        h = title_id.get(t)
        if not h:
            return None
        if h[1]:
            t2 = redir.get(h[0]); h = title_id.get(t2) if t2 else None
            return h[0] if h and not h[1] else None
        return h[0]
    lt = {int(l): resolve(t) for l, ns, t in W1.rows('linktarget') if ns == b'0'}
    lt = {l: p for l, p in lt.items() if p in M}
    src, dst = [], []
    for fr, fns, tid in W1.rows('pagelinks'):
        if fns == b'0':
            t = lt.get(int(tid))
            if t is not None and int(fr) in M and int(fr) != t:
                src.append(int(fr)); dst.append(t)
    cid2art = dict(zip(C['cid'], C['art'].astype('int64')))
    for cid, anc in zip(C['cid'], C['ancestors']):
        for p in json.loads(anc):
            if p in cid2art:
                src.append(cid2art[cid]); dst.append(cid2art[p])
    e = np.unique(np.sort(np.array([src, dst], dtype=np.int64).T, axis=1), axis=0)
    np.savez(OUT / 'graph.npz', src=e[:, 0], dst=e[:, 1])
    log(concept_articles=len(M), edges=len(e))


def cmd_style(a):
    """Wording-triggered concepts: on the same papers, concepts that our projection assigns far more often to the AI-rewritten abstract than to the
    original (rewritten share / original share >= RATIO, used by >= 0.2% of papers). Rewriting changes the wording, not the content, so a
    concept that the rewrite alone attracts is a wording concept. Also: of OpenAlex's tags, how many fall among them."""
    RATIO = 1.5
    o = concept_sets(pd.read_parquet(OUT / 'match.parquet')); r = concept_sets(pd.read_parquet(OUT / 'match_allai.parquet'))
    both = set(o) & set(r)
    co, cr = {}, {}
    for p in both:
        for c in o[p]:
            co[c] = co.get(c, 0) + 1
        for c in r[p]:
            cr[c] = cr.get(c, 0) + 1
    n = len(both)
    t = pd.DataFrame(dict(orig=pd.Series(co), rew=pd.Series(cr))).fillna(0) / n
    t = t[(t['orig'] >= 0.002) | (t['rew'] >= 0.002)]
    t['ratio'] = (t['rew'] + 1e-4) / (t['orig'] + 1e-4)
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet'); name = dict(zip(C['cid'], C['name']))
    drop = t[t['ratio'] >= RATIO].index.tolist()
    top = [dict(concept=name.get(c, c), orig=float(t.loc[c, 'orig']), rewritten=float(t.loc[c, 'rew']), ratio=float(t.loc[c, 'ratio'])) for c in t.sort_values('ratio', ascending=False).index[:40]]
    (OUT / 'style_concepts.json').write_text(json.dumps(dict(papers=n, ratio=RATIO, drop=drop, top=top), indent=1, default=float))
    log(papers=n, wording_concepts=len(drop), examples=[x['concept'] for x in top[:15]])


def consensus_sets(anc, level, max_meet=0.6):
    """OpenAlex's tags kept only where our independent projection (top-K concepts of the same paper) supports them: meet() <= max_meet, i.e. the
    same concept or a shared ancestor of level >= 2. Drops each method's own misfires (OpenAlex's word-triggered tags such as 'Key (lock)' from
    'key insights'; the projection's odd neighbours). Writes what was kept and dropped to consensus_report.json."""
    oa = tag_sets()
    pr = concept_sets(pd.read_parquet(OUT / 'match.parquet'))
    out, kept, dropped = {}, {}, {}
    for p, tg in oa.items():
        q = pr.get(p)
        if not q:
            continue
        ok = {t for t in tg if any(meet(t, c, anc, level) <= max_meet for c in q)}
        for t in tg:
            (kept if t in ok else dropped)[t] = (kept if t in ok else dropped).get(t, 0) + 1
        if ok:
            out[p] = ok
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet'); name = dict(zip(C['cid'], C['name']))
    rate = {t: dropped.get(t, 0) / (dropped.get(t, 0) + kept.get(t, 0)) for t in set(kept) | set(dropped) if kept.get(t, 0) + dropped.get(t, 0) >= 300}
    worst = sorted(rate, key=rate.get, reverse=True)[:30]; best = sorted(rate, key=rate.get)[:15]
    rep = dict(papers_with_tags=len(oa), papers_kept=len(out), tags=int(sum(kept.values()) + sum(dropped.values())), tags_kept=int(sum(kept.values())),
               most_dropped=[dict(concept=name.get(t, t), dropped_share=round(rate[t], 3), n=kept.get(t, 0) + dropped.get(t, 0)) for t in worst],
               most_kept=[dict(concept=name.get(t, t), dropped_share=round(rate[t], 3), n=kept.get(t, 0) + dropped.get(t, 0)) for t in best])
    (OUT / 'consensus_report.json').write_text(json.dumps(rep, indent=1))
    log(consensus_papers=len(out), tags_kept_share=round(rep['tags_kept'] / max(rep['tags'], 1), 3))
    return out


MAPPINGS = [   # page order; the first leads (null placebos)
    ('oatags', 'OpenAlex concept tags', "OpenAlex's own classifier tags each paper with concepts (level 2 or deeper, score 0.3 or more)"),
    ('', 'Our projection, original abstracts', 'each abstract matched to its 10 nearest concept articles (same embedding model for both, each side centred, hubness-corrected)'
     if MAP == 'wiki2' else 'each abstract matched to its 10 nearest concept articles by an instructed retrieval model (Qwen3-Embedding-4B: the abstract as a query, '
     'the article lead as a document), hubness-corrected'),
    ('allai', 'Our projection, AI-rewritten abstracts', 'the same projection after every abstract was rewritten by one model: wording is AI wording for every paper'),
    ('consensus', 'Both routes agree (strict)', 'OpenAlex tags kept only where the projection found the same concept; keeps {kept} of tags'),
]


def cmd_site(a):
    """The page section 'On Wikipedia's map of research' -> OUT/site.json: fits of the four mappings (concept overlap with other labs, own-lab
    drift; post, topic FE, placebo), validation, and the concepts gaining / losing share in AI-heavy papers. The concept table uses OpenAlex's tags
    but lists a concept only when our projection supports it in at least SUPPORT of its taggings, so word-triggered misfires ('Key (lock)' from
    'key insights') do not appear as findings."""
    SUPPORT, MIN_SHARE = 0.15, 0.004
    # OpenAlex no longer serves the concept hierarchy (ancestors are null in the snapshot and the API, checked 2026-12-01), so a concept's field
    # cannot be read off it; a Wikipedia title qualifier that names another field marks a same-word concept of that field ('Anomaly (physics)',
    # 'Key (lock)') and is left out of the table
    OK_QUAL = re.compile(r'\b(comput\w*|math\w*|statistics|machine learning|programming|software|algorithms?|graph theory|logic|data|networking|signal processing|optimi[sz]ation|engineering|cryptography|linguistics|probability|information theory)\b', re.I)
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet')
    anc = {c: set(json.loads(x)) for c, x in zip(C['cid'], C['ancestors'])}
    level = dict(zip(C['cid'], C['level'])); name = dict(zip(C['cid'], C['name']))
    maps = []
    for tag, label, how in MAPPINGS:
        f = OUT / f"wiki2{'_' + tag if tag else ''}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text())['fits']
        if '{kept}' in how:
            rep = json.loads((OUT / 'consensus_report.json').read_text())
            how = how.format(kept=f"{rep['tags_kept'] / max(rep['tags'], 1):.0%}")
        maps.append(dict(id=tag or 'projection', label=label, how=how, e2=d['z_e2_jac'], e1=d['z_e1_jac']))
    val = json.loads((OUT / 'validate.json').read_text())
    oa = tag_sets(); pr = concept_sets(pd.read_parquet(OUT / 'match.parquet'))
    lp = pd.read_parquet(OUT / 'measures_oatags.parquet', columns=['paper_id', 'year', 'ai_share_main']).drop_duplicates('paper_id')
    lp = lp[(lp['year'] >= LR.POST_FIRST) & lp['paper_id'].isin(oa.keys())]
    heavy, none_ = set(lp.loc[lp['ai_share_main'] >= 0.25, 'paper_id']), set(lp.loc[lp['ai_share_main'] == 0, 'paper_id'])
    ch, cn, sup, tot = {}, {}, {}, {}
    for p, tg in oa.items():
        q = pr.get(p, set())
        for t in tg:
            if p in heavy:
                ch[t] = ch.get(t, 0) + 1
            elif p in none_:
                cn[t] = cn.get(t, 0) + 1
            tot[t] = tot.get(t, 0) + 1
            if t in q:          # the projection found the same concept
                sup[t] = sup.get(t, 0) + 1
    t = pd.DataFrame(dict(heavy=pd.Series(ch) / len(heavy), none=pd.Series(cn) / len(none_))).fillna(0)
    t['support'] = pd.Series({c: sup.get(c, 0) / tot[c] for c in t.index})
    def other_field(c):
        m = re.search(r'\(([^)]*)\)\s*$', name.get(c, ''))
        return bool(m) and not OK_QUAL.search(m.group(1)) and not re.fullmatch(r'[A-Z0-9-]+', m.group(1))   # an acronym is no field
    infield = {c for c in t.index if not other_field(c)}
    dropped = sorted(name.get(c, c) for c in t.index if c not in infield and t.loc[c, 'support'] >= SUPPORT and max(t.loc[c, 'heavy'], t.loc[c, 'none']) >= MIN_SHARE)
    t = t[((t['heavy'] >= MIN_SHARE) | (t['none'] >= MIN_SHARE)) & (t['support'] >= SUPPORT) & t.index.isin(infield)]
    t['ratio'] = (t['heavy'] + 1e-3) / (t['none'] + 1e-3)
    def rows(df):
        return [dict(concept=name.get(c, c), level=int(level.get(c, -1)), heavy=round(float(r.heavy), 4), none=round(float(r.none), 4), ratio=round(float(r.ratio), 2)) for c, r in df.iterrows()]
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), concepts=int(len(C)), concepts_with_article=int(C['art'].notna().sum()),
               papers_tagged=len(oa), heavy_papers=len(heavy), none_papers=len(none_), support_min=SUPPORT, other_field_dropped=dropped,
               validation=dict(precision_at5_v1=val['v1_all_articles']['precision_at5'], precision_at5_v2=val['v2_centred_csls']['precision_at5'],
                               random_precision_at5=val['random_baseline_precision_at5'], concept_share_v1=val['v1_all_articles']['concept_share_of_matches'],
                               top20_share_v1=val['v1_all_articles']['top20_share'], top20_share_v2=val['v2_centred_csls']['top20_share']),
               mappings=maps, gains=rows(t[t['ratio'] >= 1.25].sort_values('ratio', ascending=False).head(15)), losses=rows(t[t['ratio'] <= 0.8].sort_values('ratio').head(15)))
    (OUT / 'site.json').write_text(json.dumps(out, indent=1, default=float))
    log(site=str(OUT / 'site.json'), mappings=len(maps), gains=[g['concept'] for g in out['gains'][:8]], losses=[g['concept'] for g in out['losses'][:8]])


def concept_sets(m, top=K):
    return m[m['rank'] < top].groupby('paper_id')['cid'].apply(set).to_dict()


_MEMO = {}


def meet(a_, b, anc, level):
    """Distance of two concepts on the hierarchy: 0 same; else 1 - level(deepest shared ancestor-or-self) / 5; 1 when they share nothing."""
    if a_ == b:
        return 0.0
    sh = (anc.get(a_, set()) | {a_}) & (anc.get(b, set()) | {b})
    return 1.0 - max(level.get(x, 0) for x in sh) / 5.0 if sh else 1.0


def to_set(c, key, B, anc, level):
    """min over B of meet(c, b), cached per (concept, set key)."""
    k = (c, key)
    if k not in _MEMO:
        _MEMO[k] = min((meet(c, b, anc, level) for b in B), default=1.0)
    return _MEMO[k]


def hier_dist(ca, cb, anc, level):
    """Distance on the concept hierarchy between two concept sets: for each concept of A, the best (lowest) meeting point with B's concepts —
    0 same concept; else 1 - level(deepest shared ancestor-or-self) / 5 (meeting only at a level-0 field = 1); averaged over A's concepts."""
    out = []
    for a_ in ca:
        Aa = anc.get(a_, set()) | {a_}
        best = 1.0
        for b in cb:
            if a_ == b:
                best = 0.0; break
            sh = Aa & (anc.get(b, set()) | {b})
            if sh:
                best = min(best, 1.0 - max(level.get(x, 0) for x in sh) / 5.0)
        out.append(best)
    return float(np.mean(out)) if out else np.nan


def cmd_measures(a):
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet')
    anc = {c: set(json.loads(x)) for c, x in zip(C['cid'], C['ancestors'])}
    level = dict(zip(C['cid'], C['level']))
    if a.source == 'oatags':     # OpenAlex's own classifier: tags of level >= 2 with score >= 0.3
        sets = tag_sets()
    elif a.source == 'oatags_nostyle':   # the same tags without wording-triggered concepts (style_concepts)
        drop = set(json.loads((OUT / 'style_concepts.json').read_text())['drop'])
        sets = {p: s - drop for p, s in tag_sets().items()}
        sets = {p: s for p, s in sets.items() if s}
    elif a.source == 'consensus':   # OpenAlex tags that our semantic projection supports (same concept, or a shared ancestor of level >= 2)
        sets = consensus_sets(anc, level)
    elif a.source == 'allai':    # our projection of the AI-rewritten abstracts (same papers, AI wording for every one)
        sets = concept_sets(pd.read_parquet(OUT / 'match_allai.parquet'))
    else:                        # our projection of the original abstracts: top-K matched concepts
        sets = concept_sets(pd.read_parquet(OUT / 'match.parquet'))
    tag = '' if a.source == 'match' else '_' + a.source
    df = LR.papers()
    lp = pd.read_parquet(LR.OUT / 'measures_abs_specter2_proximity.parquet', columns=['r', 'lab', 'k', 'paper_id', 'year', 'pre', 'ai_share_main', 'w', 'topic', 'llm'])
    lp = lp[lp['paper_id'].isin(sets.keys())].copy()
    # E1: the lab's 2016-2022 concept profile = concepts used by >= 2 of its pre papers (leave-one-out for its own pre papers)
    prof = {}
    for lab, g in lp[lp['pre']].groupby('lab'):
        cnt = {}
        for p in g['paper_id']:
            for c in sets[p]:
                cnt[c] = cnt.get(c, 0) + 1
        prof[lab] = cnt
    top30 = {lab: set(sorted((c for c, n in cnt.items() if n >= 2), key=cnt.get, reverse=True)[:30]) for lab, cnt in prof.items()}
    def e1(row):
        cnt = prof.get(row.lab)
        if not cnt:
            return np.nan, np.nan
        s = sets[row.paper_id]
        own = {c for c, n in cnt.items() if (n - (1 if row.pre and c in s else 0)) >= 2}   # Jaccard: leave the paper itself out
        if not own or not top30.get(row.lab):
            return np.nan, np.nan
        jac = 1 - len(s & own) / len(s | own)
        # hierarchy: distance of the paper's concepts to the lab's 30 most used pre concepts (cached per lab; no leave-one-out)
        return jac, float(np.mean([to_set(c, ('lab', row.lab), top30[row.lab], anc, level) for c in s]))
    v = [e1(r) for r in lp.itertuples(index=False)]
    lp['e1_jac'] = [x[0] for x in v]; lp['e1_hier'] = [x[1] for x in v]
    log(stage='e1')
    # E2: k nearest same-year other-lab papers by concept Jaccard; their mean Jaccard and hierarchy distance
    import deepdive as DD
    sub = df[['paper_id', 'k', 'year', 'labs']]
    jd = DD.jaccard_field(sets, sub[sub['paper_id'].isin(sets.keys())], ks=(10,), cap=5000)[10]
    lp['e2_jac'] = lp['paper_id'].map(jd)
    # hierarchy distance to 10 random same-year other-lab papers' concepts vs to the field core (the year's 50 most used concepts)
    core = {}
    yr = df.set_index('paper_id')['year']
    for y in range(LR.FIRST, LR.LAST + 1):
        cnt = {}
        for p, s in sets.items():
            if yr.get(p) == y:
                for c in s:
                    cnt[c] = cnt.get(c, 0) + 1
        core[y] = set(sorted(cnt, key=cnt.get, reverse=True)[:50])
    lp['e2_hier_core'] = [float(np.mean([to_set(c, ('core', int(y)), core[int(y)], anc, level) for c in sets[p]])) for p, y in zip(lp['paper_id'], lp['year'])]
    lp['generality'] = [5 - np.mean([level.get(c, 0) for c in sets[p]]) for p in lp['paper_id']]
    log(stage='e2')
    for c in ('e1_jac', 'e1_hier', 'e2_jac', 'e2_hier_core'):
        lp['z_' + c] = LR.standardise_within_lab(lp, c, lp['pre'], LR.MIN_PRE)
    post, plac = range(LR.POST_FIRST, LR.LAST + 1), range(LR.NOV_FIRST, LR.PRE_LAST + 1)
    fits = {}
    for c in ('z_e1_jac', 'z_e1_hier', 'z_e2_jac', 'z_e2_hier_core', 'generality'):
        fits[c] = dict(post=LR.dose_fit(lp, c, post), topic_fe=LR.dose_fit(lp, c, post, fe=('lab', 'topic')), no_llm=LR.dose_fit(lp, c, post, drop_llm=True),
                       placebo=LR.dose_fit(lp, c, plac))
        log(fit=c, b=fits[c]['post'] and round(fits[c]['post']['ai_per_10pts']['b'], 4))
    # concepts whose use rises with AI share: post papers, share of AI-heavy (>=25%) vs none-flagged papers using each concept, within year
    pp = lp.drop_duplicates('paper_id')
    pp = pp[pp['year'] >= LR.POST_FIRST]
    heavy, none_ = pp[pp['ai_share_main'] >= 0.25], pp[pp['ai_share_main'] == 0]
    def share(g):
        cnt = {}
        for p in g['paper_id']:
            for c in sets[p]:
                cnt[c] = cnt.get(c, 0) + 1
        return pd.Series(cnt) / len(g)
    sh = pd.DataFrame(dict(heavy=share(heavy), none=share(none_))).fillna(0)
    sh = sh[(sh['heavy'] >= 0.005) | (sh['none'] >= 0.005)]
    sh['ratio'] = (sh['heavy'] + 1e-3) / (sh['none'] + 1e-3)
    name = dict(zip(C['cid'], C['name']))
    gain = [dict(concept=name.get(c, c), level=int(level.get(c, -1)), heavy=float(r.heavy), none=float(r.none), ratio=float(r.ratio)) for c, r in sh.sort_values('ratio', ascending=False).head(25).iterrows()]
    loss = [dict(concept=name.get(c, c), level=int(level.get(c, -1)), heavy=float(r.heavy), none=float(r.none), ratio=float(r.ratio)) for c, r in sh.sort_values('ratio').head(25).iterrows()]
    lp.drop(columns=['llm']).to_parquet(OUT / f'measures{tag}.parquet', index=False)
    (OUT / f'wiki2{tag}.json').write_text(json.dumps(dict(fits=fits, gains=gain, losses=loss, papers=int(pp['paper_id'].nunique()), heavy=len(heavy), none=len(none_)), indent=1, default=float))
    log(wrote=str(OUT / f'wiki2{tag}.json'))


# ---------- wiki3: instructed retrieval (owner 2026-12-01, option 2) ----------
# Pilot (labrel/wiki3-pilot, 2,000 random papers): wiki2's symmetric encoding matched titles by surface form ("Revec" -> Reteplase,
# "HOBBIT" -> Eucommia ulmoides). Qwen3-Embedding is a retrieval model: the query side takes an instruction, documents do not.
# Precision@5 against OpenAlex's tags: wiki2 .098, instructed 0.6B .128, instructed 4B .153; CSLS keeps .147 and halves the share of the
# 20 most-used concepts (10% -> 4%), so generic hubs ("Deep learning", "Residual neural network") do not create overlap between labs.
E4B, TASK4B, MAXLEN4B = 'Qwen/Qwen3-Embedding-4B', ('Given the title and abstract of a research paper, retrieve Wikipedia articles about the '
                                                    'research concepts, methods, tasks and problems the paper is about'), 512
STORE_OF = dict(original='qwen3_0p6b', allai='qwen3_0p6b__allai')     # wiki2's paper sets, so both maps cover the same papers


def _texts_db(vectors):
    return LR.STUDY / 'work' / 'ai40-20261130' / 'emb' / ('allai/texts_polish.sqlite' if vectors == 'allai' else 'texts.sqlite')


def cmd_ids4b(a):
    """The paper ids of wiki2's vector store (original / allai) -> OUT/vec4b/ids_<vectors>.json, read by the embed shards."""
    import emb_load as L
    (OUT / 'vec4b').mkdir(parents=True, exist_ok=True)
    ids, _, _ = L.vectors(STORE_OF[a.vectors], 'abstract')
    (OUT / 'vec4b' / f'ids_{a.vectors}.json').write_text(json.dumps(ids))
    log(vectors=a.vectors, papers=len(ids))


def _embedder():
    import torch
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(E4B, padding_side='left')
    model = AutoModel.from_pretrained(E4B, torch_dtype=torch.float16).cuda().eval()

    @torch.no_grad()
    def embed(texts, bs=32):
        order = np.argsort([len(t) for t in texts]); X = np.zeros((len(texts), model.config.hidden_size), np.float16)
        for s in range(0, len(texts), bs):
            idx = order[s:s + bs]
            b = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=MAXLEN4B, return_tensors='pt').to('cuda')
            h = torch.nn.functional.normalize(model(**b).last_hidden_state[:, -1].float(), dim=1)   # left padding: last position = last token
            X[idx] = h.cpu().numpy().astype(np.float16)
        return X
    return embed


def cmd_embed4b(a):
    """i = -1: the concept articles as documents ("title\n\nlead", no instruction). i >= 0: shard i of --shards of the papers as instructed
    queries ("Instruct: ...\nQuery:title\n\nabstract"; allai = the AI-rewritten abstract). -> OUT/vec4b/*.npz (float16, unit length)."""
    import sqlite3
    d = OUT / 'vec4b'; d.mkdir(parents=True, exist_ok=True)
    dest = d / ('articles.npz' if a.i < 0 else f'{a.vectors}-{a.i:02d}.npz')
    if dest.exists():
        log(skipped=dest.name); return
    if a.i < 0:
        C = pd.read_parquet(OUT / 'concepts_mapped.parquet').dropna(subset=['art'])
        leads = pd.concat([pd.read_parquet(f, columns=['id', 'title', 'lead']) for f in sorted((W1.OUT / 'leads').glob('lead-*.parquet'))])
        leads = leads[leads['id'].isin(set(C['art'].astype('int64')))].drop_duplicates('id')
        ids, texts = leads['id'].to_numpy(np.int64), [f'{t}\n\n{l}' for t, l in zip(leads['title'], leads['lead'])]
    else:
        allids = json.loads((d / f'ids_{a.vectors}.json').read_text())
        part = allids[a.i::a.shards]
        db = sqlite3.connect(f'file:{_texts_db(a.vectors)}?mode=ro', uri=True)
        got = {}
        for s in range(0, len(part), 900):        # batched reads: one query per row took 40+ minutes over NFS on some nodes (node203, 2026-12-01)
            q = part[s:s + 900]
            for pid, t, ab in db.execute(f'select paper_id, title, abstract from abstracts where paper_id in ({",".join("?" * len(q))})', q):
                if ab:
                    got[pid] = f'Instruct: {TASK4B}\nQuery:{t or ""}\n\n{ab}'
        ids = np.array([p for p in part if p in got]); texts = [got[p] for p in ids]
    log(dest=dest.name, texts=len(texts))
    X = _embedder()(texts)
    tmp = dest.with_name('.tmp-' + dest.name)
    np.savez(open(tmp, 'wb'), ids=ids, X=X); tmp.replace(dest)
    log(saved=dest.name)


def cmd_match4b(a):
    """Top-K concept articles per paper by CSLS over cosine (2 cos - r_paper - r_article, r = mean cosine to the CSLS_K nearest of the other
    side, both computed over ALL papers of the set) -> OUT/match.parquet or match_allai.parquet, in wiki2's schema."""
    import torch
    C = pd.read_parquet(OUT / 'concepts_mapped.parquet').dropna(subset=['art'])
    z = np.load(OUT / 'vec4b' / 'articles.npz'); aid = z['ids']; A = torch.tensor(z['X'].astype(np.float32)).cuda()
    fs = sorted((OUT / 'vec4b').glob(f'{a.vectors}-*.npz'))
    if len(fs) != a.shards:
        raise SystemExit(f'{len(fs)} of {a.shards} {a.vectors} shards present')
    ids = np.concatenate([np.load(f)['ids'] for f in fs]); P = torch.tensor(np.concatenate([np.load(f)['X'] for f in fs]).astype(np.float32)).cuda()
    B = 4096
    r_p = torch.empty(len(ids), device='cuda'); topA = torch.full((len(aid), CSLS_K), -2.0, device='cuda')
    for s in range(0, len(ids), B):
        S = P[s:s + B] @ A.T
        r_p[s:s + B] = S.topk(CSLS_K, dim=1).values.mean(1)
        topA = torch.cat([topA, S.topk(min(CSLS_K, S.shape[0]), dim=0).values.T], 1).topk(CSLS_K, dim=1).values
    r_a = topA.mean(1)
    rows = []
    for s in range(0, len(ids), B):
        S = P[s:s + B] @ A.T
        v, j = (2 * S - r_p[s:s + B, None] - r_a[None, :]).topk(K, dim=1); cs = S.gather(1, j)
        rows.append((np.repeat(np.arange(s, s + len(v)), K), aid[j.cpu().numpy()].ravel(), v.cpu().numpy().ravel(), cs.cpu().numpy().ravel()))
    pi = np.concatenate([r[0] for r in rows])
    df = pd.DataFrame(dict(paper_id=ids[pi], art=np.concatenate([r[1] for r in rows]), csls=np.concatenate([r[2] for r in rows]),
                           cos=np.concatenate([r[3] for r in rows]), rank=np.tile(np.arange(K), len(pi) // K)))
    df = df.merge(C[['art', 'cid', 'name', 'level']].astype({'art': 'int64'}), on='art', how='left')
    df.to_parquet(OUT / ('match_allai.parquet' if a.vectors == 'allai' else 'match.parquet'), index=False)
    u = df.groupby('art').size()
    log(papers=len(ids), concepts_used=int(df['art'].nunique()), max_papers_one_concept=int(u.max()), top20_share=float(u.nlargest(20).sum() / len(df)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['concepts', 'match', 'oatags_chunk', 'oatags_merge', 'validate', 'graph', 'measures', 'style', 'site',
                                    'ids4b', 'embed4b', 'match4b'])
    ap.add_argument('--shards', type=int, default=16)
    ap.add_argument('i', nargs='?', type=int, default=0)
    ap.add_argument('--source', default='match', choices=['match', 'oatags', 'oatags_nostyle', 'allai', 'consensus'])
    ap.add_argument('--vectors', default='original', choices=['original', 'allai'])
    a = ap.parse_args()
    globals()['cmd_' + ('oatags_chunk' if a.cmd == 'oatags_chunk' else a.cmd)](a)


if __name__ == '__main__':
    main()
