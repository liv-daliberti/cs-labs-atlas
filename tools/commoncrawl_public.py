"""D-0145: bounded public Common Crawl index queries for first100 roster recovery.

The older S3-only client is unchanged. This client needs its separate explicit
owner approval receipt, retains response bytes, and stops on a refusal. Index
matches are discovery evidence, never automatically accepted roster coverage.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
import urllib.parse
import zlib

import atlas_paths as P
import robots_d0106 as D
import school_config as S
import school_web as W

APPROVAL = P.CACHE / 'commoncrawl' / 'PUBLIC-ENDPOINTS-OWNER-APPROVED.json'
MAX_BYTES = 2 << 20


class Pending(RuntimeError):
    pass


class Transient(Pending):
    def __init__(self, status):
        super().__init__(f'HTTP {status}; index result remains unknown')
        self.cached = False


def authorization(school, receipt=APPROVAL):
    proof = json.loads(Path(receipt).read_text()) if Path(receipt).exists() else {}
    if proof.get('decision') != 'D-0145' or school not in proof.get('schools', []):
        raise Pending('No scoped D-0145 public-endpoint approval receipt')
    if proof.get('halted'):
        raise Pending('The scoped public recovery phase is halted; review the retained stop receipt before resuming')
    return proof


def index_query(url):
    p = urllib.parse.urlsplit(url)
    match = re.fullmatch(r'/CC-MAIN-(\d{4})-\d+-index', p.path)
    q = urllib.parse.parse_qs(p.query)
    if (p.scheme != 'https' or p.netloc != 'index.commoncrawl.org' or not match
            or q.get('matchType') != ['exact'] or len(q.get('url', [])) != 1
            or q.get('filter') != ['status:200'] or q.get('output') != ['json']):
        raise Pending('Only exact successful-record index queries are authorized')
    original = q['url'][0]
    if '*' in original:
        raise Pending('Wildcard discovery is not authorized')
    return int(match.group(1)), original


def http_get(url, headers=None):
    import requests
    with requests.get(url, headers={'User-Agent': W.UA, 'Accept-Encoding': 'identity', **(headers or {})},
                      timeout=45, allow_redirects=False, stream=True) as response:
        body = bytearray()
        for chunk in response.iter_content(65536):
            body.extend(chunk)
            if len(body) > MAX_BYTES:
                raise Pending('Response exceeded the bounded index size')
        return response.status_code, dict(response.headers), bytes(body)


def serial_get(url, http=http_get):
    """One shared request slot, >=five seconds apart, including robots reads."""
    P.RATE_STAMPS.mkdir(parents=True, exist_ok=True)
    with (P.RATE_STAMPS / 'commoncrawl-public.stamp').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lock.seek(0)
        previous = float(lock.read().strip() or '0')
        remaining = previous + 5 - time.time()
        if remaining > 0:
            time.sleep(remaining)
        lock.seek(0)
        lock.truncate()
        lock.write(str(time.time()))
        lock.flush()
        return http(url)


def valid_response(status, body):
    if status in (500, 502, 504):
        raise Transient(status)
    if status != 200:
        raise Pending(f'HTTP {status}; stopped, no alternate path or automatic retry')
    if W.CHALLENGE.search(body[:20000].decode('utf-8', 'replace')):
        raise Pending('Challenge response; stopped')
    if re.search(rb'<input[^>]+type=["\x27]password|<form[^>]+(?:login|sign-in)', body, re.I):
        raise Pending('Login response; stopped')


def source_key(url):
    p = urllib.parse.urlsplit(url if '://' in url else 'https://' + url)
    return ((p.hostname or '').removeprefix('www.'), p.path or '/', sorted(urllib.parse.parse_qsl(p.query)))


def query_rows(body, year, original=None):
    try:
        rows = [json.loads(line) for line in body.decode().splitlines() if line.strip()]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Pending('Index did not return JSON records') from exc
    if len(rows) > 3:
        raise Pending('Index ignored the three-record limit; no coverage accepted')
    if any(not re.fullmatch(r'\d{14}', r.get('timestamp', '')) or int(r['timestamp'][:4]) != year
           or str(r.get('status')) != '200'
           or (original is not None and source_key(r.get('url', r.get('original', ''))) != source_key(original)) for r in rows):
        raise Pending('Index record has an invalid date, year or status')
    return rows


def cached_get(db, url, http=serial_get, retry_transient=False):
    row = db.execute('select status,raw_zlib,sha256,fetched_at from responses where url=?', (url,)).fetchone()
    if row and retry_transient and row[0] in (500, 502, 504):
        age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(row[3])).total_seconds()
        if age >= 300:
            db.execute('create table if not exists response_history as select * from responses where 0')
            db.execute('insert into response_history select * from responses where url=?', (url,))
            db.execute('delete from responses where url=?', (url,))
            db.commit()
            row = None
    if row:
        status, raw, expected_sha, _ = row
        body = zlib.decompress(raw)
        if hashlib.sha256(body).hexdigest() != expected_sha:
            raise Pending('Saved public-index response hash mismatch')
    else:
        status, headers, body = http(url)
        db.execute('insert into responses values (?,?,?,?,?,?)', (url, datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   status, hashlib.sha256(body).hexdigest(), zlib.compress(body), json.dumps(headers)))
        db.commit()
    if status == 404 and urllib.parse.urlsplit(url).hostname == 'index.commoncrawl.org':
        # The CDX server's explicit no-record response is an empty exact query,
        # distinct from an access refusal or a missing collection handler.
        index_query(url)
        try:
            message = json.loads(body).get('message', '')
        except (json.JSONDecodeError, AttributeError):
            message = body.decode('utf-8', 'replace').strip()
        if message.startswith('No Captures found for:'):
            return b''
    try:
        valid_response(status, body)
    except Transient as exc:
        exc.cached = row is not None
        raise
    return body


def run(school, queries, out, approval=APPROVAL, http=serial_get, retry_transient=False):
    authorization(school, approval)
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(out / 'public-index-responses.sqlite') as db:
        db.execute('create table if not exists responses(url text primary key,fetched_at text,status int,sha256 text,raw_zlib blob,headers text)')
        robots = cached_get(db, 'https://index.commoncrawl.org/robots.txt', http, retry_transient)
        c = W.con(school)
        found, pending, new_failures = [], [], 0
        # Spread the first bounded pass across crawl collections. A broken
        # old collection must not be mistaken for no records in all 2018.
        originals = list(dict.fromkeys(index_query(q)[1] for q in queries))
        ordered = [q for original in originals for q in queries if index_query(q)[1] == original]
        for query in ordered:
            year, original = index_query(query)
            source = original if '://' in original else 'https://' + original
            host = urllib.parse.urlsplit(source).hostname
            if not any(host == domain or host.endswith('.' + domain) for domain in S.get(school)['web']['domains']):
                raise Pending('Original URL is outside the school charter domains')
            if S.host_use(school, host) == 'none':
                raise Pending(f'{host} is marked use=none; stopped')
            status, rules = W.robots_row(c, host)
            if not D.decide(status, rules, source) or not D.decide(200, robots, query):
                raise Pending('A robots group naming our crawler disallows the request')
            limited = query + '&limit=3'
            try:
                records = query_rows(cached_get(db, limited, http, retry_transient), year, original)
            except Transient as exc:
                pending.append(dict(query=limited, reason=str(exc), cached=exc.cached))
                (out / 'index-pending.json').write_text(json.dumps(pending, indent=1) + '\n')
                print(json.dumps(pending[-1]), flush=True)
                new_failures += not exc.cached
                if new_failures >= 3:
                    raise Pending('Three new transient index failures; pause this run before querying further collections') from exc
                continue
            entry = dict(query=limited, records=records, discovery_only=True)
            found.append(entry)
            (out / 'index-results.json').write_text(json.dumps(found, indent=1) + '\n')
            print(json.dumps(dict(original=original, crawl_year=year, records=len(records))), flush=True)
        if pending:
            raise Pending('Some exact index queries remain unknown; their failures were retained separately from empty results')
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('school')
    ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--retry-transient', action='store_true', help='one retry of a saved 5xx response after >=five minutes; never retries refusals or rate limits')
    args = ap.parse_args()
    try:
        run(args.school, json.loads(args.plan.read_text())['queries'], args.out, retry_transient=args.retry_transient)
    except (Pending, OSError) as exc:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'pending.json').write_text(json.dumps(dict(status='pending', reason=str(exc), roster_coverage_accepted=False), indent=1) + '\n')
        print(f'PENDING: {exc}', flush=True)
        raise SystemExit(3)


if __name__ == '__main__':
    main()
