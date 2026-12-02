"""X8: student cohorts at matched career stage and within-student change, on the current 40-school packages.

  students.py build   -> OUT/links.parquet (student-paper rows with position, start year/basis, role class), OUT/students.parquet, OUT/coverage.json
  students.py sa      -> OUT/sa.parquet: student-advisor similarity (lineage `sa`, size-matched PI pool t-3..t-1) per student paper, original and all-AI wording
  students.py fit     -> OUT/cohorts.json, OUT/panel.json   (then REPORT.md by students_report.py)

Students: student roles only (phd / masters / undergraduate / other student); postdoc, visiting, staff, intern, research staff and plain `member`
rows are never students. Unit = (lab, student); no merges across labs. Start year = first year the student appears: the earliest of the dated
relation rows (any type; a one-year row is a point sighting, often a thesis year, a multi-year row is a listing span) and the first linked
paper; `basis` records which one set it. All outputs under OUT only; schools/ and hierarchy/ are read-only.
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
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.path.append(str(HERE.parent))
sys.path.append(str(HERE))
import atlas_paths as P  # noqa: E402
import labrel as LR  # noqa: E402

STUDY = Path(P.HOMOGENIZATION_STUDY)
W40 = STUDY / 'work' / 'ai40-20261130' / 'labrel'
OUT = W40 / 'students'
SCHOOLS_TREE = Path(P.schools_base())  # per-school tree via atlas_paths (follows the data layout)
SA_SPACE = 'abs:specter2_proximity'
HIST, M_POOL, K_NN, REPS = 3, 6, 3, 20


def log(**kw):
    LR.log(**kw)


def norm_name(s):
    s = re.sub(r'[^a-z ]', '', re.sub(r'\s+', ' ', str(s or '').lower().replace('-', ' ')))
    return ' '.join(sorted(s.split()))


def name_match(a, b):
    """same person name: equal token sets, or one a subset of the other with >= 2 shared tokens (middle names), or last name + first initial."""
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return False
    if ta == tb:
        return True
    if len(ta & tb) >= 2 and (ta <= tb or tb <= ta):
        return True
    return False


def role_class(rec):
    """phd / masters / undergraduate / other_student / non_student (members, postdocs, visitors, staff: never students; a row that also names
    a postdoc/visiting/staff/intern role is ambiguous and held out)."""
    roles = [str(r).lower() for r in rec.get('roles', [])]
    txt = ' '.join(roles)
    if re.search(r'postdoc|visiting|staff|intern\b|faculty|professor|lecturer', txt):
        return 'non_student'
    if re.search(r'phd|doctoral', txt):
        return 'phd'
    if 'master' in txt:
        return 'masters'
    if 'undergrad' in txt or 'bachelor' in txt:
        return 'undergraduate'
    if re.search(r'student|graduate|alumn', txt):
        # a generic student row: take the relation roles when they say more
        rr = ' '.join(str(x.get('role', '')) for x in rec.get('relations', []) if isinstance(x, dict)).lower()
        if re.search(r'phd|doctoral', rr):
            return 'phd'
        if 'master' in rr:
            return 'masters'
        if 'undergrad' in rr:
            return 'undergraduate'
        return 'other_student'
    return 'non_student'


def dated_years(rec):
    """(min year of listing spans, min year of one-year point sightings); None when absent. Years outside 1990-2025 dropped."""
    span, point = [], []
    for x in rec.get('relations', []):
        ys = sorted({int(y) for y in (x.get('years') or []) if isinstance(y, (int, float)) and 1990 <= y <= 2025})
        if not ys:
            continue
        (span if len(ys) >= 2 else point).append(ys[0])
    return (min(span) if span else None), (min(point) if point else None)


def cmd_build(a):
    OUT.mkdir(parents=True, exist_ok=True)
    srows, lrows = [], []
    for sd in sorted(SCHOOLS_TREE.iterdir()):
        f_st, f_sp, f_lp = (sd / 'derived' / n for n in ('students.json', 'student_papers.jsonl.gz', 'lab_papers.jsonl.gz'))
        if not (f_st.exists() and f_sp.exists() and f_lp.exists()):
            continue
        s = sd.name
        recs = {}
        for pi, lst in json.load(open(f_st)).items():
            for rec in lst:
                sp_, pt_ = dated_years(rec)
                for k in (rec.get('person'), rec.get('atlasId')):
                    if k:
                        recs[(pi, k)] = dict(name=rec.get('name'), rc=role_class(rec), span=sp_, point=pt_, roles='|'.join(map(str, rec.get('roles', []))))
        by = {}
        with gzip.open(f_lp, 'rt') as f:
            for line in f:
                r = json.loads(line)
                by[(r['pi'], (r.get('oa') or '').rsplit('/', 1)[-1])] = [norm_name(b) for b in (r.get('byline') or [])]
        with gzip.open(f_sp, 'rt') as f:
            for line in f:
                r = json.loads(line)
                w = (r.get('oa') or '').rsplit('/', 1)[-1]
                key = (r['pi'], r['student'])
                rec = recs.get(key) or recs.get((r['pi'], r.get('studentAtlasId')))
                nm = norm_name(r.get('byline') or r.get('name'))
                bl = by.get((r['pi'], w))
                pos = n_au = None
                if bl:
                    n_au = len(bl)
                    cands = [nm] + ([norm_name(rec['name'])] if rec else [])
                    for i, b in enumerate(bl):
                        if any(name_match(c, b) for c in cands):
                            pos = i
                            break
                lrows.append((s, f'{s}::{r["pi"]}', f'{s}:{r["student"]}', r.get('name'), 'oa:' + w if w else None, r['status'], pos, n_au,
                              rec['rc'] if rec else 'unspecified', rec['span'] if rec else None, rec['point'] if rec else None))
        for (pi, k), rec in recs.items():
            srows.append((s, f'{s}::{pi}', f'{s}:{k}', rec['name'], rec['rc'], rec['span'], rec['point'], rec['roles']))
    L = pd.DataFrame(lrows, columns=['school', 'lab', 'student', 'name', 'paper_id', 'status', 'pos', 'n_authors', 'role', 'span', 'point'])
    L = L.dropna(subset=['paper_id']).drop_duplicates(['lab', 'student', 'paper_id'])
    ST = pd.DataFrame(srows, columns=['school', 'lab', 'student', 'name', 'role', 'span', 'point', 'roles']).drop_duplicates(['lab', 'student'])
    log(links=len(L), roster_rows=len(ST), schools=L['school'].nunique())
    pap = pd.read_parquet(LR.E32 / 'papers_scored.parquet', columns=['paper_id', 'year', 'ai_share_main'])
    L = L.merge(pap, on='paper_id', how='left')
    L = L[L['year'].notna()].copy()
    L['year'] = L['year'].astype(int)
    # start year: earliest appearance over dated rows and the first linked paper (links of any year, incl. before 2016)
    g = L.groupby(['lab', 'student'])
    first_paper = g['year'].min().rename('first_paper')
    S = ST.merge(first_paper.reset_index(), on=['lab', 'student'], how='outer')
    ext = S['role'].isna()                                    # linked students absent from students.json (external-record students): role unknown
    S.loc[ext, 'role'] = 'unspecified'
    S['school'] = S['school'].fillna(S['lab'].str.split('::').str[0])
    cand = S[['span', 'point', 'first_paper']].astype(float)
    S['start'] = cand.min(axis=1)
    arg = cand.fillna(9999).idxmin(axis=1)
    S['basis'] = arg.map({'span': 'roster_span', 'point': 'roster_point', 'first_paper': 'paper'})
    tie = (cand['span'] == S['start']) | (cand['point'] == S['start'])
    S.loc[(S['basis'] == 'paper') & tie, 'basis'] = 'roster_span'  # paper agrees with a roster year: roster wins
    S.loc[S['start'].isna(), 'basis'] = None
    S['start'] = S['start'].astype('Int64')
    S['roster_before_paper_gap'] = S['first_paper'] - S['start']
    S.to_parquet(OUT / 'students.parquet', index=False)
    L = L.merge(S[['lab', 'student', 'start', 'basis']], on=['lab', 'student'], how='left').drop(columns=['role', 'span', 'point'])
    L = L.merge(S[['lab', 'student', 'role']], on=['lab', 'student'], how='left')
    L.to_parquet(OUT / 'links.parquet', index=False)
    log(done='build', links=len(L), students=len(S), with_start=int(S['start'].notna().sum()))


def cmd_sa(a):
    """sa per student paper: mean cosine of the 3 nearest of a size-matched (6) pool of the lab's papers of t-3..t-1, mean over 20 draws; pool excludes the
    student's own linked papers and any lab paper whose byline carries the student's name."""
    L = pd.read_parquet(OUT / 'links.parquet')
    df = LR.papers()
    lab_pool = {}
    for r in df[['paper_id', 'year', 'labs']].itertuples(index=False):
        for lab in r.labs:
            lab_pool.setdefault(lab, []).append((r.paper_id, r.year))
    # bylines of lab papers by (lab, paper)
    bl = {}
    for sd in sorted(SCHOOLS_TREE.iterdir()):
        f = sd / 'derived' / 'lab_papers.jsonl.gz'
        if f.exists():
            with gzip.open(f, 'rt') as fh:
                for line in fh:
                    r = json.loads(line)
                    bl[(f'{sd.name}::{r["pi"]}', 'oa:' + (r.get('oa') or '').rsplit('/', 1)[-1])] = {norm_name(b) for b in (r.get('byline') or [])}
    own = L.groupby(['lab', 'student'])['paper_id'].agg(set).to_dict()
    names = L.drop_duplicates(['lab', 'student']).set_index(['lab', 'student'])['name'].map(norm_name).to_dict()
    res = {}
    for variant, space in (('orig', SA_SPACE), ('allai', SA_SPACE + '__allai')):
        idx, V = LR.space(space, df)
        pos = {df['paper_id'].iat[i]: j for j, i in enumerate(idx)}
        rng = np.random.default_rng(20261201)
        out = {}
        rows = L[L['year'].between(2017, 2025)]
        for r in rows.itertuples(index=False):
            if r.paper_id not in pos:
                continue
            pool = [p for p, y in lab_pool.get(r.lab, ()) if r.year - HIST <= y <= r.year - 1 and p in pos and p not in own[(r.lab, r.student)]
                    and not any(name_match(names[(r.lab, r.student)], b) for b in bl.get((r.lab, p), ()))]
            if len(pool) < M_POOL:
                continue
            ci = np.array([pos[p] for p in pool])
            draws = np.array([rng.choice(len(ci), M_POOL, replace=False) for _ in range(REPS)])
            sims = V[ci[draws]] @ V[pos[r.paper_id]]
            out[(r.lab, r.student, r.paper_id)] = (float(np.sort(sims, axis=1)[:, -K_NN:].mean()), len(pool))
        res[variant] = out
        log(variant=variant, rows=len(out))
    keys = set(res['orig']) | set(res['allai'])
    rows = [dict(lab=k[0], student=k[1], paper_id=k[2], sa_orig=res['orig'].get(k, (np.nan,))[0], sa_allai=res['allai'].get(k, (np.nan,))[0],
                 n_pool=res['orig'].get(k, res['allai'].get(k))[1]) for k in keys]
    pd.DataFrame(rows).to_parquet(OUT / 'sa.parquet', index=False)
    log(done='sa', rows=len(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'sa', 'fit'])
    a = ap.parse_args()
    t0 = time.time()
    if a.cmd == 'fit':
        import students_fit as SF
        SF.main()
    else:
        {'build': cmd_build, 'sa': cmd_sa}[a.cmd](a)
    log(secs=round(time.time() - t0))


if __name__ == '__main__':
    main()
