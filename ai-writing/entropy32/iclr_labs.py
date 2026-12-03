"""Lab attribution and lab-paper links for the X10 ICLR collection (owner 2026-12-01: "keep ICLR submissions that are tied to papers by each lab").

A submission is LAB-TIED when a PUBLIC author is an atlas PI (hierarchy/<school>/derived/pis.json, 40 schools) and the submission date lies inside the PI's
appointment, the study's strict lab rule: a reviewed period that contains the year, else a listing of that year (labpage_recover.appointment,
pi_coverage.appointment_years). Authors are matched by exact normalised name (accents folded, punctuation and hyphens as spaces; a middle initial is
dropped from both sides). Name-only matches are NOT accepted when the name is risky: a Han PI (reversed order is also tried), a common surname
(tools/openreview_students.COMMON), or a name two atlas PIs share. Those need a second signal: another author of the submission is a byline co-author of
that PI's lab papers (hierarchy/<school>/derived/lab_papers.jsonl.gz), or the submission's title equals one of that PI's lab papers. Student authors are
recorded where the atlas links them (students.json: exact name under the PI) with role 'student' (never makes a submission lab-tied by itself).
Hidden authors are never de-anonymised: a submission whose authors are not public is not lab-tied, whatever its title.
OpenReview profile ids and e-mail addresses are not used or stored (the atlas holds no PI profile ids; v1 authorids of 2018-2020 are e-mail addresses).

Tables written to listing.sqlite: submission_labs (forum, role, school, pi_key, lab, author_name, basis, second_signal, year_used, window_ok),
lab_tied (forum, n_pi, schools), and, from `link`, submission_paper_links.
"""
import collections
import gzip
import json
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import e32  # noqa: E402

sys.path.insert(0, str(Path(e32.P.CODE) / 'tools'))
import openreview_students as ORS  # noqa: E402

# the study's common-name list plus the next ~80 common Chinese and Korean surnames (pinyin / revised romanisation): a name-only match on these is not accepted
COMMON = set(ORS.COMMON) | set('peng zeng tian dong pan yuan cai du ye cheng su lv ding ren shi yao jia kong qian fu xia fan fang zou xiong bai meng qin yan xue hou lei '
                               'long dai wan duan qiu kim park lee choi jung kang cho yoon jang oh seo shin kwon hwang ahn yoo hong moon yang bae baek nam ryu song '
                               'min kwak chung zhong qi ni lai ke mo mu pei pu ou ruan shao tao wen yin ying yue zhan zhuang'.split())
HIER = Path(e32.P.HIERARCHY)
HAN = re.compile(r'[⺀-鿿]')


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(s or '').lower()) if not unicodedata.combining(c))


def toks(name):
    return re.sub(r"[^a-z0-9 ]", ' ', fold(name).replace('-', ' ').replace("'", '')).split()


def keys_of(name):
    """Match keys of a name: tokens with initials dropped when >= 2 remain, compact form (Jia-Wang = Jiawang)."""
    t = toks(name)
    if len(t) < 2:
        return set()
    u = [x for x in t if len(x) > 1] if len(t) > 2 else t
    ks = {' '.join(t)}
    if len(u) >= 2:
        ks.add(' '.join(u[:1] + u[-1:]) if len(t) > 2 else ' '.join(u))
    if len(t) >= 3 and all(len(x) > 1 for x in t):
        ks.add(''.join(t[:-1]) + ' ' + t[-1])      # Jia Wang Li = Jiawang Li
    return ks


def norm_title(t):
    return re.sub(r'[^a-z0-9]+', ' ', fold(t)).strip()


def window_years(p, lo=2016, hi=2026):
    """The study's strict appointment test as a set of years: reviewed periods, else the years that carry a listing."""
    ys = set()
    for per in p.get('periods') or []:
        s, e = str(per.get('start') or '')[:4], str(per.get('end') or '')[:4]
        if s.isdigit():
            ys.update(range(int(s), (int(e) if e.isdigit() else hi) + 1))
    if not ys:
        for x in list(p.get('listings') or []) + list(p.get('listingsAfterMove') or []):
            if isinstance(x, dict) and isinstance(x.get('year'), int):
                ys.add(x['year'])
    return {y for y in ys if lo <= y <= hi}


def load_atlas():
    pis, by_key, byline, titles, students = {}, collections.defaultdict(list), collections.defaultdict(set), collections.defaultdict(set), {}
    for f in sorted(HIER.glob('*/derived/pis.json')):
        s = f.parts[-3]
        for p in json.load(open(f)):
            names = {p['pi'], *(p.get('names') or []), *(p.get('latinAliases') or [])}
            key = f'{s}::{p["pi"]}'
            han = any(HAN.search(n) for n in names)
            pis[key] = dict(key=key, school=s, pi=p['pi'], lab=(p.get('lab') or {}).get('name'), han=han, years=window_years(p),
                            toks=set().union(*[toks(n) for n in names]))
            for n in names:
                for k in keys_of(n):
                    by_key[k].append(key)
                    if han and len(k.split()) == 2:
                        by_key[' '.join(reversed(k.split()))].append(key)
        lp = f.with_name('lab_papers.jsonl.gz')
        if lp.exists():
            with gzip.open(lp, 'rt') as g:
                for line in g:
                    r = json.loads(line)
                    key = f'{s}::{r.get("pi")}'
                    titles[key].add(norm_title(r.get('title')))
                    for n in r.get('byline') or []:
                        for k in keys_of(n):
                            byline[key].add(k)
        sp = f.with_name('students.json')
        if sp.exists():
            for pi, L in json.load(open(sp)).items():
                for st in L:
                    for k in keys_of(st.get('name')):
                        students.setdefault(k, []).append((f'{s}::{pi}', st.get('name'), sorted({y for r in st.get('relations') or [] for y in r.get('years') or [] if isinstance(y, int)})))
    for k in by_key:
        by_key[k] = sorted(set(by_key[k]))
    return pis, by_key, byline, titles, students


def sub_year(r):
    """Submission year: the year of the first creation date (ms epoch), else the conference year minus one."""
    import time
    for c in (r.get('tcdate'), r.get('cdate')):
        try:
            return time.gmtime(int(c) / 1000).tm_year
        except (TypeError, ValueError):
            pass
    return int(r['year']) - 1


def public_authors(r):
    a = json.loads(r['authors'] or '[]')
    a = [x for x in a if x and not re.search(r'anonymous|^\*+$', x, re.I) and '@' not in x]
    return a


def attribute(r, atlas):
    pis, by_key, byline, titles, students = atlas
    authors = public_authors(r)
    out = []
    nt = norm_title(r['title'])
    yr = sub_year(r)
    seen = set()
    for i, name in enumerate(authors):
        ks = keys_of(name)
        cands = sorted({c for k in ks for c in by_key.get(k, [])})
        others = [keys_of(x) for j, x in enumerate(authors) if j != i]
        for c in cands:
            p = pis[c]
            risky = []
            t = toks(name)
            if p['han']:
                risky.append('han')
            if any(x in COMMON for x in t):
                risky.append('common_surname')
            if len(cands) > 1 or len({x for k in ks for x in by_key.get(k, [])}) > 1:
                risky.append('shared_name')
            title_hit = nt in titles.get(c, ()) and len(nt) >= 20
            # a co-author counts when its own name is not a risky one (common surname / Han) or when two different co-authors match
            hits = [o for o in others if o and o & byline.get(c, set())]
            safe = [o for o in hits if not any(x in COMMON for k in o for x in k.split()) and not any(HAN.search(k) for k in o)]
            co = bool(safe) or len(hits) >= 2
            second = 'title' if title_hit else ('coauthor' if co else None)
            ok_win = yr in p['years']
            if risky and not second:
                basis = 'rejected_second_signal_missing:' + '+'.join(risky)
                tied = False
            elif not ok_win:
                basis = f'rejected_outside_appointment:{yr}'
                tied = False
            else:
                basis = 'name' + ('+' + '+'.join(risky) + ('+' + second if second else '') if risky else '')
                tied = True
            if (c, name) in seen:
                continue
            seen.add((c, name))
            out.append(dict(forum=r['forum'], role='pi' if tied else 'pi_rejected', school=p['school'], pi_key=c, lab=p['lab'], author_name=name, basis=basis,
                            second_signal=second, year_used=yr, window_ok=int(ok_win), author_pos=i))
        for k in ks:
            for pk, sname, yrs in students.get(k, []):
                if (pk, name) in seen or pk not in pis:
                    continue
                seen.add((pk, name))
                out.append(dict(forum=r['forum'], role='student', school=pis[pk]['school'], pi_key=pk, lab=pis[pk]['lab'], author_name=name,
                                basis='student_name_atlas' + ('+common_surname' if any(x in COMMON for x in toks(name)) else '') + ('+years_overlap' if yr in yrs else ''),
                                second_signal=None, year_used=yr, window_ok=int(yr in yrs), author_pos=i))
    return out


LABS_SQL = '''drop table if exists submission_labs; drop table if exists lab_tied;
create table submission_labs (forum text, role text, school text, pi_key text, lab text, author_name text, basis text, second_signal text, year_used int,
    window_ok int, author_pos int);
create table lab_tied (forum text primary key, n_pi int, schools text, labs text);'''


def run_attribution(db_path):
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    atlas = load_atlas()
    db.executescript(LABS_SQL)
    rows = [dict(r) for r in db.execute('select * from submissions')]
    n = 0
    for r in rows:
        for x in attribute(r, atlas):
            db.execute('insert into submission_labs values (:forum,:role,:school,:pi_key,:lab,:author_name,:basis,:second_signal,:year_used,:window_ok,:author_pos)', x)
        n += 1
    db.execute("insert or replace into lab_tied select forum, count(distinct pi_key), group_concat(distinct school), group_concat(distinct pi_key) from submission_labs "
               "where role='pi' group by forum")
    db.commit()
    return n


def counts(db_path):
    db = sqlite3.connect(db_path)
    res = db.execute('''select s.year, s.decision, count(*) n, sum(t.forum is not null) tied,
        sum(s.authors is not null and s.authors not in ('[]', '["Anonymous"]')) public_authors from submissions s left join lab_tied t using (forum) group by 1, 2 order by 1, 2''').fetchall()
    return res


EMB_DB = Path(e32.MAIN_AIW) / 'data' / 'embeddings'
LINK_SQL = """drop table if exists submission_paper_links;
create table submission_paper_links (forum text, pi_key text, k text, paper_id text, paper_title text, paper_year int, basis text, sim real, sim_2nd real,
    cand_has_abstract int, n_cands int, rank int)"""


def lab_abstracts():
    """{OpenAlex work id (W...): abstract} of the lab papers whose abstract the embedding store holds (the 9 original schools)."""
    u = sqlite3.connect(f'file:{EMB_DB / "universe.sqlite"}?mode=ro', uri=True)
    oa = dict(u.execute('select paper_id, oa from papers'))
    t = sqlite3.connect(f'file:{EMB_DB / "texts.sqlite"}?mode=ro', uri=True, timeout=600)
    out = {}
    for pid, ab in t.execute("select paper_id, abstract from abstracts where abstract is not null and length(abstract) > 200"):
        w = (oa.get(pid) or '').rsplit('/', 1)[-1]
        if w:
            out[w] = ab
    return out


NN_SIM, NN_MARGIN, NEAR = 0.95, 0.03, 0.9     # validated on hand-checked samples of 30 + 15 (see STATUS.md)


def finalize_links(db):
    """submission_paper_best: one accepted lab paper per (submission, PI): exact normalised title; else a near-identical title (difflib ratio >= 0.9);
    else the SPECTER2-proximity nearest neighbour with sim >= 0.95 and a margin over the runner-up >= 0.03. Everything else stays in submission_paper_links."""
    import difflib
    best = {}
    for forum, pi, k, pid, pt, py, basis, sim, s2, hab, nc, rank, st in db.execute(
            'select l.forum, l.pi_key, l.k, l.paper_id, l.paper_title, l.paper_year, l.basis, l.sim, l.sim_2nd, l.cand_has_abstract, l.n_cands, l.rank, s.title '
            'from submission_paper_links l join submissions s using (forum) order by l.forum, l.pi_key, l.rank'):
        ratio = difflib.SequenceMatcher(None, norm_title(st), norm_title(pt)).ratio()
        if basis == 'title':
            how = 'title'
        elif ratio >= NEAR:
            how = 'title_near'
        elif sim is not None and sim >= NN_SIM and sim - (s2 or 0) >= NN_MARGIN:
            how = 'nn_strong'
        else:
            continue
        pri = {'title': 0, 'title_near': 1, 'nn_strong': 2}[how]
        cur = best.get((forum, pi))
        if cur is None or pri < cur[0] or (pri == cur[0] and sim > cur[8]):
            best[(forum, pi)] = (pri, forum, pi, k, pid, pt, py, how, sim, hab, ratio)
    db.executescript('drop table if exists submission_paper_best; create table submission_paper_best (forum text, pi_key text, k text, paper_id text, '
                     'paper_title text, paper_year int, basis text, sim real, cand_has_abstract int, title_ratio real)')
    db.executemany('insert into submission_paper_best values (?,?,?,?,?,?,?,?,?,?)', [(v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10]) for v in best.values()])
    db.commit()


def run_link(W):
    """Lab-paper link of every lab-tied submission: exact normalised title among the tied PI's lab papers, else the nearest neighbour by SPECTER2
    proximity (submission title [SEP] abstract against the lab paper's title [SEP] abstract, title alone where the store holds no abstract).
    Every top-3 candidate is stored with its similarity and basis; the accepted threshold is applied by the reader (submission_paper_links.basis)."""
    import numpy as np
    import pandas as pd
    db = sqlite3.connect(W / 'listing.sqlite')
    db.row_factory = sqlite3.Row
    subs = pd.read_sql("""select s.forum, s.year, s.title, s.abstract, s.tcdate, s.cdate, l.pi_key from submissions s join submission_labs l using (forum)
                          where l.role = 'pi' group by s.forum, l.pi_key""", db)
    subs['sy'] = [sub_year(r) for r in subs.to_dict('records')]
    P = pd.read_parquet(Path(e32.P.HOMOGENIZATION_STUDY) / 'work' / 'entropy32-20261123' / 'papers_scored.parquet', columns=['k', 'paper_id', 'oa', 'year', 'title', 'labs'])
    P['year'] = P.year.astype(int)
    keep = set(subs.pi_key)
    rows = []
    for r in P.itertuples():
        for pk in json.loads(r.labs or '[]'):
            if pk in keep:
                rows.append((pk, r.k, r.paper_id, r.oa, r.year, r.title))
    C = pd.DataFrame(rows, columns=['pi_key', 'k', 'paper_id', 'oa', 'year', 'title'])
    C['nt'] = C.title.map(norm_title)
    ab = lab_abstracts()
    C['abstract'] = C.oa.map(lambda w: ab.get(str(w).rsplit('/', 1)[-1]) if w else None)
    U = C.drop_duplicates('k').reset_index(drop=True)
    sys.path.insert(0, str(HERE.parent / 'embeddings'))
    import os as _os
    _os.environ.setdefault('EMB_BUDGET_SCALE', '2')
    import embed as EM
    emb = EM.Embedder('specter2_proximity')
    seqs = [emb.encode_abstract(t or '', a or '') for t, a in zip(U.title, U.abstract)]
    XC, _ = emb.embed(seqs)
    XC /= np.linalg.norm(XC, axis=1, keepdims=True).clip(1e-9)
    A = np.load(W / 'abstracts' / 'specter2_proximity_abstract.npz')
    XS = {k: v for k, v in zip(A['keys'], A['X'].astype(np.float32))}
    row_of_k = {k: i for i, k in enumerate(U.k)}
    has_ab = U.abstract.notna().to_numpy()
    byp = {pk: g for pk, g in C.groupby('pi_key')}
    db.executescript(LINK_SQL)
    out = []
    for r in subs.itertuples():
        g = byp.get(r.pi_key)
        if g is None or r.forum not in XS:
            continue
        g = g[(g.year >= r.sy - 1)]
        if not len(g):
            continue
        nt = norm_title(r.title)
        idx = np.array([row_of_k[k] for k in g.k])
        v = XS[r.forum] / max(np.linalg.norm(XS[r.forum]), 1e-9)
        sims = XC[idx] @ v
        order = np.argsort(-sims)
        exact = g.reset_index(drop=True).index[(g.nt == nt).to_numpy() & (len(nt) >= 20)].tolist()
        top = list(dict.fromkeys(exact + order[:3].tolist()))[:4]
        gg = g.reset_index(drop=True)
        s2 = float(sims[order[1]]) if len(order) > 1 else None
        for rank, j in enumerate(top):
            out.append((r.forum, r.pi_key, gg.k[j], gg.paper_id[j], gg.title[j], int(gg.year[j]), 'title' if j in exact else 'nn', float(sims[j]), s2,
                        int(has_ab[idx[j]]), len(gg), rank))
    db.executemany('insert into submission_paper_links values (?,?,?,?,?,?,?,?,?,?,?,?)', out)
    db.commit()
    finalize_links(db)
    print(json.dumps(dict(link_rows=len(out), tied_pairs=len(subs), candidates=len(U), with_abstract=int(has_ab.sum()))))
    (W / 'link_done').write_text(time.strftime('%Y-%m-%dT%H:%M:%S'))


if __name__ == '__main__':
    p = sys.argv[1]
    print(run_attribution(p))
    for r in counts(p):
        print(r)
