"""H1 prep (CPU, after h1_corpus.py merge): the 2005-2025 paper table, fixed-size stratified yearly samples, the GPU text store for the early sample, the reference-year table.

  h1_prep.py tables            early papers/paper_inst/refs tables (2005-2015) + the all-years work->year table (reference age)
  h1_prep.py sample --n N      the yearly samples (N papers per year, systematic sampling over the primary institution = proportional stratification, seed fixed),
                               and texts.sqlite for the early sampled papers not yet embedded in the sealed 2016-2025 vectors
Outputs under work/h1-dlwave-20261201/: tables/, sample.parquet, emb/texts.sqlite
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import field300_prep as FP

H1 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201')
F300 = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/field300-2026-11-08')
SNAP = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/snapshots/field300-2026-11-08')
SEED = 20261201
import re
DL_RX = re.compile(r'\b(deep (learning|neural|networks?|convolutional|belief|reinforcement|architectures?|models?|generative)|neural networks?|convolutional|cnns?|lstms?|'
                   r'long short[- ]term memory|recurrent neural|rnns?|auto-?encoders?|word2vec|word embeddings?|generative adversarial|gans?|resnets?|'
                   r'backpropagation|back-propagation|restricted boltzmann|deep\b)', re.I)   # the 2012-17 deep-learning family (title + abstract)


def cmd_tables():
    (H1 / 'tables').mkdir(exist_ok=True)
    (H1 / 'tables' / 'refs').mkdir(exist_ok=True)
    pap, pis = [], []
    for f in sorted((H1 / 'corpus_early').glob('year=*.parquet')):
        df = pd.read_parquet(f)
        y = int(f.stem.split('=')[1])
        df['year'] = y
        p = FP.paper_table(df)
        pap.append(p)
        pis.append(FP.paper_inst(df))
        pd.DataFrame(dict(work=df['work'], refs=df['refs'], journal=p['journal'], venue_type=df['venue_type'], n_refs=p['n_refs'])).to_parquet(
            H1 / 'tables' / 'refs' / f'year={y}.parquet', index=False, compression='zstd')
        print(y, len(df), int(p['abs_ok'].sum()), flush=True)
    pd.concat(pap, ignore_index=True).to_parquet(H1 / 'tables' / 'papers_early.parquet', index=False)
    pd.concat(pis, ignore_index=True).to_parquet(H1 / 'tables' / 'paper_inst_early.parquet', index=False)
    # the work -> year table of the whole snapshot (reference age)
    ws, ys = [], []
    for f in sorted((H1 / 'corpus_early' / 'chunks').glob('wy-*.npz')):
        z = np.load(f)
        ws.append(z['w'])
        ys.append(z['y'])
    w, y = np.concatenate(ws), np.concatenate(ys)
    o = np.argsort(w, kind='stable')
    np.savez(H1 / 'tables' / 'work_year.npz', w=w[o], y=y[o])
    print('work_year', len(w))


def llm_rx():
    """labrel.LLM_RX read from the source file (importing labrel pulls the whole lab pipeline in)."""
    import re
    src = (Path(__file__).resolve().parents[1] / 'labrel' / 'labrel.py').read_text()
    m = re.search(r'^LLM_RX = .*?_re0\.I\)\n', src, re.S | re.M)
    ns = {}
    exec('import re as _re0\n' + m.group(0), ns)
    return ns['LLM_RX']


def cmd_sample(n):
    pe = pd.read_parquet(H1 / 'tables' / 'papers_early.parquet')
    pl = pd.read_parquet(F300 / 'papers.parquet')
    pi = pd.concat([pd.read_parquet(H1 / 'tables' / 'paper_inst_early.parquet'), pd.read_parquet(F300 / 'paper_inst.parquet')], ignore_index=True)
    # papers with a sealed 2016-2025 vector
    ids = np.load(SNAP / 'embeddings' / 'specter2_proximity' / 'abstract.npz')['ids']
    pl = pl[pl['work'].isin(ids)]
    pe = pe[pe['abs_ok']]
    P = pd.concat([pe, pl], ignore_index=True)
    # primary institution: the cohort institution with the most authorships on the paper, ties to the lowest index
    pi = pi.sort_values(['work', 'n_auth_inst', 'inst'], ascending=[True, False, True])
    prim = pi.drop_duplicates('work')[['work', 'inst']].rename(columns={'inst': 'prim'})
    P = P.merge(prim, on='work', how='left')
    rng = np.random.default_rng(SEED)
    keep, avail = [], {}
    for y, g in P.groupby('year'):
        avail[int(y)] = len(g)
        g = g.sort_values(['prim', 'work']).reset_index(drop=True)
        if len(g) <= n:
            keep.append(g.assign(sampled=True)); continue
        step = len(g) / n
        pos = np.floor(rng.uniform() * step + step * np.arange(n)).astype(int)   # systematic over institution-sorted papers: proportional stratified
        keep.append(g.iloc[pos].assign(sampled=True))
    S = pd.concat(keep, ignore_index=True)
    S.to_parquet(H1 / 'sample.parquet', index=False)
    LLM_RX = llm_rx()   # the labrel LLM regex (applied to title + abstract here; labrel itself applies it to titles)
    wk = set(S['work'].to_numpy())
    fl = []
    for f in sorted(list((H1 / 'corpus_early').glob('year=*.parquet')) + list((F300 / 'corpus').glob('year=*.parquet'))):
        d = pd.read_parquet(f, columns=['work', 'title', 'abstract'])
        d = d[d['work'].isin(wk)]
        t = d['title'].fillna('')
        a = (t + ' ' + d['abstract'].fillna(''))
        fl.append(pd.DataFrame(dict(work=d['work'], dl=a.str.contains(DL_RX), llm=a.str.contains(LLM_RX), llm_title=t.str.contains(LLM_RX), dl_title=t.str.contains(DL_RX))))
    S = S.merge(pd.concat(fl), on='work', how='left')
    S.to_parquet(H1 / 'sample.parquet', index=False)
    print(S.groupby('year')[['dl', 'llm', 'llm_title']].mean().round(3).to_string())
    print(json.dumps(dict(n=n, available=avail, sampled=S.groupby('year').size().to_dict())))
    # texts for the early sample
    (H1 / 'emb').mkdir(exist_ok=True)
    early = S[S['year'] <= 2015]['work'].to_numpy()
    cor = pd.concat([pd.read_parquet(f, columns=['work', 'title', 'abstract']) for f in sorted((H1 / 'corpus_early').glob('year=*.parquet'))])
    cor = cor[cor['work'].isin(early)]
    dbp = H1 / 'emb' / 'texts.sqlite'
    dbp.unlink(missing_ok=True)
    db = sqlite3.connect(dbp)
    db.execute('create table abstracts (paper_id text primary key, title text, abstract text, src text, words int, text_hash text)')
    db.execute('create table fulltext (paper_id text primary key, school text, path text, kind text, chars int, words int, usable int, body blob, flags text, text_hash text)')
    db.executemany('insert into abstracts values (?,?,?,?,?,?)',
                   (('W' + str(r.work), r.title or '', r.abstract, 'openalex-snapshot', len(r.abstract.split()),
                     hashlib.sha1(((r.title or '') + ' ' + r.abstract).encode('utf-8', 'ignore')).hexdigest()[:16]) for r in cor.itertuples(index=False)))
    db.commit()
    print('texts', len(cor))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['tables', 'sample'])
    ap.add_argument('--n', type=int, default=40000)
    a = ap.parse_args()
    cmd_tables() if a.cmd == 'tables' else cmd_sample(a.n)
