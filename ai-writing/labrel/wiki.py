"""C4: papers projected into Wikipedia (owner notes 2026-11-30: "which Wikipedia article is this paper most similar to ... graph distance in
Wikipedia as a similarity metric"). Two spaces for E1/E2, cosine like the others:
  wiki       a paper = its K nearest Wikipedia articles (similarity-weighted), TF-IDF over articles, SVD to DIM: concept overlap
  wikigraph  the same bag smoothed one hop over the article link graph (x + ALPHA * row-normalised links): linked concepts count as near,
             the cosine form of graph distance; exact hop distances are checked on a sample of paper pairs (hops stage)
Data (external/wikipedia): article text = wikimedia/wikipedia 20231101.en parquet (lead = first paragraph, <= LEAD_WORDS words; lists,
disambiguation pages and stubs dropped); links = enwiki-latest page / linktarget / pagelinks / redirect dumps (namespace 0, redirects resolved;
page ids are stable across dumps). Embeddings: Qwen3-Embedding-0.6B through embeddings/embed.py's Embedder, the same model and text form
(title, blank line, text) as the paper abstracts in the 40-school store, so papers and articles share one space. Nothing is republished.
  wiki.py leads I        parquet file I -> OUT/wiki/leads/lead-III.parquet (id, title, lead)
  wiki.py embed I        GPU: leads file I -> OUT/wiki/vec/vec-III.npz (ids int64, X float16)
  wiki.py match          GPU: every paper's top-K articles (cosine) -> OUT/wiki/match.parquet (paper_id, art, sim)
  wiki.py graph          CPU: link graph among the matched articles -> OUT/wiki/edges.npz (src, dst article ids, undirected)
  wiki.py vectors        -> OUT/wiki.npz and OUT/wikigraph.npz (keys = paper ids, X) for labrel.py --space npz:wiki / npz:wikigraph
  wiki.py hops           exact hop distance for a sample of paper pairs vs the two cosines -> OUT/wiki/hops.json
"""
import argparse
import gzip
import json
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

WIKI = Path('/n/fs/resemble/homogenizing-science/external/wikipedia')
OUT = LR.OUT / 'wiki'
TEXT = sorted((WIKI / 'hf-text' / '20231101.en').glob('train-*.parquet'))
LEAD_WORDS, MIN_LEAD_WORDS, K, DIM, ALPHA = 150, 12, 10, 256, 0.5
MODEL = 'qwen3_0p6b'
SKIP_TITLE = re.compile(r'^(List of|Lists of|Index of|Outline of|Timeline of|Glossary of)\b|\(disambiguation\)$')


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def cmd_leads(a):
    import pyarrow.parquet as pq
    (OUT / 'leads').mkdir(parents=True, exist_ok=True)
    dest = OUT / 'leads' / f'lead-{a.i:03d}.parquet'
    t = pq.read_table(TEXT[a.i], columns=['id', 'title', 'text']).to_pandas()
    rows = []
    for i, title, text in t.itertuples(index=False):
        if SKIP_TITLE.search(title or ''):
            continue
        lead = next((p for p in (text or '').split('\n') if len(p.split()) >= MIN_LEAD_WORDS), '')
        if not lead or 'may refer to' in lead[:200]:
            continue
        rows.append((int(i), title, ' '.join(lead.split()[:LEAD_WORDS])))
    pd.DataFrame(rows, columns=['id', 'title', 'lead']).to_parquet(dest, index=False)
    log(file=a.i, articles=len(t), kept=len(rows))


def cmd_embed(a):
    import embed as E
    (OUT / 'vec').mkdir(parents=True, exist_ok=True)
    dest = OUT / 'vec' / f'vec-{a.i:03d}.npz'
    if dest.exists():
        log(file=a.i, skipped='done'); return
    d = pd.read_parquet(OUT / 'leads' / f'lead-{a.i:03d}.parquet')
    emb = E.Embedder(MODEL)
    X = np.zeros((len(d), emb.cfg['dim']), np.float16)
    t0 = time.time()
    for s in range(0, len(d), 20000):
        part = d.iloc[s:s + 20000]
        v, _ = emb.embed([emb.encode_abstract(t, l) for t, l in zip(part['title'], part['lead'])])
        X[s:s + len(part)] = v.astype(np.float16)
        log(file=a.i, done=s + len(part), of=len(d), seconds=round(time.time() - t0))
    tmp = dest.with_name('.tmp-' + dest.name)
    np.savez(open(tmp, 'wb'), ids=d['id'].to_numpy(np.int64), X=X); tmp.replace(dest)


def cmd_match(a):
    """Top-K articles per paper by cosine (raw vectors, unit length), streaming the article files on one GPU."""
    import torch
    import emb_load as L
    ids, M, _ = L.vectors(MODEL, 'abstract')
    P = torch.tensor(np.asarray(M, np.float32)).cuda()
    P = torch.nn.functional.normalize(P, dim=1).half()
    best_s = torch.full((len(ids), K), -2.0, device='cuda', dtype=torch.float16)
    best_i = torch.zeros((len(ids), K), device='cuda', dtype=torch.int64)
    for f in sorted((OUT / 'vec').glob('vec-*.npz')):
        z = np.load(f)
        A = torch.nn.functional.normalize(torch.tensor(z['X'].astype(np.float32)).cuda(), dim=1).half()
        aid = torch.tensor(z['ids']).cuda()
        for s in range(0, len(ids), 8192):
            S = P[s:s + 8192] @ A.T
            v, j = S.topk(K, dim=1)
            cv = torch.cat([best_s[s:s + 8192], v], 1); ci = torch.cat([best_i[s:s + 8192], aid[j]], 1)
            o = cv.topk(K, dim=1)
            best_s[s:s + 8192] = o.values; best_i[s:s + 8192] = ci.gather(1, o.indices)
        log(file=f.name, articles=len(aid))
    bs, bi = best_s.float().cpu().numpy(), best_i.cpu().numpy()
    df = pd.DataFrame(dict(paper_id=np.repeat(np.array(ids), K), art=bi.ravel(), sim=bs.ravel(), rank=np.tile(np.arange(K), len(ids))))
    df.to_parquet(OUT / 'match.parquet', index=False)
    log(papers=len(ids), articles_matched=int(df['art'].nunique()))


ROW = {'page': re.compile(rb"\((\d+),(-?\d+),'((?:[^'\\]|\\.)*)',(\d),"),
       'linktarget': re.compile(rb"\((\d+),(-?\d+),'((?:[^'\\]|\\.)*)'\)"),
       'pagelinks': re.compile(rb"\((\d+),(-?\d+),(\d+)\)"),
       'redirect': re.compile(rb"\((\d+),(-?\d+),'((?:[^'\\]|\\.)*)',")}


def rows(table):
    """Tuples of a dump table. Current dumps write `INSERT INTO ... VALUES` alone, then one row per line (2026-11-30: the parser that read
    rows from the INSERT line found none); older dumps pack many rows into the INSERT line, so both layouts are read."""
    rx = ROW[table]
    with gzip.open(WIKI / 'dumps' / f'enwiki-latest-{table}.sql.gz', 'rb') as f:
        for line in f:
            if line.startswith(b'('):
                m = rx.match(line)
                if m:
                    yield m.groups()
            elif line.startswith(b'INSERT INTO'):
                yield from rx.findall(line)


def cmd_graph(a):
    """Edges among the matched articles: pagelinks resolved through linktarget (target title) and redirects, namespace 0 only."""
    M = set(pd.read_parquet(OUT / 'match.parquet', columns=['art'])['art'].unique().tolist())
    title_id, redir = {}, {}
    for pid, ns, title, isr in rows('page'):
        if ns == b'0':
            title_id[title] = (int(pid), isr == b'1')
    log(pages_ns0=len(title_id))
    id_title = {v[0]: t for t, v in title_id.items() if v[1]}
    for fr, ns, title in rows('redirect'):
        if ns == b'0' and int(fr) in id_title:
            redir[int(fr)] = title
    def resolve(title):
        hit = title_id.get(title)
        if not hit:
            return None
        pid, isr = hit
        if isr:
            t2 = redir.get(pid)
            hit = title_id.get(t2) if t2 else None
            return hit[0] if hit and not hit[1] else None
        return pid
    lt = {}
    for lid, ns, title in rows('linktarget'):
        if ns == b'0':
            p = resolve(title)
            if p in M:
                lt[int(lid)] = p
    log(linktargets_in_M=len(lt))
    src, dst, n = [], [], 0
    for fr, fns, tid in rows('pagelinks'):
        n += 1
        if fns != b'0':
            continue
        t = lt.get(int(tid))
        if t is not None:
            f = int(fr)
            if f in M and f != t:
                src.append(f); dst.append(t)
        if n % 200_000_000 == 0:
            log(pagelinks_read=n, edges=len(src))
    e = np.unique(np.sort(np.array([src, dst], dtype=np.int64).T, axis=1), axis=0)
    np.savez(OUT / 'edges.npz', src=e[:, 0], dst=e[:, 1])
    log(pagelinks=n, edges_undirected=len(e), articles=len(M))


def cmd_vectors(a):
    import scipy.sparse as sp
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfTransformer
    m = pd.read_parquet(OUT / 'match.parquet')
    m['w'] = m['sim'].clip(lower=0)
    pi, pids = pd.factorize(m['paper_id']); ai, arts = pd.factorize(m['art'])
    B = sp.csr_matrix((m['w'].to_numpy(np.float32), (pi, ai)), shape=(len(pids), len(arts)))
    e = np.load(OUT / 'edges.npz')
    pos = pd.Series(np.arange(len(arts)), index=arts)
    s = pos.reindex(e['src']).to_numpy(); d = pos.reindex(e['dst']).to_numpy()
    ok = ~(np.isnan(s) | np.isnan(d)); s, d = s[ok].astype(int), d[ok].astype(int)
    Adj = sp.csr_matrix((np.ones(2 * len(s), np.float32), (np.r_[s, d], np.r_[d, s])), shape=(len(arts), len(arts)))
    deg = np.asarray(Adj.sum(1)).ravel(); deg[deg == 0] = 1
    An = sp.diags(1.0 / deg) @ Adj
    for name, Mx in (('wiki', B), ('wikigraph', B + ALPHA * (B @ An.T))):
        T = TfidfTransformer(sublinear_tf=True).fit_transform(Mx)
        X = TruncatedSVD(DIM, random_state=20261130).fit_transform(T).astype(np.float32)
        np.savez(LR.OUT / f'{name}.npz', keys=np.array(pids), X=X)
        log(space=name, papers=len(pids), articles=len(arts), nnz=int(Mx.nnz))


def cmd_hops(a):
    """Exact hop distance (BFS over the matched-article graph) between the top articles of N random paper pairs, against both cosines."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import shortest_path
    m = pd.read_parquet(OUT / 'match.parquet')
    top = m[m['rank'] == 0].set_index('paper_id')['art']
    arts = pd.Index(m['art'].unique()); pos = pd.Series(np.arange(len(arts)), index=arts)
    e = np.load(OUT / 'edges.npz')
    s = pos.reindex(e['src']).to_numpy(); d = pos.reindex(e['dst']).to_numpy(); k = ~(np.isnan(s) | np.isnan(d))
    G = sp.csr_matrix((np.ones(k.sum() * 2), (np.r_[s[k], d[k]].astype(int), np.r_[d[k], s[k]].astype(int))), shape=(len(arts), len(arts)))
    rng = np.random.default_rng(20261130)
    papers = top.index.to_numpy()
    a_ = rng.choice(papers, a.n); b_ = rng.choice(papers, a.n)
    src = np.unique(pos[top[a_].to_numpy()].to_numpy())
    D = shortest_path(G, unweighted=True, indices=src, directed=False)
    row = pd.Series(np.arange(len(src)), index=src)
    hop = [D[row[pos[top[x]]], pos[top[y]]] for x, y in zip(a_, b_)]
    out = dict(pairs=int(a.n), hop_finite=float(np.isfinite(hop).mean()))
    for name in ('wiki', 'wikigraph'):
        z = np.load(LR.OUT / f'{name}.npz', allow_pickle=True); idx = pd.Series(np.arange(len(z['keys'])), index=z['keys'])
        X = z['X'] - z['X'].mean(0); X /= np.linalg.norm(X, axis=1, keepdims=True)
        cos = np.array([X[idx[x]] @ X[idx[y]] for x, y in zip(a_, b_)])
        f = np.isfinite(hop)
        out[name] = dict(spearman_cos_vs_hops=float(pd.Series(cos[f]).corr(pd.Series(np.array(hop)[f]), method='spearman')))
    (OUT / 'hops.json').write_text(json.dumps(out, indent=1)); log(**out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['leads', 'embed', 'match', 'graph', 'vectors', 'hops'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    ap.add_argument('--n', type=int, default=3000)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
