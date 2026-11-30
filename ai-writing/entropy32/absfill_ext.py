"""Abstracts from outside OpenAlex for the lab papers the How much AI page still cannot count (owner 2026-11-30: "run that pass").

After absfill.py, ~34k lab papers (2016-2025) had neither a usable full text nor an English OpenAlex abstract of >= 50 words; most are Springer
(10.1007) and Elsevier (10.1016) DOIs whose publishers withhold abstracts from OpenAlex. This asks, in order, and stops at the first that gives one:
  s2        Semantic Scholar graph API: POST /paper/batch by DOI (500 ids a request; arXiv DOIs as ARXIV:<id>), /paper/search/match by title
            for papers without a DOI. The project key (~/.config/cs-atlas/s2.env, never printed); 1 request per 1.1 s on the shared host stamp.
  crossref  api.crossref.org/works/<doi> `abstract` (JATS, tags stripped), what the publisher deposited; 1 request per 1.1 s on the shared stamp.
  core      CORE v3 search by DOI (the project's key), only while the collectors' CORE slot lock is free (it is skipped, never waited on).
The abstract is only scored (v1 detector, absfill_gpu.slurm), never published or redistributed. Same eligibility as absfill.py: English (>= 97%
ASCII, no language field here), >= 50 words, a title.

stages (WORK = entropy32-<id>/absfill/ext/; every stage resumable, one row per paper in ext.sqlite)
  targets            uncounted papers from the words frame (ai40 run) -> targets.parquet
  s2 | crossref | core [--budget S]   fetch for the targets without an abstract yet
  texts              eligible abstracts -> absfill/emb/texts.sqlite (paper_id 'W<id>', src = source), then run absfill_gpu.slurm with ABS_ROUND=ext
  status
"""
import argparse
import fcntl
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import absfill as AF  # noqa: E402
import e32  # noqa: E402
import school_web as SW  # noqa: E402

UA = 'HomogenizingScienceResearch/0.2 (academic metadata inventory)'
GAP = 1.1
FRAME = Path(e32.P.HOMOGENIZATION_STUDY) / 'work' / 'ai40-20261130' / 'words' / 'frame.parquet'


def wdir(a):
    d = AF.wdir(a) / 'ext'
    d.mkdir(parents=True, exist_ok=True)
    return d


def db(a):
    c = sqlite3.connect(wdir(a) / 'ext.sqlite', timeout=600)
    c.execute('create table if not exists abs (k text primary key, w int, source text, status text, title text, abstract text, at text)')
    return c


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw)), flush=True)


def clean(t):
    t = re.sub(r'<[^>]+>', ' ', t or '')
    t = re.sub(r'^\s*(abstract|summary)\s*[:.\-—]?\s*', '', t, flags=re.I)
    return ' '.join(t.split())


def eligible(title, ab):
    return bool(title) and len(ab.split()) >= AF.MIN_WORDS and AF.english(None, ab)


def cmd_targets(a):
    import pandas as pd
    fr = pd.read_parquet(a.frame, columns=['paper_id', 'ai_share', 'flag_abstract'])
    un = set(fr.loc[fr['ai_share'].isna() & fr['flag_abstract'].isna(), 'paper_id'])
    lat = pd.read_parquet(e32.work_dir(a.id) / 'papers_latest.parquet', columns=['k', 'paper_id', 'oa', 'doi', 'title', 'year', 'home_school'])
    t = lat[lat['paper_id'].isin(un) & lat['oa'].fillna('').str.match(r'^W\d+$')].drop_duplicates('paper_id').copy()
    t['w'] = t['oa'].str[1:].astype('int64')
    t.to_parquet(wdir(a) / 'targets.parquet', index=False)
    log(targets=len(t), with_doi=int(t['doi'].notna().sum()))


def todo(a, c):
    import pandas as pd
    t = pd.read_parquet(wdir(a) / 'targets.parquet')
    have = {r[0] for r in c.execute("select k from abs where status = 'ok'")}
    tried = {(r[0], r[1]) for r in c.execute('select k, source from abs')}
    return t[~t['k'].isin(have)], tried


def put(c, k, w, source, status, title='', ab=''):
    # one row per paper: an 'ok' row is never replaced; a miss records the last source tried (in `tried` via a source-tagged key)
    if status == 'ok':
        c.execute('insert or replace into abs values (?,?,?,?,?,?,?)', (k, w, source, status, title, ab, time.strftime('%Y-%m-%dT%H:%M:%S')))
    else:
        c.execute('insert or ignore into abs values (?,?,?,?,?,?,?)', (f'{k}#{source}', w, source, status, '', '', time.strftime('%Y-%m-%dT%H:%M:%S')))


def s2_key():
    for line in open(os.path.expanduser('~/.config/cs-atlas/s2.env')):
        if line.startswith('S2_API_KEY='):
            return line.strip().split('=', 1)[1].strip('"\'')
    raise SystemExit('no S2_API_KEY')


def s2_id(doi):
    d = doi.lower()
    return 'ARXIV:' + d.split('arxiv.', 1)[1] if d.startswith('10.48550/arxiv.') else 'DOI:' + doi


def cmd_s2(a):
    import requests
    c = db(a)
    t, tried = todo(a, c)
    t = t[~t['k'].map(lambda k: (f'{k}#s2', 's2') in tried)]
    s = requests.Session(); s.headers.update({'User-Agent': UA, 'x-api-key': s2_key()})
    t0, n = time.time(), dict(ok=0, miss=0)
    by_doi = t[t['doi'].notna()]
    for i in range(0, len(by_doi), 500):
        if time.time() - t0 > a.budget:
            break
        chunk = by_doi.iloc[i:i + 500]
        for attempt in range(12):   # the key is shared: a 429 run backs off up to 10 minutes a try (2026-11-30: 6 short tries were not enough)
            with SW.shared_origin_slot('api.semanticscholar.org', GAP):
                try:
                    r = s.post('https://api.semanticscholar.org/graph/v1/paper/batch', params={'fields': 'title,abstract'},
                               json={'ids': [s2_id(d) for d in chunk['doi']]}, timeout=(15, 300))
                except requests.RequestException as e:
                    log(s2_error=type(e).__name__); r = None
            if r is not None and r.status_code == 200:
                break
            time.sleep(min(600, 30 * (attempt + 1)) if r is None or r.status_code in (429, 500, 502, 503, 504) else 5)
        else:
            raise SystemExit('S2 batch failed repeatedly')
        for row, res in zip(chunk.itertuples(index=False), r.json()):
            ab = clean((res or {}).get('abstract'))
            if res and eligible(res.get('title') or row.title, ab):
                put(c, row.k, row.w, 's2', 'ok', res.get('title') or row.title, ab); n['ok'] += 1
            else:
                put(c, row.k, row.w, 's2', 'none' if not res else 'short'); n['miss'] += 1
        c.commit()
        log(s2_batch=i // 500 + 1, of=(len(by_doi) + 499) // 500, **n)
    for row in t[t['doi'].isna()].itertuples(index=False):   # no DOI: title match, one request each
        if time.time() - t0 > a.budget:
            break
        if not row.title:
            continue
        with SW.shared_origin_slot('api.semanticscholar.org', GAP):
            try:
                r = s.get('https://api.semanticscholar.org/graph/v1/paper/search/match', params={'query': row.title[:300], 'fields': 'title,abstract,year'}, timeout=(15, 60))
            except requests.RequestException:
                continue
        res = (r.json().get('data') or [None])[0] if r.status_code == 200 else None
        ok = res and AF_title_same(res.get('title'), row.title) and (not res.get('year') or abs(int(res['year']) - int(row.year)) <= 1)
        ab = clean(res.get('abstract')) if ok else ''
        if ok and eligible(row.title, ab):
            put(c, row.k, row.w, 's2', 'ok', row.title, ab); n['ok'] += 1
        else:
            put(c, row.k, row.w, 's2', 'none'); n['miss'] += 1
        if (n['ok'] + n['miss']) % 100 == 0:
            c.commit(); log(s2_title=True, **n)
    c.commit()
    log(s2_done=True, **n)


def AF_title_same(x, y):
    """Normalised titles equal (case, punctuation, spacing): a title match must be the same paper, not a near neighbour."""
    def norm(s):
        return re.sub(r'[^a-z0-9]+', '', (s or '').lower())
    return bool(x) and norm(x) == norm(y)


def cmd_crossref(a):
    import requests
    c = db(a)
    t, tried = todo(a, c)
    t = t[t['doi'].notna() & ~t['doi'].fillna('').str.lower().str.startswith('10.48550/') & ~t['k'].map(lambda k: (f'{k}#crossref', 'crossref') in tried)]
    s = requests.Session(); s.headers['User-Agent'] = UA
    t0, n = time.time(), dict(ok=0, miss=0)
    for row in t.itertuples(index=False):
        if time.time() - t0 > a.budget:
            break
        r = None
        for attempt in range(4):
            with SW.shared_origin_slot('api.crossref.org', GAP):
                try:
                    r = s.get('https://api.crossref.org/works/' + requests.utils.quote(row.doi, safe='/'), timeout=(15, 60))
                except requests.RequestException:
                    r = None
            if r is not None and r.status_code in (200, 404):
                break
            time.sleep(min(120, 15 * (attempt + 1)))
        if r is None or r.status_code not in (200, 404):
            continue
        m = r.json().get('message', {}) if r.status_code == 200 else {}
        ab = clean(m.get('abstract'))
        title = ' '.join(re.sub(r'<[^>]+>', ' ', (m.get('title') or [row.title or ''])[0]).split())
        if eligible(title, ab):
            put(c, row.k, row.w, 'crossref', 'ok', title, ab); n['ok'] += 1
        else:
            put(c, row.k, row.w, 'crossref', 'none'); n['miss'] += 1
        if (n['ok'] + n['miss']) % 200 == 0:
            c.commit(); log(crossref=True, done=n['ok'] + n['miss'], of=len(t), **n)
    c.commit()
    log(crossref_done=True, **n)


def cmd_core(a):
    import requests
    c = db(a)
    t, tried = todo(a, c)
    t = t[t['doi'].notna() & ~t['k'].map(lambda k: (f'{k}#core', 'core') in tried)]
    tok = None
    for line in open(os.path.expanduser('~/.config/cs-atlas/core.env')):
        if line.startswith('CORE_API_KEY='):
            tok = line.strip().split('=', 1)[1].strip('"\'')
    if not tok:
        raise SystemExit('no CORE_API_KEY')
    lock = (Path(e32.P.FT_LOGS) / 'run_steps-core.lock').open('a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log(core='skipped: the collectors hold the CORE slot'); return
    s = requests.Session(); s.headers.update({'User-Agent': UA, 'Authorization': 'Bearer ' + tok})
    t0, n = time.time(), dict(ok=0, miss=0)
    for row in t.itertuples(index=False):
        if time.time() - t0 > a.budget:
            break
        with SW.shared_origin_slot('api.core.ac.uk', GAP):
            try:
                r = s.get('https://api.core.ac.uk/v3/search/works/', params={'q': f'doi:"{row.doi}"', 'limit': 3}, timeout=(15, 120))
            except requests.RequestException:
                continue
        if r.status_code == 429:
            log(core='rate limited: stopping for this run'); break
        hits = r.json().get('results', []) if r.status_code == 200 else []
        hit = next((h for h in hits if (h.get('doi') or '').lower() == row.doi.lower()), None)
        ab = clean(hit.get('abstract')) if hit else ''
        if hit and eligible(hit.get('title') or row.title, ab):
            put(c, row.k, row.w, 'core', 'ok', hit.get('title') or row.title, ab); n['ok'] += 1
        else:
            put(c, row.k, row.w, 'core', 'none'); n['miss'] += 1
        if (n['ok'] + n['miss']) % 200 == 0:
            c.commit(); log(core=True, **n)
    c.commit()
    log(core_done=True, **n)


def cmd_texts(a):
    import hashlib
    c = db(a)
    rows = c.execute("select w, title, abstract, source from abs where status = 'ok'").fetchall()
    tx = sqlite3.connect(AF.wdir(a) / 'emb' / 'texts.sqlite', timeout=600)
    tx.executemany('insert or ignore into abstracts values (?,?,?,?,?,?)', ((f'W{w}', t, ab, f'ext-{src}', len(ab.split()),
                   hashlib.sha1((t + ' ' + ab).encode('utf-8', 'ignore')).hexdigest()[:16]) for w, t, ab, src in rows))
    tx.commit(); tx.close()
    log(texts_added=len(rows), by_source=dict(c.execute("select source, count(*) from abs where status = 'ok' group by source").fetchall()))


def cmd_status(a):
    c = db(a)
    print(json.dumps(dict(by=c.execute("select source, status, count(*) from abs group by source, status").fetchall())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['targets', 's2', 'crossref', 'core', 'texts', 'status'])
    ap.add_argument('--id', default='20261123')
    ap.add_argument('--frame', default=str(FRAME))
    ap.add_argument('--budget', type=int, default=3300)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
