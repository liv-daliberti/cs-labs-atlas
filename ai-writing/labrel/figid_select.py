"""I2 sample: which papers to extract figures from. Rule (I1's, widened to survive caption/figure attrition): single-lab papers with a stored PDF, a usable
detector score and a whole-paper SPECTER2 vector; per year, up to LABS_PER_YEAR random labs with >= PER_LAB such papers, PER_LAB random papers each.
The pilot (30 labs x 10 papers x 2 periods) is carved out first and is part of the pool. -> OUT/sample.parquet (k, year, lab, school, pdf, pilot, ai_share_main)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import atlas_paths as P  # noqa: E402

E32 = Path(P.HOMOGENIZATION_STUDY) / 'work' / 'entropy32-20261123'
OUT = Path(P.HOMOGENIZATION_STUDY) / 'work' / 'ai40-20261130' / 'labrel' / 'figures-id'
LABS_PER_YEAR, PER_LAB = 200, 10
PILOT_PERIODS = [(2016, 2018), (2023, 2025)]


def eligible():
    d = pd.read_parquet(E32 / 'papers_scored.parquet', columns=['k', 'year', 'labs', 'school_copy', 'path', 'kind', 'usable', 'has_emb', 'ai_share_main'])
    d = d[d['year'].between(2016, 2025) & (d['kind'] == 'pdf') & d['usable'].fillna(False) & d['has_emb'].fillna(False) & d['ai_share_main'].notna()].copy()
    d['labs'] = d['labs'].map(json.loads)
    d = d[d['labs'].map(len) == 1].copy()
    d['lab'] = d['labs'].map(lambda v: v[0])
    d['school'] = d['school_copy']
    d['pdf'] = [str(Path(P.store(s)) / p.split('/', 1)[1]) for s, p in zip(d['school_copy'], d['path'])]
    return d[['k', 'year', 'lab', 'school', 'pdf', 'ai_share_main']].reset_index(drop=True)


def main():
    rng = np.random.default_rng(20261202)
    d = eligible()
    parts = []
    # pilot: 30 labs with >= 10 papers in both periods
    cnt = [d[d['year'].between(*p)].groupby('lab').size() for p in PILOT_PERIODS]
    both = cnt[0][cnt[0] >= PER_LAB].index.intersection(cnt[1][cnt[1] >= PER_LAB].index).to_numpy()
    plabs = rng.choice(both, 30, replace=False)
    for lab in plabs:
        for p in PILOT_PERIODS:
            g = d[(d['lab'] == lab) & d['year'].between(*p)]
            parts.append(g.iloc[rng.choice(len(g), PER_LAB, replace=False)].assign(pilot=1))
    pilot = pd.concat(parts)
    parts = [pilot]
    for y in range(2016, 2026):
        g = d[d['year'] == y]
        c = g.groupby('lab').size()
        elig = c[c >= PER_LAB].index.to_numpy()
        labs = rng.choice(elig, min(LABS_PER_YEAR, len(elig)), replace=False)
        for lab in labs:
            h = g[g['lab'] == lab]
            parts.append(h.iloc[rng.choice(len(h), PER_LAB, replace=False)].assign(pilot=0))
        print(y, 'eligible labs', len(elig), 'sampled', len(labs))
    s = pd.concat(parts).sort_values('pilot', ascending=False).drop_duplicates('k').reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    s.to_parquet(OUT / 'sample.parquet')
    print(len(s), 'papers', s['pilot'].sum(), 'pilot', s['school'].nunique(), 'schools')


if __name__ == '__main__':
    main()
