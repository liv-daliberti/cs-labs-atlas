"""S1 geometry: shared loading for the centre-pull and own-lab-drift analyses (geometry_a.py, geometry_b.py, geometry_site.py).

Spaces and conventions are labrel.py's (vectors centred on the corpus mean, L2-normalised, cosine geometry). Every process that loads vectors needs
CS_ATLAS_EMBEDDINGS=<ai40 emb> CS_ATLAS_AI_SCHOOLS=all; load_space() asserts the 40-school abstract count (the old 9-school default silently loads ~55k).
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

OUT = LR.OUT / 'geometry'
SITE = OUT / 'site'
META = LR.OUT / 'appendix' / 'meta40.parquet'
SPACES = {'abs': 'abs:specter2_proximity', 'allai': 'abs:specter2_proximity__allai', 'cites': 'cites'}
MIN_ABS_VECTORS = {'abs': 240_000, 'allai': 200_000}   # abs: the 40-school abstract store (~256k); allai: the all-AI rewrites exist for ~223k of them
POST_YEARS, PLAC_YEARS = list(range(2023, 2026)), list(range(2019, 2023))
PRE_LAST, PLAC_PRE_LAST = 2022, 2018          # lab centroid window: 2016-22 (post papers), 2016-18 (placebo papers)
MIN_PRE, MIN_PRE_PLAC = 8, 5
BAND_EDGES = [-1, 0.10, 0.25, 0.50, 1.01]
BAND_NAMES = ['<10%', '10-25%', '25-50%', '50%+']
SEED = 20261202


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def check_env():
    assert os.environ.get('CS_ATLAS_EMBEDDINGS', '').endswith('ai40-20261130/emb'), 'CS_ATLAS_EMBEDDINGS must be the 40-school ai40 emb store'
    assert os.environ.get('CS_ATLAS_AI_SCHOOLS') == 'all', 'CS_ATLAS_AI_SCHOOLS=all required'


def raw_space(name, df):
    """As labrel.space for an abstract space but NOT centred on the corpus mean: unit vectors in the model's native space (the field's mean direction is then
    the generic direction every paper shares, stable across years; in the centred space a year centroid is only that year's offset from the decade mean)."""
    sys.path.insert(0, str(HERE.parent / 'embeddings'))
    import emb_load as L
    ids, M, _ = L.vectors(name.split(':', 1)[1], 'abstract')
    pos = {p: i for i, p in enumerate(ids)}
    rows = df['paper_id'].map(pos)
    m = rows.notna().to_numpy()
    idx = np.nonzero(m)[0]
    V = np.asarray(M[rows[m].astype(int).to_numpy()], dtype=np.float32)
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    log(space=name + ' (uncentred)', papers=len(idx), dim=V.shape[1])
    return idx, V


def load_space(key, centre=True):
    """(sub, V): sub = one row per paper with a vector in the space (columns of labrel.papers() + r = row of V + topic_id), V float32 unit vectors.
    centre=False (abstract spaces only): native-space unit vectors, not centred on the corpus mean."""
    check_env()
    df = LR.papers()
    idx, V = (LR.space(SPACES[key], df) if centre or key == 'cites' else raw_space(SPACES[key], df))
    if key in ('abs', 'allai'):
        assert len(idx) >= MIN_ABS_VECTORS[key], f'only {len(idx)} {key} vectors: wrong embedding store'
    sub = df.iloc[idx].reset_index(drop=True)
    sub['r'] = np.arange(len(sub))
    meta = pd.read_parquet(META, columns=['k', 'topic_id', 'subfield'])
    sub = sub.merge(meta.drop_duplicates('k'), on='k', how='left')
    return sub, V


def pairs(sub):
    """(paper, lab) rows: r, lab, year, ai (detector share), w = 1/n_labs, llm, topic_id, k."""
    p = sub[['r', 'k', 'paper_id', 'year', 'labs', 'ai_share_main', 'llm', 'topic_id']].copy()
    p['nl'] = p['labs'].map(len)
    p = p.explode('labs').dropna(subset=['labs']).rename(columns={'labs': 'lab', 'ai_share_main': 'ai'})
    p['w'] = 1.0 / p['nl']
    return p.reset_index(drop=True)


def unit(M):
    return M / np.maximum(np.linalg.norm(M, axis=-1, keepdims=True), 1e-12)


def lab_centroids(pr, V, years, min_n):
    """{lab: unit centroid} of the lab's papers dated in years (labs with >= min_n papers)."""
    q = pr[pr['year'].between(years[0], years[1])]
    labs, C = [], []
    for lab, g in q.groupby('lab', sort=False):
        if len(g) >= min_n:
            labs.append(lab); C.append(V[g['r'].to_numpy()].mean(0))
    return pd.Index(labs), unit(np.asarray(C, dtype=np.float32))


def year_centroids(sub, V):
    return {int(y): unit(V[g['r'].to_numpy()].mean(0)) for y, g in sub.groupby('year')}


def band_of(ai):
    return pd.cut(ai, BAND_EDGES, labels=BAND_NAMES, right=True)


def site_labs():
    """lab key 'school::PI' -> dict(lab_id, name, school, pi) for the labs in the released site data (atlas/data/ai/ai_labs_schools.json of the publish checkout)."""
    f = Path(os.environ.get('SITE_AI_LABS', '/n/fs/resemble/homogenizing-science/site-worktrees/publish-distinct-1201/.sites-checkout/atlas/data/ai/ai_labs_schools.json'))
    d = json.load(open(f))
    names = {s['id']: s['name'] for s in d['meta']['schools']}
    out = {}
    for school, rows in d['schools'].items():
        for r in rows:
            out[f"{school}::{r['pi']}"] = dict(lab_id=r['lab_id'], name=r['lab'], school=school, school_name=names.get(school, school), pi=r['pi'])
    return out
