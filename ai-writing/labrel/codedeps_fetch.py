"""L-code step 2: dependency manifests of each paper's own repository at the last commit on or before (paper date + 3 months).

GitHub REST API only (api.github.com), a polite single-process fetcher with resumable state in OUT/repos.sqlite. Per repo: 1 call for the commit
(commits?until=), 1 for the recursive tree, 1 per manifest (contents, max MAXMAN). The rate limit headers are read after every call; the fetcher stops (state
kept) when remaining <= RESERVE and the reset is more than MAX_WAIT s away, so a rerun carries over to the next window. A token is read from
~/.config/cs-atlas/github.env (GITHUB_TOKEN=...) if that file exists; it is never printed. Without one the API allows 60 calls/hour per IP.

  codedeps_fetch.py run [--limit N] [--max-wait S]   fetch the next N unfetched repos (own-code papers in date order of a seeded shuffle)
  codedeps_fetch.py status
"""
import argparse
import base64
import json
import ssl
import random
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from codedeps_parse import parse_manifest, MANIFEST_RX  # noqa: E402

OUT = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/codedeps')
DATES = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/k1/dates.parquet')
RESERVE, MAXMAN = 6, 8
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


class Stop(Exception):
    pass


def api(path, max_wait):
    if STATE['remaining'] is not None and STATE['remaining'] <= RESERVE:
        wait = STATE['reset'] - time.time() + 3
        if wait > max_wait:
            raise Stop(f'rate limit: remaining {STATE["remaining"]}, reset in {int(wait)} s')
        time.sleep(max(wait, 0)); STATE['remaining'] = None
    h = {'User-Agent': UA, 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    if TOK:
        h['Authorization'] = f'Bearer {TOK}'
    req = urllib.request.Request('https://api.github.com' + path, headers=h)
    time.sleep(1.0)
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            hd, body, code = r.headers, r.read(), r.status
    except urllib.error.HTTPError as e:
        hd, body, code = e.headers, e.read(), e.code
    try:
        STATE['remaining'] = int(hd.get('X-RateLimit-Remaining')); STATE['reset'] = int(hd.get('X-RateLimit-Reset'))
    except (TypeError, ValueError):
        pass
    if code in (403, 429) and STATE['remaining'] == 0:
        raise Stop(f'rate limited (HTTP {code}), reset in {int(STATE["reset"] - time.time())} s')
    return code, (json.loads(body) if body else None), hd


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
        status = {404: 'gone', 451: 'blocked', 409: 'empty'}.get(code, f'http{code}')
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
    paths = [t['path'] for t in (tr or {}).get('tree', []) if t.get('type') == 'blob' and MANIFEST_RX.search(t['path'])] if code == 200 else []
    paths = sorted(paths, key=lambda p: (p.count('/'), p))[:MAXMAN]
    for p in paths:
        code, c, _ = call(f'{base}/contents/{p}?ref={sha}')
        if code == 200 and isinstance(c, dict) and c.get('encoding') == 'base64':
            txt = base64.b64decode(c['content']).decode('utf8', 'ignore')
            for kind, raw, pkg in parse_manifest(p, txt):
                db.execute('insert into deps values (?,?,?,?,?,?)', (owner, repo, p, kind, raw, pkg))
    db.execute('insert or replace into fetch values (?,?,?,?,?,?,?,?,?,?)', ('github.com', owner, repo, 'ok' if code else 'x', sha, cdate, cutoff, flag, json.dumps(paths), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))


def cmd_run(a):
    import pandas as pd
    db = sqlite3.connect(OUT / 'repos.sqlite', timeout=60)
    init(db)
    d = pd.read_parquet(DATES).set_index('k')['date']
    todo = []
    for k, owner, repo in db.execute("select k, owner, repo from own where chosen=1 and host='github.com'"):
        if db.execute('select 1 from fetch where owner=? and repo=?', (owner, repo)).fetchone() or k not in d.index:
            continue
        dt = pd.Timestamp(d[k]) + pd.DateOffset(months=3)
        todo.append((owner, repo, dt.strftime('%Y-%m-%d')))
    seen, uniq = set(), []
    for t in todo:
        if t[:2] not in seen:
            seen.add(t[:2]); uniq.append(t)
    random.Random(1201).shuffle(uniq)
    print(len(uniq), 'repos to fetch', flush=True)
    n = 0
    try:
        for owner, repo, cutoff in uniq[:a.limit]:
            one(db, owner, repo, cutoff, a.max_wait); db.commit(); n += 1
            print(n, owner, repo, 'remaining', STATE['remaining'], flush=True)
    except Stop as e:
        print('stopped:', e, flush=True)
    db.commit()


def cmd_status(a):
    db = sqlite3.connect(OUT / 'repos.sqlite')
    print(db.execute('select status, count(*) from fetch group by 1').fetchall(), db.execute('select count(*) from calls').fetchone())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'status'])
    ap.add_argument('--limit', type=int, default=10 ** 9)
    ap.add_argument('--max-wait', type=int, default=0)
    a = ap.parse_args()
    {'run': cmd_run, 'status': cmd_status}[a.cmd](a)
