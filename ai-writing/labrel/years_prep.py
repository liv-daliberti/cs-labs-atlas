"""S2 prep: the 40-school paper table (one row per paper, 2016-2025) and the cached abstract vectors, for years_stats.py / years_artifact.py / years_waves.py.

  years_prep.py        -> OUT/work/paper40.parquet, OUT/work/V40.npy (float32, centred + normalised as labrel.space), OUT/work/V40_rows.parquet

OUT = labrel/years/. EVERY 40-school vector load must see CS_ATLAS_EMBEDDINGS=<ai40>/emb and CS_ATLAS_AI_SCHOOLS=all (paths.sh silently defaults to an old nine-school
store): this script refuses to continue with fewer than 240,000 abstract vectors.

Columns of paper40 (paper level, no names):
  k, paper_id, year, n_labs, n_schools, labs (json), schools (json), has_vec, vec_row (row in V40, -1 none), usable (full text with >= 1 scored passage), ai_share_main,
  llm_title (labrel LLM_RX on the title; the flag labrel/decomp use), llm_text, dl_text (H1's LLM_RX / DL_RX on title + abstract), has_abs (abstract text in texts.sqlite),
  venue_type, subfield, topic_id, field, n_auth (byline length from the school lab_papers tables), n_school_auth (byline authors matched to the school),
  outside_school (byline has an author not matched to a school), company (in the OpenAlex company-affiliated CS set of target_industry.py; see caveat), cs_eligible
  (primary topic field Computer Science and abstract >= 50 words: the population in which `company` is defined), n_refs (OpenAlex referenced_works), has_refs, d_field.
"""
import gzip
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

P = LR.P
AS = LR.AS
OUT = LR.OUT / 'years'
WORK = OUT / 'work'
STUDY = LR.STUDY
AI40 = STUDY / 'work' / 'ai40-20261130'
DL_RX = re.compile(r'\b(deep (learning|neural|networks?|convolutional|belief|reinforcement|architectures?|models?|generative)|neural networks?|convolutional|cnns?|lstms?|'
                   r'long short[- ]term memory|recurrent neural|rnns?|auto-?encoders?|word2vec|word embeddings?|generative adversarial|gans?|resnets?|'
                   r'backpropagation|back-propagation|restricted boltzmann|deep\b)', re.I)   # copied from study/h1_prep.py (the H1 deep-learning regex)


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def bylines():
    """{W id: (n_auth, n_school_auth)} from every school's lab_papers table (max over the lab rows of the paper)."""
    out = {}
    for s in AS.ALL40:
        f = P.data('lab_papers.jsonl.gz', s)
        if not f.exists():
            continue
        with gzip.open(f, 'rt') as fh:
            for line in fh:
                r = json.loads(line)
                oa = (r.get('oa') or '').rsplit('/', 1)[-1]
                by = r.get('byline') or []
                if not oa or not by:
                    continue
                a, b = len(by), len(r.get('byline_school') or [])
                old = out.get(oa)
                out[oa] = (max(a, old[0]), max(b, old[1])) if old else (a, b)
    log(bylines=len(out))
    return out


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    df = LR.papers()
    idx, V = LR.space('abs:specter2_proximity', df)
    if len(idx) < 240000:
        raise SystemExit(f'abstract space covers only {len(idx)} papers (expected ~256k): the school containers are not the 40-school store')
    log(abstract_vectors=len(idx), papers=len(df))
    df['vec_row'] = -1
    df.loc[df.index[idx], 'vec_row'] = np.arange(len(idx))
    df['has_vec'] = df['vec_row'] >= 0
    np.save(WORK / 'V40.npy', V.astype(np.float32))
    df['n_schools'] = df['schools'].map(len)
    df['n_labs'] = df['labs'].map(len)
    df['labs'] = df['labs'].map(json.dumps)
    df['schools'] = df['schools'].map(json.dumps)
    sc = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['k', 'usable', 'main_words'])
    df = df.merge(sc, on='k', how='left')
    df['usable'] = df['usable'].fillna(False).astype(bool)
    meta = pd.read_parquet(LR.OUT / 'appendix' / 'meta40.parquet', columns=['k', 'venue_type', 'subfield', 'topic_id', 'field'])
    df = df.merge(meta.drop_duplicates('k'), on='k', how='left')
    # abstracts -> regex flags
    db = sqlite3.connect(f"file:{AI40 / 'emb' / 'texts.sqlite'}?mode=ro", uri=True)
    ab = pd.DataFrame(db.execute('select paper_id, title, abstract from abstracts').fetchall(), columns=['paper_id', 'title_a', 'abstract'])
    db.close()
    df = df.merge(ab, on='paper_id', how='left')
    txt = (df['title'].fillna('') + ' ' + df['abstract'].fillna(''))
    df['has_abs'] = df['abstract'].notna()
    df['llm_text'] = txt.str.contains(LR.LLM_RX)
    df['dl_text'] = txt.str.contains(DL_RX)
    df['abs_words'] = df['abstract'].fillna('').str.split().map(len)
    # authors
    by = bylines()
    oa = df['k'].astype(str)
    df['n_auth'] = oa.map(lambda x: by.get(x, (np.nan, np.nan))[0])
    df['n_school_auth'] = oa.map(lambda x: by.get(x, (np.nan, np.nan))[1])
    df['outside_school'] = np.where(df['n_auth'].notna(), df['n_auth'] > df['n_school_auth'], np.nan)
    # company-affiliated co-author (target_industry.py set)
    ind = pd.read_parquet(LR.OUT / 'target' / 'industry' / 'industry_all.parquet', columns=['w'])
    comp = set(ind['w'].astype('int64'))
    wid = pd.to_numeric(df['k'].astype(str).str.lstrip('W'), errors='coerce')
    df['company'] = wid.isin(comp)
    df['cs_eligible'] = (df['field'] == 'Computer Science') & (df['abs_words'] >= 50)
    # references
    rs = []
    for f in sorted((LR.OUT / 'refs').glob('refs-*.parquet')):
        r = pd.read_parquet(f)
        rs.append(pd.DataFrame(dict(w=r['w'], n_refs=r['refs'].map(len))))
    rs = pd.concat(rs).drop_duplicates('w')
    df['n_refs'] = wid.map(rs.set_index('w')['n_refs'])
    df['has_refs'] = df['n_refs'].fillna(0) > 0
    pp = pd.read_parquet(LR.OUT / 'papers_abs_specter2_proximity.parquet', columns=['k', 'd_field'])
    df = df.merge(pp.drop_duplicates('k'), on='k', how='left')
    keep = ['k', 'paper_id', 'year', 'n_labs', 'n_schools', 'labs', 'schools', 'has_vec', 'vec_row', 'usable', 'ai_share_main', 'llm', 'llm_text', 'dl_text', 'has_abs',
            'abs_words', 'venue_type', 'subfield', 'topic_id', 'field', 'n_auth', 'n_school_auth', 'outside_school', 'company', 'cs_eligible', 'n_refs', 'has_refs', 'd_field']
    df = df[keep].rename(columns={'llm': 'llm_title'})
    df.to_parquet(WORK / 'paper40.parquet', index=False)
    log(wrote=len(df), vec=int(df['has_vec'].sum()), by_year=df.groupby('year').size().to_dict())


if __name__ == '__main__':
    main()
