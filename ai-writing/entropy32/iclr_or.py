"""ICLR 2018-2025, ALL submissions through the owner's OpenReview account (X10: does peer review create the convergence?).

Authority: D-0097 (owner 2026-12-01) extends D-0047 / R-STU-27: the owner's account may list every public ICLR submission, rejected and withdrawn
ones included, and fetch their abstracts and PDFs for this study. Terms unchanged: >= 10 s between requests across processes (the shared lock of
tools/openreview_students.Client, reached through fieldft.ORClient), stop for the day on any 429/401/403/challenge/MFA (no retry, no evasion),
credentials only from ~/.config/cs-atlas/openreview.env, never printed, PDFs split to text and deleted, never an email= URL, nothing beyond ICLR.

Run directory (own RUN.json and papers.parquet; never mixed with field-300): studies/homogenization/work/iclr-or-20261201/
  openreview-cache/  every listing page ever requested (chmod 600); a page is never requested twice
  listing.sqlite     one row per submission: forum, year, title, abstract, keywords, primary_area, decision, venue, venueid, authors, cdate, pdf url
  papers.parquet     fetch plan: one row per submission with a PDF; shard 0 = the 20-paper pilot, then chunks of OR_CHUNK in priority order
                     2023, 2024, 2025, 2022 .. 2018 (hash order inside a year, so a partial year is a random sample, not "accepted first");
                     accepted papers already held from the D-0047 run are linked (shard -1, linked_run / linked_k), never re-fetched
  sections/ gpu/     the e32 layout (sections-<i>.sqlite with meta complete=1; gpu/scores-<i>.sqlite, emb-<i>.npz): `e32.py gpu` run unchanged
  abstracts/         detector v3 (one passage per abstract) + SPECTER2 proximity vectors of every listing abstract
  stops.jsonl        every stop-for-the-day with the URL that caused it (that URL is never requested again)

stages: list | plan | next | fetch I | gpu I | abstracts | status | paper | step-info
Exit codes: 0 ok; 75 budget reached (run again); 76 stopped for the day (the job re-queues for the next UTC day).
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'diversity'))      # fieldft.main does the same: `common.passages`
import e32  # noqa: E402
import fieldft  # noqa: E402

RUN_ID = 'iclr-or-20261201'
W = Path(os.environ.get('ICLR_OR_W') or Path(e32.P.HOMOGENIZATION_STUDY) / 'work' / RUN_ID)   # ICLR_OR_W: a scratch run dir for tests
OLD = Path(e32.P.HOMOGENIZATION_STUDY) / 'work' / 'entropy32-20261123-field'      # the D-0047 run (listing cache, held papers)
CHUNK = fieldft.OR_CHUNK
PILOT_N = 20
PRIORITY = [2023, 2024, 2025, 2022, 2021, 2020, 2019, 2018]
V1, V2 = 'https://api.openreview.net', 'https://api2.openreview.net'
ACCEPT = fieldft.ACCEPT


def work_dir(_id=None):
    W.mkdir(parents=True, exist_ok=True)
    return W


e32.work_dir = work_dir    # e32.stage_gpu / stage_paper and fieldft.cmd_fetch resolve their run directory through this


# ---------------------------------------------------------------- parsing (v1: plain values; v2: {'value': ...})
def val(c, k):
    v = c.get(k)
    return v.get('value') if isinstance(v, dict) and 'value' in v else v


def classify(text):
    """Decision class from a decision / venue string."""
    t = str(text or '').strip().lower()
    if not t:
        return None
    if re.fullmatch(r'iclr 20\d\d', t):          # 2020: an accepted paper's venue carries no presentation type
        return 'accept-unspecified'
    if 'desk' in t:
        return 'desk-reject'
    if 'withdraw' in t:
        return 'withdrawn'
    if 'workshop' in t:
        return 'invite-workshop'
    if 'reject' in t or 'submitted' in t:
        return 'reject'
    if re.search(r'oral|talk|top[- ]?5\s*%', t):
        return 'accept-oral'
    if re.search(r'spotlight|top[- ]?25\s*%', t):
        return 'accept-spotlight'
    if 'poster' in t:
        return 'accept-poster'
    if ACCEPT.search(t):
        return 'accept-unspecified'
    return None


def v1_decision(x):
    """(class, raw) from the decision replies when the page carries them, else from the venue string."""
    reps = (x.get('details') or {}).get('directReplies') or []
    for pat, keys in ((r'Decision|Acceptance', ('decision',)), (r'Meta_Review', ('recommendation', 'decision'))):
        for d in reps:
            if re.search(pat, d.get('invitation', '')):
                for k in keys:
                    raw = (d.get('content') or {}).get(k)
                    if raw and classify(raw):
                        return classify(raw), str(raw)
    c = x.get('content') or {}
    for raw in (c.get('venue'), c.get('venueid')):
        if raw and classify(raw):
            return classify(raw), str(raw)
    return None, str(c.get('venue') or '')


def as_list(v):
    if isinstance(v, str):
        try:
            v = json.loads(v.replace("'", '"'))
        except ValueError:
            return [v]
    return list(v) if isinstance(v, (list, tuple)) else ([] if v in (None, '') else [str(v)])


def row_of(x, year, api, source):
    c = x.get('content') or {}
    forum = x.get('forum') or x.get('id')
    if api == 'v1':
        dec, raw = v1_decision(x)
        venue, venueid = c.get('venue'), c.get('venueid') or c.get('venue_id')
        area = c.get('Please_choose_the_closest_area_that_your_submission_falls_into') or c.get('primary_area')
    else:
        venue, venueid = val(c, 'venue'), val(c, 'venueid')
        area = val(c, 'primary_area')
        vid = str(venueid or '')
        dec = (classify(vid.rsplit('/', 1)[-1]) if vid.count('/') >= 3 else None) or classify(venue)
        raw = str(venue or '')
        if vid.endswith('/Conference') and not dec:
            dec = 'accept-unspecified'
    pdf = val(c, 'pdf')
    if api == 'v1':
        pdf_url = (pdf if str(pdf).startswith('http') else V1 + str(pdf)) if pdf else None
    else:
        pdf_url = f'{V2}/pdf?id={forum}' if pdf else None
    return dict(forum=forum, year=year, number=x.get('number'), title=(val(c, 'title') or '').strip(), abstract=(val(c, 'abstract') or '').strip(),
                keywords=json.dumps(as_list(val(c, 'keywords'))), primary_area=area, decision=dec, decision_raw=raw, venue=venue, venueid=venueid,
                authors=json.dumps(as_list(val(c, 'authors'))), cdate=x.get('cdate'), tcdate=x.get('tcdate'), pdf_url=pdf_url, api=api, source=source,
                invitation=x.get('invitation') if isinstance(x.get('invitation'), str) else None)


# ---------------------------------------------------------------- listing: cached pages, a page is never requested twice
class Pages:
    def __init__(self, cl, dry=False):
        self.cl, self.dry, self.cache = cl, dry, W / 'openreview-cache'
        self.cache.mkdir(parents=True, exist_ok=True)
        os.chmod(self.cache, 0o700)
        self.requests = 0

    def page(self, label, url, params, off, old=None):
        f = self.cache / f'{label}-{off}.json'
        if f.exists():
            return json.loads(f.read_text()), params['limit']
        if old and (OLD / 'openreview-cache' / old).exists():      # D-0047 pages (same query, same offset): reused, not requested again
            g = OLD / 'openreview-cache' / old
            j = json.loads(g.read_text())
            return j, (1000 if len(j.get('notes') or []) > 500 else 500)     # the page size it was requested with, from its length
        if self.dry:
            return None, params['limit']
        j = self.cl.json(url, dict(params, offset=off))
        self.requests += 1
        f.write_text(json.dumps(j)); os.chmod(f, 0o600)
        return j, params['limit']

    def all(self, label, url, params, old_label=None):
        off, out, partial = 0, [], False
        while True:
            j, lim = self.page(label, url, params, off, f'{old_label}-{off}.json' if old_label else None)
            if j is None:
                return out, True
            notes = j.get('notes') or []
            out += notes
            if len(notes) < lim:
                return out, partial
            off += lim


def sources(year):
    """(label, api, base url, params, old cache label, source tag) for every query that lists one year."""
    if year <= 2023:
        inv = f'ICLR.cc/{year}/Conference/-/'
        det = {'details': 'directReplies'} if year <= 2020 else {}
        return [(f'v1-{year}-blind', V1 + '/notes', dict(invitation=inv + 'Blind_Submission', limit=500, **det), f'iclr{year}-blind', 'blind'),
                (f'v1-{year}-venueid', V1 + '/notes', {'content.venueid': f'ICLR.cc/{year}/Conference', 'limit': 500}, f'iclr{year}-venueid', 'venueid'),
                (f'v1-{year}-withdrawn', V1 + '/notes', dict(invitation=inv + 'Withdrawn_Submission', limit=500), None, 'withdrawn'),
                (f'v1-{year}-desk', V1 + '/notes', dict(invitation=inv + 'Desk_Rejected_Submission', limit=500), None, 'desk')]
    out = []
    for tag, vid in (('accepted', ''), ('rejected', '/Rejected_Submission'), ('withdrawn', '/Withdrawn_Submission'), ('desk', '/Desk_Rejected_Submission')):
        out.append((f'v2-{year}-{tag}', V2 + '/notes', {'content.venueid': f'ICLR.cc/{year}/Conference{vid}', 'limit': 500}, None, tag))
    return out


SUBM_SQL = '''create table if not exists submissions (forum text primary key, year int, number text, title text, abstract text, keywords text, primary_area text,
    decision text, decision_raw text, venue text, venueid text, authors text, cdate text, tcdate text, pdf_url text, api text, source text, invitation text);
    create table if not exists meta (key text primary key, value text);'''
RANK = {'accept-oral': 5, 'accept-spotlight': 5, 'accept-poster': 5, 'accept-unspecified': 4, 'desk-reject': 3, 'withdrawn': 3, 'invite-workshop': 2, 'reject': 1}


def merge_rows(rows):
    """One row per forum: the most specific decision wins; a field empty in one source is filled from another."""
    best = {}
    for r in rows:
        b = best.get(r['forum'])
        if b is None:
            best[r['forum']] = r; continue
        hi, lo = (r, b) if RANK.get(r['decision'], 0) > RANK.get(b['decision'], 0) else (b, r)
        best[r['forum']] = {k: (hi[k] if hi[k] not in (None, '', '[]') else lo[k]) for k in hi}
    return list(best.values())


def cmd_list(a):
    W.mkdir(parents=True, exist_ok=True)
    stops = stopped_urls()   # noqa: F841  (reading it creates nothing; kept for symmetry with fetch)
    cl = None
    if not a.dry:
        try:
            cl = fieldft.ORClient(budget=100000)
        except fieldft.ORStop as e:
            print(json.dumps(dict(stopped_for_the_day=str(e)[:200]))); sys.exit(76)
    P = Pages(cl, dry=a.dry)
    db = sqlite3.connect(W / 'listing.sqlite')
    db.executescript(SUBM_SQL)
    years = [int(y) for y in a.years.split(',')] if a.years else sorted(PRIORITY)
    try:
        for y in years:
            if (db.execute("select value from meta where key=?", (f'year-{y}',)).fetchone() or [None])[0] == 'complete':
                continue
            rows, partial = [], False
            for label, url, params, old, tag in sources(y):
                notes, part = P.all(label, url, params, old)
                partial |= part
                rows += [row_of(x, y, 'v1' if y <= 2023 else 'v2', tag) for x in notes if (x.get('forum') or x.get('id'))]
                print(json.dumps(dict(year=y, source=tag, notes=len(notes), requests=P.requests)), flush=True)
            rows = merge_rows(rows)
            for r in rows:
                if not r['decision']:
                    r['decision'] = 'unknown'
            db.executemany('insert or replace into submissions values (:forum,:year,:number,:title,:abstract,:keywords,:primary_area,:decision,:decision_raw,'
                           ':venue,:venueid,:authors,:cdate,:tcdate,:pdf_url,:api,:source,:invitation)', rows)
            db.execute('insert or replace into meta values (?,?)', (f'year-{y}', 'partial-dry' if partial else 'complete'))
            db.commit()
            print(json.dumps(dict(year=y, submissions=len(rows), requests=P.requests)), flush=True)
    except fieldft.ORStop as e:
        db.commit()
        print(json.dumps(dict(stopped_for_the_day=str(e)[:200]))); sys.exit(76)
    done = all((db.execute("select value from meta where key=?", (f'year-{y}',)).fetchone() or [None])[0] == 'complete' for y in years)
    if done and not a.years:
        db.execute("insert or replace into meta values ('complete', ?)", (time.strftime('%Y-%m-%dT%H:%M:%S'),))
        db.commit()
    db.close()
    os.chmod(W / 'listing.sqlite', 0o600)
    cmd_counts(a)


def cmd_attribute(_a=None):
    import iclr_labs
    d = sqlite3.connect(W / 'listing.sqlite')
    n = d.execute('select count(*) from submissions').fetchone()[0]
    if (d.execute("select value from meta where key='attr_n'").fetchone() or [None])[0] == str(n):
        print('attribution current'); return
    d.close()
    print(json.dumps(dict(attributed=iclr_labs.run_attribution(str(W / 'listing.sqlite')))))
    d = sqlite3.connect(W / 'listing.sqlite')
    d.execute("insert or replace into meta values ('attr_n', ?)", (str(n),)); d.commit(); d.close()
    os.chmod(W / 'listing.sqlite', 0o600)
    for r in iclr_labs.counts(str(W / 'listing.sqlite')):
        print(r)


def cmd_link(a):
    import iclr_labs
    if (W / 'link_done').exists() and not a.force:
        print('links current'); return
    iclr_labs.run_link(W)


def cmd_counts(_a=None):
    db = sqlite3.connect(f'file:{W / "listing.sqlite"}?mode=ro', uri=True)
    rows = db.execute('select year, decision, count(*) from submissions group by 1, 2').fetchall()
    decs = sorted({d for _, d, _ in rows})
    print('year ' + ' '.join(f'{d:>18}' for d in decs) + '   total')
    for y in sorted({r[0] for r in rows}):
        c = {d: n for yy, d, n in rows if yy == y}
        print(f'{y} ' + ' '.join(f'{c.get(d, 0):>18}' for d in decs) + f'   {sum(c.values())}')
    n, pdf = db.execute('select count(*), sum(pdf_url is not null) from submissions').fetchone()
    print(json.dumps(dict(total=n, with_pdf_url=pdf, complete=(db.execute("select value from meta where key='complete'").fetchone() or [None])[0])))


# ---------------------------------------------------------------- plan: link held papers, chunk the rest
def norm_title(t):
    return re.sub(r'[^a-z0-9]+', ' ', str(t or '').lower()).strip()


def held_index():
    """{forum: (run, k)} and {normalised title: [(run, k, year)]} of ICLR papers already split in the D-0047 field-300 run."""
    import pandas as pd
    T = pd.read_parquet(OLD / 'papers.parquet')
    ok = set()
    for f in sorted((OLD / 'sections').glob('sections-*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        ok |= {r[0] for r in db.execute('select k from sections where main_words > 0')}
        db.close()
    T = T[T.k.isin(ok) & T.v.isin(['iclr-or', 'iclr-arxiv'])]
    by_forum, by_title = {}, {}
    for r in T.itertuples():
        m = re.search(r'[?&]id=([^&]+)', str(r.landing))
        if m and r.v == 'iclr-or':
            by_forum[m.group(1)] = ('entropy32-20261123-field', r.k)
        by_title.setdefault(norm_title(r.title), []).append(('entropy32-20261123-field', r.k, int(r.year)))
    return by_forum, by_title


def cmd_plan(a):
    import pandas as pd
    if (W / 'papers.parquet').exists() and not a.force:
        print('plan exists (shards are fixed once fetching starts; --force to rebuild)'); return
    db = sqlite3.connect(f'file:{W / "listing.sqlite"}?mode=ro', uri=True)
    if not db.execute("select value from meta where key='complete'").fetchone() and not a.force:
        print('listing not complete'); sys.exit(2)
    L = pd.read_sql('select forum, year, title, decision, pdf_url from submissions', db)
    tied = {r[0] for r in db.execute('select forum from lab_tied')}      # iclr_labs.py attribute (owner 2026-12-01: lab-tied submissions first)
    L['lab_tied'] = L.forum.isin(tied)
    by_forum, by_title = held_index()
    lr, lk, how = [], [], []
    for r in L.itertuples():
        hit = by_forum.get(r.forum)
        h = 'forum'
        if hit is None and str(r.decision).startswith('accept'):
            c = [x for x in by_title.get(norm_title(r.title), []) if abs(x[2] - int(r.year)) <= 1]
            hit, h = ((c[0][0], c[0][1]), 'title') if len(c) == 1 else (None, None)
        lr.append(hit[0] if hit else None); lk.append(hit[1] if hit else None); how.append(h if hit else None)
    L['linked_run'], L['linked_k'], L['linked_by'] = lr, lk, how
    L['k'] = 'OR_' + L.forum
    L['rank'] = L.forum.map(lambda f: hashlib.sha1(f.encode()).hexdigest())
    L['prio'] = L.year.map({y: i for i, y in enumerate(PRIORITY)})
    L = L.sort_values(['prio', 'rank']).reset_index(drop=True)
    todo = L.linked_k.isna() & L.pdf_url.notna() & (L.lab_tied | a.include_nonlab)
    L['shard'] = -1
    L.loc[~L.lab_tied & ~a.include_nonlab, 'shard'] = -2      # not lab-tied: no PDF until the coordinator says so (plan --include-nonlab)
    pil = L[todo & (L.year == 2023)].head(PILOT_N).index
    L.loc[pil, 'shard'] = 0
    rest = L[todo & ~L.index.isin(pil)].index
    L.loc[rest, 'shard'] = 1 + (pd.Series(range(len(rest))) // CHUNK).values
    L['paper_id'], L['v'], L['home_school'], L['kind'], L['work'] = L.k, 'iclr-or', 'iclr-or', 'pdf', None
    L['pdf'], L['landing'], L['path'] = L.pdf_url, 'https://openreview.net/forum?id=' + L.forum, L.pdf_url
    L = L.drop(columns=['pdf_url', 'rank', 'prio'])
    L.to_parquet(W / 'papers.parquet')
    nsh = int(L.shard.max()) + 1
    per_year = {int(y): int(n) for y, n in L[L.shard >= 0].groupby('year').size().items()}
    (W / 'RUN.json').write_text(json.dumps(dict(
        id=RUN_ID, nshards=nsh, schools=['iclr-or'], papers=len(L), to_fetch=int((L.shard >= 0).sum()), linked=int(L.linked_k.notna().sum()),
        lab_tied=int(L.lab_tied.sum()), include_nonlab=bool(a.include_nonlab), chunk_size=CHUNK, pilot=dict(shard=0, n=len(pil)),
        priority=PRIORITY, to_fetch_by_year=per_year, built=time.strftime('%Y-%m-%dT%H:%M:%S'),
        source='openreview ICLR 2018-2025, all submissions (D-0097 extends D-0047)'), indent=1))
    print(json.dumps(dict(papers=len(L), to_fetch=int((L.shard >= 0).sum()), linked=int(L.linked_k.notna().sum()), linked_by=L.linked_by.value_counts().to_dict(),
                          chunks=nsh - 1, to_fetch_by_year=per_year)))


# ---------------------------------------------------------------- fetch: fieldft.cmd_fetch with a stop memory
def stopped_urls():
    f = W / 'stops.jsonl'
    if not f.exists():
        return set()
    return {json.loads(x)['url'] for x in f.read_text().splitlines() if x.strip()}


def day_utc():
    return time.strftime('%Y-%m-%d', time.gmtime())


class StopMemoryClient(fieldft.ORClient):
    """A URL that caused a stop-for-the-day is never requested again (no retry): a later run records it as a failed paper instead of repeating it."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.skip = stopped_urls()

    def get(self, url):
        if url in self.skip:
            return None, 'earlier stop on this URL (not retried)'
        try:
            return super().get(url)
        except fieldft.ORStop:
            with open(W / 'stops.jsonl', 'a') as f:
                f.write(json.dumps(dict(url=url, day=day_utc(), at=time.strftime('%Y-%m-%dT%H:%M:%S'))) + '\n')
            raise


def cmd_fetch(a):
    fieldft.ORClient = StopMemoryClient
    try:
        fieldft.cmd_fetch(SimpleNamespace(i=a.i, budget=a.budget, id=RUN_ID))
    except fieldft.ORStop as e:
        print(json.dumps(dict(chunk=a.i, stopped_for_the_day=str(e)[:200]))); sys.exit(76)


def chunk_complete(i):
    f = W / 'sections' / f'sections-{i}.sqlite'
    if not f.exists():
        return False
    db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
    try:
        return dict(db.execute('select key, value from meta')).get('complete') == '1'
    finally:
        db.close()


def cmd_next(a):
    """Print what the chain does next: a chunk id, `wait` (pilot done, PILOT_OK missing), `halt` or `done`."""
    if (W / 'HALT').exists():
        print('halt'); return
    n = json.loads((W / 'RUN.json').read_text())['nshards']
    if not chunk_complete(0):
        print(0); return
    if not (W / 'gpu' / 'complete-0').exists():
        print('gpu0'); return      # the pilot's scores are not finished (the job re-submits the GPU task)
    if not (W / 'PILOT_OK').exists():
        print('wait'); return
    for i in range(1, n):
        if not chunk_complete(i):
            print(i); return
    print('done')


def chunk_stats(i):
    f = W / 'sections' / f'sections-{i}.sqlite'
    db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
    ok = db.execute('select count(*) from sections where main_words > 0').fetchone()[0]
    fails = dict(db.execute('select why, count(*) from fails group by why').fetchall())
    return ok, fails


def cmd_check(a):
    """After a chunk: stop the chain (HALT file) when the fetch is mostly failing; the pilot (chunk 0) must also have GPU scores, then PILOT_OK is written."""
    ok, fails = chunk_stats(a.i)
    n = ok + sum(fails.values())
    res = dict(chunk=a.i, ok=ok, fails=fails)
    bad = n >= 20 and ok / n < (0.6 if a.i == 0 else 0.3)
    if a.i == 0 and not bad:
        g = W / 'gpu' / 'scores-0.sqlite'
        scored = sqlite3.connect(f'file:{g}?mode=ro', uri=True).execute('select count(distinct k) from scores').fetchone()[0] if g.exists() else 0
        res['scored'] = scored
        bad = scored < 0.9 * ok
        if not bad:
            (W / 'PILOT_OK').write_text(json.dumps(dict(at=time.strftime('%Y-%m-%dT%H:%M:%S'), by='automatic check (>= 60% ok, GPU scores for >= 90% of the ok papers)', **res)))
    print(json.dumps(res))
    if bad:
        (W / 'HALT').write_text(json.dumps(res))
        sys.exit(3)


def cmd_gpu_missing(_a=None):
    n = json.loads((W / 'RUN.json').read_text())['nshards']
    print(*[i for i in range(n) if chunk_complete(i) and not (W / 'gpu' / f'complete-{i}').exists()][:6])


def cmd_gpu(a):
    e32.stage_gpu(SimpleNamespace(id=RUN_ID, shard=a.i, budget=a.budget))


def cmd_paper(a):
    e32.stage_paper(SimpleNamespace(id=RUN_ID))


def cmd_status(_a=None):
    import pandas as pd
    P = pd.read_parquet(W / 'papers.parquet')
    stat = {}
    for f in sorted((W / 'sections').glob('sections-*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        for k, in db.execute('select k from sections'):
            stat[k] = 'ok'
        for k, why in db.execute('select k, why from fails'):
            stat[k] = 'fail: ' + why
        db.close()
    P['status'] = [('linked to ' + str(r.linked_run) + ':' + str(r.linked_k)) if r.linked_k else ('not lab-tied (held)' if r.shard == -2 else 'no pdf url' if not r.path else stat.get(r.k, 'pending')) for r in P.itertuples()]
    P['status_class'] = P.status.str.replace(r'[:].*', '', regex=True)
    P[['k', 'forum', 'year', 'decision', 'shard', 'status']].to_parquet(W / 'paper_status.parquet')
    out = {int(y): g.status_class.value_counts().to_dict() for y, g in P.groupby('year')}
    print(json.dumps(out))
    print(json.dumps(dict(total=len(P), by_status=P.status_class.value_counts().to_dict(), gpu_chunks_complete=len(list((W / 'gpu').glob('complete-*'))),
                          to_fetch=int((P.shard >= 0).sum()))))


# ---------------------------------------------------------------- abstracts: detector v3 (one passage each) + SPECTER2 proximity
def cmd_abstracts(a):
    """SPECTER2 proximity vectors first (minutes), then detector v3 in resumable parts of 2,000 abstracts (budget --budget s; exit 75 = run again)."""
    import numpy as np
    import pandas as pd
    import torch
    out = W / 'abstracts'
    (out / 'det').mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(f'file:{W / "listing.sqlite"}?mode=ro', uri=True)
    L = pd.read_sql("select forum, year, title, abstract from submissions where abstract is not null and length(abstract) > 0 order by forum", db)
    if (out / 'complete').exists() and json.loads((out / 'complete').read_text()).get('n') == len(L):
        print('abstracts complete'); return
    t0 = time.time()
    print(json.dumps(dict(abstracts=len(L), gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)), flush=True)
    npz = out / 'specter2_proximity_abstract.npz'
    have = set(np.load(npz)['keys']) if npz.exists() else set()
    if have != set(L.forum):
        sys.path.insert(0, str(e32.HERE.parent / 'embeddings'))
        os.environ.setdefault('EMB_BUDGET_SCALE', '2')
        import embed as EM
        emb = EM.Embedder('specter2_proximity')
        seqs = [emb.encode_abstract(r.title or '', r.abstract) for r in L.itertuples()]
        X, _ = emb.embed(seqs)
        np.savez(out / 'tmp.npz', keys=np.array(L.forum.tolist(), dtype='U64'), X=X.astype(np.float16))
        (out / 'tmp.npz').replace(npz)
        (out / 'specter2_revision.txt').write_text(emb.revision)
        del emb
        torch.cuda.empty_cache()
        print(json.dumps(dict(specter2_done=len(L), seconds=round(time.time() - t0))), flush=True)
    if a.no_detector:
        return
    sys.path.insert(0, str(e32.HERE.parent / 'detector_v3'))
    import v3common as V3
    import detector as D2
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    V = V3.V
    data = e32.MAIN_AIW / 'detector_v3'
    op = json.load(open(data / 'results' / 'operating_point.json'))
    tok = AutoTokenizer.from_pretrained(data / 'models' / 'all' / 'model')
    model = AutoModelForSequenceClassification.from_pretrained(data / 'models' / 'all' / 'model').cuda().eval()
    done = set()
    for f in out.glob('det/part-*.parquet'):
        done |= set(pd.read_parquet(f, columns=['forum']).forum)
    todo = L[~L.forum.isin(done)]
    for c0 in range(0, len(todo), 2000):
        if time.time() - t0 > a.budget:
            print(json.dumps(dict(detector_remaining=len(todo) - c0))); sys.exit(75)
        part = todo.iloc[c0:c0 + 2000]
        rows = [(r.forum, j, p) for r in part.itertuples() for j, p in enumerate(V.passages(r.abstract) or [r.abstract])]
        p = D2.predict(model, tok, [V.norm(x[2]) for x in rows], bs=128)
        z = np.log(np.clip(p, 1e-300, None)) - np.log(np.clip(1 - p, 1e-300, None))
        recs = []
        for (k, j, t), zz in zip(rows, z):
            n_w = len(t.split()); mc = V.quality(t)['midcap']
            ab = int(n_w < op['abstain_words'] or mc > op['midcap_cut'])
            recs.append(dict(forum=k, passage=j, words=n_w, midcap=mc, z=float(zz), abstain=ab, flagged=int((not ab) and zz >= op['thr_z'])))
        pd.DataFrame(recs).to_parquet(out / 'det' / f'part-{len(list((out / "det").glob("part-*")))}-{c0}.parquet')
        print(json.dumps(dict(detector_done=c0 + len(part), of=len(todo), seconds=round(time.time() - t0))), flush=True)
    D = pd.concat([pd.read_parquet(f) for f in sorted(out.glob('det/part-*.parquet'))])
    D.to_parquet(out / 'abstract_detector_v3.parquet')
    (out / 'complete').write_text(json.dumps(dict(at=time.strftime('%Y-%m-%dT%H:%M:%S'), n=len(L), model='specter2_proximity', revision=(out / 'specter2_revision.txt').read_text(),
                                                  detector='v3 all, one passage per abstract (abstain < %d words); calibrated on full-text passages' % op['abstain_words'])))
    print(json.dumps(dict(done=len(L), flagged=int(D.flagged.sum()), abstained=int(D.abstain.sum()))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['check', 'gpu-missing', 'list', 'attribute', 'link', 'counts', 'plan', 'next', 'fetch', 'gpu', 'paper', 'status', 'abstracts'])
    ap.add_argument('i', type=int, nargs='?', default=0)
    ap.add_argument('--years', default='')
    ap.add_argument('--budget', type=int, default=3000)
    ap.add_argument('--dry', action='store_true', help='list: read the cache only, never request')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--no-detector', action='store_true', help='abstracts: SPECTER2 vectors only')
    ap.add_argument('--include-nonlab', action='store_true', help='plan: also fetch PDFs of submissions that are not lab-tied (only when the coordinator says so)')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd.replace('-', '_')](a)


if __name__ == '__main__':
    main()
