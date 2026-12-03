"""L-code step 2: dependency manifests of each paper's own repository at the last commit on or before (paper date + 3 months).

GitHub REST API only (api.github.com), a polite single-process fetcher with resumable state in OUT/repos.sqlite. Per repo: 1 call for the commit
(commits?until=), 1 for the recursive tree, 1 per manifest (contents, max MAXMAN). The rate limit headers are read after every call; the fetcher stops (state
kept) when remaining <= RESERVE and the reset is more than MAX_WAIT s away, so a rerun carries over to the next window. A token is read from
~/.config/cs-atlas/github.env (GITHUB_TOKEN=...) if that file exists; it is never printed. Without one the API allows 60 calls/hour per IP.

  codedeps_fetch.py plan [--per 3]       lab-stratified queue: per (lab, year) the papers in seeded random order; a paper's priority = its best rank in any of its
                                         lab-years; repos are fetched in priority order (priority <= --per is the stratified sample)
  codedeps_fetch.py run [--limit N] [--calls-per-hour 3800] [--max-prio P]   fetch the next unfetched repos of the queue; sleeps through rate-limit windows
  codedeps_fetch.py status
"""
import argparse
import base64
import http.client
import json
import ssl
import random
import re
import signal
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from codedeps_parse import parse_manifest, MANIFEST_RX  # noqa: E402

OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/codedeps')
DATES = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/k1/dates.parquet')
RESERVE, MAXMAN = 100, 5
ORDER = {'requirements': 0, 'environment': 1, 'pyproject': 2, 'setup': 3, 'pipfile': 4, 'package': 4, 'go': 4, 'cargo': 4, 'description': 4}
SKIP_DIR = re.compile(r'(^|/)(docs?|tests?|examples?|node_modules|third[_-]party|vendor|\\.github|benchmarks?|scripts?)/', re.I)
CTX = ssl.create_default_context(cafile=next((p for p in ('/etc/pki/tls/certs/ca-bundle.crt', '/etc/ssl/certs/ca-certificates.crt') if Path(p).exists()), None))
UA = 'academic-software-dependency-survey/1.0 (research; rate-limited)'
STATE = {'remaining': None, 'reset': 0}


def token():
    f = Path.home() / '.config' / 'cs-atlas' / 'github.env'
    if f.exists():
        for ln in f.read_text().splitlines():
            if ln.startswith(('GITHUB_TOKEN=', 'GH_TOKEN=')):
                return ln.split('=', 1)[1].strip().strip('"\'')
    return None


TOK = token()


def _alarm(*_):
    raise TimeoutError('request deadline')


signal.signal(signal.SIGALRM, _alarm)


class Stop(Exception):
    pass


WINDOW = []          # timestamps of calls in the last hour (own cap, below the 5000/h of the token)
CAP = 3800


def nap(sec, why):
    print(f'sleep {int(sec)}s ({why})', flush=True)
    time.sleep(sec)


def api(path, max_wait):
    now = time.time()
    while WINDOW and WINDOW[0] < now - 3600:
        WINDOW.pop(0)
    if len(WINDOW) >= CAP:
        nap(max(WINDOW[0] + 3600 - now, 0) + 5, 'own hourly cap')
    if STATE['remaining'] is not None and STATE['remaining'] < RESERVE:
        wait = STATE['reset'] - time.time() + 5
        if wait > max_wait:
            raise Stop(f'rate limit: remaining {STATE["remaining"]}, reset in {int(wait)} s')
        nap(max(wait, 0), 'token budget low'); STATE['remaining'] = None
    h = {'User-Agent': UA, 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    if TOK:
        h['Authorization'] = f'Bearer {TOK}'
    req = urllib.request.Request('https://api.github.com' + path, headers=h)
    for attempt in range(4):
        time.sleep(0.25)
        WINDOW.append(time.time())
        signal.alarm(90)          # hard deadline for the whole request: a stalled connection must not hang the run
        try:
            with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
                hd, body, code = r.headers, r.read(), r.status
        except urllib.error.HTTPError as e:
            hd, body, code = e.headers, e.read(), e.code
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
            signal.alarm(0); nap(30 * (attempt + 1), 'network error'); continue
        finally:
            signal.alarm(0)
        try:
            STATE['remaining'] = int(hd.get('X-RateLimit-Remaining')); STATE['reset'] = int(hd.get('X-RateLimit-Reset'))
        except (TypeError, ValueError):
            pass
        if code in (403, 429):        # a rate limit (primary or secondary) is backed off; any other 403 (blocked / too-large repository) is a result
            try:
                msg = str((json.loads(body) or {}).get('message', '')).lower()
            except ValueError:
                msg = ''
            ra = hd.get('Retry-After')
            if STATE['remaining'] == 0 or ra or 'rate limit' in msg or 'abuse' in msg or code == 429:
                if STATE['remaining'] == 0:
                    nap(max(STATE['reset'] - time.time(), 0) + 5, 'primary limit'); STATE['remaining'] = None
                else:
                    nap(int(ra) + 5 if ra and ra.isdigit() else 120 * (attempt + 1), f'secondary limit {msg[:40]}')
                continue
        return code, (json.loads(body) if body else None), hd
    raise Stop('repeated rate-limit or network errors')


def init(db):
    db.executescript('''create table if not exists fetch (host text, owner text, repo text, status text, sha text, commit_date text, cutoff text, earliest_flag int,
        manifests text, fetched_at text, primary key (owner, repo));
        create table if not exists deps (owner text, repo text, path text, kind text, raw text, pkg text);
        create table if not exists calls (at text, path text, code int, remaining int);''')


def one(db, owner, repo, cutoff, max_wait):
    def call(p):
        code, js, hd = api(p, max_wait)
        db.execute('insert into calls values (?,?,?,?)', (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), p.split('?')[0], code, STATE['remaining']))
        return code, js, hd
    base = f'/repos/{owner}/{repo}'
    code, js, hd = call(f'{base}/commits?until={cutoff}T23:59:59Z&per_page=1')
    flag = 0
    if code != 200:
        status = {404: 'gone', 451: 'blocked', 403: 'blocked', 409: 'empty'}.get(code, f'http{code}')
        db.execute('insert or replace into fetch values (?,?,?,?,?,?,?,?,?,?)', ('github.com', owner, repo, status, None, None, cutoff, 0, '[]', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        return
    if not js:       # nothing that old: the earliest commit (last page of the one-per-page listing)
        code, js0, hd0 = call(f'{base}/commits?per_page=1')
        m = re.search(r'[?&]page=(\d+)>; rel="last"', hd0.get('Link') or '')
        if m:
            code, js, hd = call(f'{base}/commits?per_page=1&page={m.group(1)}')
        else:
            js = js0
        flag = 1
    if not js:
        db.execute('insert or replace into fetch values (?,?,?,?,?,?,?,?,?,?)', ('github.com', owner, repo, 'nocommits', None, None, cutoff, flag, '[]', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        return
    sha, cdate = js[0]['sha'], js[0]['commit']['committer']['date']
    code, tr, _ = call(f'{base}/git/trees/{sha}?recursive=1')
    paths = [t['path'] for t in (tr or {}).get('tree', []) if t.get('type') == 'blob' and MANIFEST_RX.search(t['path']) and not SKIP_DIR.search(t['path'])] if code == 200 else []
    paths = sorted(paths, key=lambda p: (p.count('/') > 0, ORDER.get(p.rsplit('/', 1)[-1].lower().split('.')[0][:12], 5), p.count('/'), p))
    if tr and tr.get('truncated'):
        flag |= 2
    picked, nreq = [], 0
    for p in paths:
        if p.rsplit('/', 1)[-1].lower().startswith('requirements'):
            nreq += 1
            if nreq > 2:
                continue
        picked.append(p)
    allp = list(paths)
    paths = picked[:MAXMAN]
    for p in paths:
        code, c, _ = call(f'{base}/contents/{urllib.parse.quote(p)}?ref={sha}')
        if code == 200 and isinstance(c, dict) and c.get('encoding') == 'base64':
            txt = base64.b64decode(c['content']).decode('utf8', 'ignore')
            for kind, raw, pkg in parse_manifest(p, txt):
                db.execute('insert into deps values (?,?,?,?,?,?)', (owner, repo, p, kind, raw, pkg))
    db.execute('insert or replace into fetch values (?,?,?,?,?,?,?,?,?,?)', ('github.com', owner, repo, 'ok' if code else 'x', sha, cdate, cutoff, flag, json.dumps(allp), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))


def cmd_plan(a):
    import pandas as pd
    W = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work')
    db = sqlite3.connect(OUT / 'repos.sqlite', timeout=60)
    d = pd.read_parquet(DATES).set_index('k')['date']
    labs = {}
    for r in ['entropy32-20261123', 'entropy32-20261123-d1', 'entropy32-20261123-d2', 'entropy32-20261123-d3', 'entropy32-20261123-d4']:
        p = pd.read_parquet(W / r / 'papers.parquet', columns=['k', 'labs', 'year'])
        for k, l, y in zip(p['k'], p['labs'], p['year']):
            labs.setdefault(k, (json.loads(l) if isinstance(l, str) else list(l), int(y)))
    rows = [(k, o, r) for k, o, r in db.execute("select k, owner, repo from own where chosen=1 and host='github.com'") if k in labs and k in d.index and 2016 <= labs[k][1] <= 2025]
    rng = random.Random(1203)
    rng.shuffle(rows)
    seen, per_ly = {}, {}
    prio = {}
    for k, o, r in rows:
        best = 10 ** 6
        for lab in labs[k][0]:
            key = (lab, labs[k][1])
            per_ly[key] = per_ly.get(key, 0) + 1
            best = min(best, per_ly[key])
        prio[k] = best
    q = []
    for k, o, r in rows:
        if (o, r) in seen and seen[(o, r)][0] <= prio[k]:
            continue
        seen[(o, r)] = (prio[k], k)
    for (o, r), (pr, k) in seen.items():
        cutoff = (pd.Timestamp(d[k]) + pd.DateOffset(months=3)).strftime('%Y-%m-%d')
        q.append((o, r, k, labs[k][1], pr, cutoff, rng.random()))
    q.sort(key=lambda x: (x[4], x[6]))
    db.execute('drop table if exists fetchq')
    db.execute('create table fetchq (owner text, repo text, k text, year int, prio int, cutoff text, rnd real)')
    db.executemany('insert into fetchq values (?,?,?,?,?,?,?)', q)
    db.commit()
    print('queue', len(q), 'sample (prio <=', a.per, ')', sum(1 for x in q if x[4] <= a.per), flush=True)


def cmd_run(a):
    global CAP
    CAP = a.calls_per_hour
    db = sqlite3.connect(OUT / 'repos.sqlite', timeout=120)
    init(db)
    done = {(o, r) for o, r in db.execute('select owner, repo from fetch')}
    uniq = [(o, r, c) for o, r, c, pr in db.execute('select owner, repo, cutoff, prio from fetchq order by prio, rnd') if (o, r) not in done and pr <= a.max_prio]
    print(len(uniq), 'repos to fetch', flush=True)
    n = 0
    try:
        for owner, repo, cutoff in uniq[:a.limit]:
            try:
                one(db, owner, repo, cutoff, a.max_wait)
            except Stop:
                raise
            except Exception as e:      # one odd repository must not stop the run; recorded, not retried
                db.execute('insert or replace into fetch values (?,?,?,?,?,?,?,?,?,?)', ('github.com', owner, repo, 'err:' + type(e).__name__, None, None, cutoff, 0, '[]', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
            db.commit(); n += 1
            if n % 50 == 0:
                print(n, 'remaining', STATE['remaining'], 'calls_last_hour', len(WINDOW), flush=True)
    except Stop as e:
        print('stopped:', e, flush=True)
    db.commit()


def cmd_status(a):
    db = sqlite3.connect(OUT / 'repos.sqlite')
    print(db.execute('select status, count(*) from fetch group by 1').fetchall(), db.execute('select count(*) from calls').fetchone())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'run', 'status'])
    ap.add_argument('--limit', type=int, default=10 ** 9)
    ap.add_argument('--max-wait', type=int, default=4000)
    ap.add_argument('--per', type=int, default=3)
    ap.add_argument('--max-prio', type=int, default=3)
    ap.add_argument('--calls-per-hour', type=int, default=3800)
    a = ap.parse_args()
    {'plan': cmd_plan, 'run': cmd_run, 'status': cmd_status}[a.cmd](a)
