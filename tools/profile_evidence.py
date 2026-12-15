"""Profile evidence: the last-resort roster source of the stage-1 ladder (owner 2026-12-10, "no accepted gaps", step 5).

A department half-year with no archived copy of its roster can still be PARTIALLY evidenced by the archived per-person profile pages of the
people the adjacent rosters list: a dated capture of a person's own profile page, inside the open half-year, proves that person was listed there.
Nothing here proves the whole roster; the coverage entry says so ('partial: profile evidence (N of M adjacent-roster people found)').

Charter (schools/<key>.toml, one table per department; validated by school_config.profile_evidence_errors, `school_config.py --check`)

    [departments.profile_evidence]
    halves   = ["2019H1", "2024H1"]          # the open half-years that need profile evidence (required)
    format   = "sfu_stat_profile"            # a tools/profile_formats.py format: profile HTML -> name + titles (required)
    link_fields = ["profile"]                # (a) the adjacent-roster rows' own links: "profile" (default) and/or "homepage"
    link_match  = '^https?://(www\\.)?sfu\\.ca/stat-actsci/'   # optional: only row links that match
    max_people_per_half = 100                # per-half people cap (default 100); people beyond it are recorded 'capped', still counted in M
    prefix = true                            # ONE matchType=prefix CDX query per directory shared by >= 4 person URLs (default true; false = exact URLs only)
    max_gap_halves = 4                       # an adjacent roster is the nearest half-year before/after that has rows, at most this far (default 4)
    adjacent = {"2019H1" = ["2018H2", "2019H2"]}   # optional explicit adjacent half-years per open half
    [[departments.profile_evidence.patterns]]      # (b) a URL pattern per person; may be combined with (a)
    url  = "www.stat.sfu.ca/people/faculty/{slug}.html"   # no scheme
    slug = "{f}{last}"                       # fields: {first} {last} {f} (first initial) {l} (last initial), ASCII-folded, lower-case
    from = "20160101"                        # optional date window of the pattern
    to   = "20201231"

Capture (`profile_evidence.py <key> [--max-requests N] [--budget SECONDS]`, a resumable Slurm chain of 59-minute jobs; exit 3 = work remains)
  * persons: the distinct people of the adjacent roster rows (listings/<key>/derived/rows.json), links from the rows (a) and from patterns (b)
  * per person and URL ONE exact-URL CDX call covering all of the department's open halves that need it; a 200 capture inside each half-year
    (nearest its middle) is fetched with listings/scripts/wb.py (the shared web.archive.org slot, 429 cooldown, id_ captures); a capture that reads
    as a bot challenge, a redirect away, a capture outside the half or a page that does not name the person is recorded and never counts
  * robots (D-0141, host-level per owner rule 2026-11-05): a host whose robots.txt, live (read for every host), latest archived, or archived in ANY checked year, has a group naming OUR crawler with a matching
    Disallow is refused for ALL years, and so is a charter [[hosts]] entry with use = "none"; nothing is requested from it
  * budgets: --max-requests (default 400 web.archive.org requests per run), max_people_per_half
  * storage: listings/<key>/captures.sqlite (the listings container), NEW tables profile_plan and profile_robots; existing tables keep their meaning
    (page captures go to `captures` as every other capture does, robots files too, CDX answers to `cdx`)

Rows (tools/listing_rows.py profile_evidence_rows): one row per person found with source_kind 'archived_profile', observed = the capture timestamp,
a verbatim quote from the page text (name; titles), the profile URL. Contact fields are never read (the format returns a name and titles only).
Coverage: dept x year 'profile evidence H1' -> 'partial: profile evidence (N of M adjacent-roster people found)' (stage_gate reads it as
`profile_evidence_halves`; the year is covered-partial, not open).
"""
import collections
import hashlib
import json
import re
import sys
import time
import unicodedata
import zlib
import urllib.parse

import atlas_paths as P  # noqa: E402
import school_config as S  # noqa: E402
import profile_formats as PF  # noqa: E402
import robots_d0106 as D0106  # noqa: E402

HALF = re.compile(r'(\d{4})H([12])$')
PARTIAL = re.compile(r'partial: profile evidence \((\d+) of (\d+) adjacent-roster people found\)')
SOURCE_KIND = 'archived_profile'
SLOT_SUFFIX = 'profile evidence'
TERMINAL = ('ok', 'nocapture', 'unusable', 'challenge', 'robots_refused', 'nourl', 'capped')
DEFAULTS = dict(link_fields=['profile'], max_people_per_half=100, max_gap_halves=4)

TABLES = ["""create table if not exists profile_plan(
    dept text, year integer, half text, person text, url text, origin text, status text, reason text,
    capture_url text, wayback_timestamp text, name_found text, titles_json text, quote text, sha256 text, updated_at text,
    primary key(dept, year, half, person, url))""",
          """create table if not exists profile_robots(
    host text, year integer, scope text, status integer, refused integer, reason text, capture_url text, checked_at text,
    primary key(host, year, scope))"""]


def parse_half(s):
    m = HALF.fullmatch(s)
    return int(m.group(1)), 'H' + m.group(2)


def half_bounds(year, half):
    """(first day, last day, middle) of a half-year as YYYYMMDD, the same windows listings/scripts/plan_fetch.py uses."""
    return (f'{year}0101', f'{year}0630', f'{year}0401') if half == 'H1' else (f'{year}0701', f'{year}1231', f'{year}1001')


def half_index(year, half):
    return year * 2 + (half == 'H2')


def half_name(index):
    return f'{index // 2}H{1 + index % 2}'


def settings(dept):
    """The department's profile_evidence table with defaults, or None."""
    pe = dept.get('profile_evidence')
    return dict(DEFAULTS, **pe) if pe else None


def fold(s):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower())


def name_parts(name_listed, name=''):
    """(given, family) of a roster row: 'Bingham, Derek' or, failing a comma, the last word of the given-first name."""
    if ',' in (name_listed or ''):
        last, first = name_listed.split(',', 1)
    else:
        words = (name or name_listed or '').split()
        first, last = ' '.join(words[:-1]), (words[-1] if words else '')
    return first.strip(), last.strip()


def slug_of(template, name_listed, name=''):
    first, last = name_parts(name_listed, name)
    first_w = (first.split() or [''])[0]
    vals = dict(first=fold(first_w), last=fold(last), f=fold(first_w)[:1], l=fold(last)[:1])
    out = template.format(**vals)
    return out if vals['last'] and vals['first'] else ''


def adjacent_halves(half, available, override=None, max_gap=4):
    """The adjacent roster half-years of an open half: the explicit charter list, else the nearest half-year before and after it
    that has roster rows (`available`, a set of half names), at most `max_gap` half-years away."""
    if override:
        return [h for h in override if h in available]
    y, h = parse_half(half)
    i, out = half_index(y, h), []
    for step in (-1, 1):
        for d in range(1, max_gap + 1):
            if half_name(i + step * d) in available:
                out.append(half_name(i + step * d))
                break
    return out


def people_of(rows, dept, halves):
    """{person name: [rows]} of the roster rows of `dept` in the given half-years (profile-evidence rows themselves never count)."""
    want, out = set(halves), collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (r['name'], r.get('observed') or '')):
        if r['dept'] == dept and r.get('source_kind') != SOURCE_KIND and r.get('half') and f"{r['year']}{r['half']}" in want:
            out.setdefault(r['name'], []).append(r)
    return out


def candidate_urls(cfg, name, rows, year, half):
    """[(url without scheme... as the page spells it, origin)] for one person and open half: (a) the adjacent rows' links, (b) the patterns."""
    out, seen = [], set()
    match = re.compile(cfg['link_match']) if cfg.get('link_match') else None
    for r in rows:
        for f in cfg['link_fields']:
            u = r.get(f)
            if u and (not match or match.search(u)) and u not in seen:
                seen.add(u)
                out.append((u, 'row'))
    lo, hi, _ = half_bounds(year, half)
    for pat in cfg.get('patterns') or []:
        if pat.get('from', '00000000') > hi or pat.get('to', '99999999') < lo:
            continue
        s = slug_of(pat['slug'], rows[0].get('name_listed') or '', name)
        u = pat['url'].replace('{slug}', s) if s else None
        if u and u not in seen:
            seen.add(u)
            out.append((u, 'pattern'))
    return out


def plan_people(cfg, dept, rows):
    """{half: {person: [(url, origin)]}} and {half: [adjacent halves]} for the department's open halves, from its roster rows."""
    available = {f"{r['year']}{r['half']}" for r in rows if r['dept'] == dept and r.get('half') and r.get('source_kind') != SOURCE_KIND}
    plan, adj = {}, {}
    for hn in cfg['halves']:
        year, half = parse_half(hn)
        adj[hn] = adjacent_halves(hn, available - {hn}, (cfg.get('adjacent') or {}).get(hn), cfg['max_gap_halves'])
        plan[hn] = {p: candidate_urls(cfg, p, rs, year, half) for p, rs in people_of(rows, dept, adj[hn]).items()}
    return plan, adj


def ensure_tables(con):
    for t in TABLES:
        con.execute(t)
    con.commit()


def seed_plan(con, dept, cfg, plan):
    """Insert the plan rows (status todo) that do not exist yet; people beyond the half's cap are 'capped', people without a URL 'nourl'."""
    now = time.strftime('%Y-%m-%dT%H:%M:%S')
    for hn, people in plan.items():
        year, half = parse_half(hn)
        for i, (person, urls) in enumerate(sorted(people.items())):
            if i >= cfg['max_people_per_half']:
                con.execute('insert or ignore into profile_plan(dept,year,half,person,url,origin,status,reason,updated_at) values(?,?,?,?,?,?,?,?,?)',
                            (dept, year, half, person, '', '', 'capped', f"over max_people_per_half {cfg['max_people_per_half']}", now))
            elif not urls:
                con.execute('insert or ignore into profile_plan(dept,year,half,person,url,origin,status,reason,updated_at) values(?,?,?,?,?,?,?,?,?)',
                            (dept, year, half, person, '', '', 'nourl', 'no row link and no pattern URL for this person', now))
            for url, origin in urls if i < cfg['max_people_per_half'] else []:
                con.execute('insert or ignore into profile_plan(dept,year,half,person,url,origin,status,updated_at) values(?,?,?,?,?,?,?,?)',
                            (dept, year, half, person, url, origin, 'todo', now))
    con.commit()


def pending(con):
    return con.execute("select count(*) from profile_plan where status in ('todo','planned')").fetchone()[0]


def summary(con, dept=None):
    """{half: dict(found=N people with an ok row, people=M distinct people, by_status={status: rows})} per open half."""
    out = {}
    for d, y, h, person, status in con.execute('select dept, year, half, person, status from profile_plan order by dept, year, half'):
        if dept and d != dept:
            continue
        s = out.setdefault((d, f'{y}{h}'), dict(people=set(), found=set(), by_status=collections.Counter()))
        s['people'].add(person)
        s['by_status'][status] += 1
        if status == 'ok':
            s['found'].add(person)
    return {k: dict(people=len(v['people']), found=len(v['found']), by_status=dict(v['by_status'])) for k, v in out.items()}


# ---------------------------------------------------------------- robots (D-0141)

def refuses(body, url):
    """True when a readable robots.txt has a group naming OUR crawler with a Disallow matching the URL's path (D0106 BINDING list)."""
    return bool(body) and D0106.readable(200, body) and D0106.ai_named_disallows(body, url)


def _archived_robots(con, wb, host, path, rows, pick, label):
    """(refused, reason, cap, status, fail) of the archived robots.txt capture picked from the CDX `rows` (None rows: failed)."""
    if rows is None:
        return False, 'archived robots CDX failed (retry next run)', None, 0, True
    if not rows:
        return False, f'no archived robots.txt {label}', None, 0, False
    r = pick(rows)
    cap = wb.fetch_capture(r['timestamp'], r['original'], f'{host}/robots.txt', 'robots', con)
    st, raw = con.execute('select http_status, raw_zlib from captures where capture_url=?', (cap,)).fetchone()
    if st in (-1, 429) or (st or 0) >= 500:
        return False, 'archived robots fetch failed (retry next run)', None, 0, True
    body = wb.text(wb.body(raw)) if raw else ''
    if refuses(body, f'https://{host}{path}'):
        return True, f'archived robots.txt {r["timestamp"]} names our crawler with a matching Disallow', cap, st, False
    return False, f'archived robots.txt {r["timestamp"]} read, no group of ours disallows', cap, st, False


def robots_ok(con, sc, wb, key, url, year):
    """(allowed, reason) for a profile URL in a half of `year`. Robots are HOST-level (owner rule 2026-11-05, D-0141): a host whose robots
    names our crawler with a matching Disallow is unusable in every year, so a refusal from the live robots.txt (read for every host,
    wayback-only included; unreachable is recorded, not fatal), from the LATEST archived robots.txt (scope latest, year -1), or from the
    archived robots.txt of ANY year checked so far bars the host for all years. A cached refusal is consulted before any cached 'allowed'.
    Charter use = none is refused first. Decisions are cached in profile_robots."""
    parts = urllib.parse.urlsplit(url if '//' in url else '//' + url)
    host, path = (parts.hostname or '').lower(), (parts.path or '/') + ('?' + parts.query if parts.query else '')
    if S.host_use(key, host) == 'none':
        return False, f'charter host {host} has use = none'

    def barred():
        row = con.execute('select reason from profile_robots where host=? and refused=1 order by year limit 1', (host,)).fetchone()
        return (False, f'host barred for every year: {row[0]}') if row else None

    if (b := barred()):
        return b
    for scope, yr in (('live', 0), ('latest', -1), ('archived', year)):
        if con.execute('select 1 from profile_robots where host=? and year=? and scope=?', (host, yr, scope)).fetchone():
            continue
        refused, cap, status = False, None, 0
        if scope == 'live':
            status, body = sc_robots(sc, host)
            if status == 200 and refuses(body, f'https://{host}{path}'):
                refused, reason = True, 'live robots.txt names our crawler with a matching Disallow'
            else:
                reason = f'live robots status {status}, no group of ours disallows'
        else:
            q = {'url': f'{host}/robots.txt', 'output': 'json', 'fl': 'timestamp,original,statuscode,digest', 'filter': 'statuscode:200', 'collapse': 'timestamp:6'}
            if scope == 'archived':
                q.update({'from': f'{year}0101', 'to': f'{year}1231'})
                mid = half_bounds(year, 'H2')[2]
                pick, label = (lambda rs: min(rs, key=lambda r: abs(int(r['timestamp'][:8]) - int(mid)))), f'in {year}'
            else:
                pick, label = (lambda rs: max(rs, key=lambda r: r['timestamp'])), 'for the host'
            rows = wb.cdx(q, con)
            refused, reason, cap, status, fail = _archived_robots(con, wb, host, path, rows, pick, label)
            if fail:
                return False, reason
        con.execute('insert or replace into profile_robots values(?,?,?,?,?,?,?,?)',
                    (host, yr, scope, status, int(refused), reason, cap, time.strftime('%Y-%m-%dT%H:%M:%S')))
        con.commit()
        if refused:
            return False, reason if scope == 'live' or yr == year else f'host barred for every year: {reason}'
    return True, ''


def sc_robots(sc, host):
    """(status, body) of the host's live robots.txt through school_web (cached in the school's robots table); unreachable -> (-1, '')."""
    import school_web as sw
    try:
        st, body = sw.robots_row(sc, host)
    except Exception:  # noqa: BLE001 (any network failure: unknown)
        return -1, ''
    return st, body or ''


# ---------------------------------------------------------------- the capture run

def pick_capture(rows, year, half):
    """The 200 capture of a CDX answer inside the half-year nearest its middle, or None."""
    lo, hi, mid = half_bounds(year, half)
    ok = [r for r in rows if r.get('statuscode') in ('200', None) and lo <= r['timestamp'][:8] <= hi]
    return min(ok, key=lambda r: abs(int(r['timestamp'][:8]) - int(mid))) if ok else None


def flat_text(sw, raw, ct, cap):
    """The capture's whitespace-collapsed page text, read as listing_rows reads a live page (sw.extract.blocks over the gunzipped bytes)."""
    return ' '.join(' '.join(t for _, t in sw.extract.blocks(sw.body(raw), ct, cap)).split())


def quote_parts(flat, parsed):
    """[name, title, ...] as verbatim substrings of the page text (disjoint excerpts: whatever lies between them, contact lines included, is
    never kept), or None when any of them is not in the text."""
    parts = [' '.join(x.split()) for x in [parsed['name_listed']] + list(parsed['titles'])]
    parts = list(dict.fromkeys(p for p in parts if p))
    return parts if len(parts) > 1 and all(p in flat for p in parts) else None


def judge(sw, con, cap, fmt, person, name_listed, year, half):
    """(status, reason, parsed) of a fetched profile capture: moved away / outside the half / challenge / does not name the person / ok."""
    st, raw, ct, fu = con.execute('select http_status, raw_zlib, content_type, final_url from captures where capture_url=?', (cap,)).fetchone()
    if st in (-1, 429) or (st or 0) >= 500:
        return 'todo', f'transient http {st}', None   # left for a re-run
    if st != 200 or not raw:
        return 'unusable', f'http status {st}', None
    m = re.match(r'https://web\.archive\.org/web/(\d{14})id_/', fu or cap)
    lo, hi, _ = half_bounds(year, half)
    if not m or not lo <= m.group(1)[:8] <= hi:
        return 'unusable', f'redirected away from the capture ({(fu or "")[:100]})', None
    data = sw.body(raw)
    html = sw.wb.text(data)
    if sw.CHALLENGE.search(html):
        return 'challenge', 'the capture reads as a bot challenge', None
    parsed = PF.parse(html, fmt)
    if not parsed:
        return 'unusable', f'profile format {fmt} finds no person name and title', None
    if not PF.same_person(parsed['name_listed'], person, name_listed, family_first_caps=fmt == 'cityu_staff_profile'):
        return 'unusable', f"the page names {parsed['name_listed']!r}, not {person!r}", None
    flat = flat_text(sw, raw, ct, cap)
    parts = quote_parts(flat, parsed)
    if not parts:
        return 'unusable', 'the name and titles are not verbatim in the page text', None
    return 'ok', None, dict(parsed, quote_parts=parts)


def run(key, max_requests=400, budget=3300, only=None, log=print):
    """Plan and capture profile evidence for every department that declares it. Returns 0 (all rows terminal) or 3 (work remains)."""
    import school_web as sw
    wb = sw.wb
    cfg = S.get(key)
    con = wb.db(key)          # the listings container (plan, captures, cdx); opened BEFORE sw.con, which re-points wb.db_path
    ensure_tables(con)
    sc = sw.con(key)
    rows_path = P.data('rows.json', key)
    if not rows_path.exists():
        raise SystemExit(f'{rows_path} missing: run tools/listing_rows.py {key} first (the adjacent rosters name the people)')
    rows = json.loads(rows_path.read_text())
    deadline, used = time.time() + budget, [0]
    real_get = wb.raw_get

    def counted(*a, **k):
        used[0] += 1
        return real_get(*a, **k)
    wb.raw_get = counted
    try:
        for d in cfg.get('departments') or []:
            pe = settings(d)
            if not pe or (only and d['code'] not in only):
                continue
            plan, adj = plan_people(pe, d['code'], rows)
            seed_plan(con, d['code'], pe, plan)
            for hn in pe['halves']:
                log(f"{d['code']} {hn}: adjacent {adj[hn]}, {len(plan[hn])} people")
            by_url = collections.defaultdict(list)    # url -> [(year, half, person)] still todo
            for year, half, person, url in con.execute("select year, half, person, url from profile_plan where dept=? and status='todo' order by person, year, half", (d['code'],)):
                by_url[url].append((year, half, person))
            names = {p: rs[0].get('name_listed') or p for hn in plan for p, rs in people_of(rows, d['code'], adj[hn]).items()}
            answers = {}
            if pe.get('prefix', True):
                for dir_, urls in prefix_groups(by_url).items():
                    if used[0] >= max_requests or time.time() > deadline:
                        break
                    got = prefix_answers(wb, con, dir_, {u: by_url[u] for u in urls}, log)
                    if got is not None:
                        answers.update({u: got.get(norm_url(u), []) for u in urls})
            for url, items in by_url.items():
                if used[0] >= max_requests or time.time() > deadline:
                    log(f'stopping: requests {used[0]}/{max_requests}, budget left {int(deadline - time.time())}s')
                    return 3
                process_url(sw, con, sc, key, d['code'], pe, url, items, names, log, answers.get(url))
    finally:
        wb.raw_get = real_get
        log(f'web.archive.org requests this run: {used[0]}')
        con.execute("insert or replace into meta values('profile_requests_last_run', ?)", (str(used[0]),))
        con.commit()
    return 3 if pending(con) else 0


def norm_url(u):
    """Comparable form of a page URL: no scheme, no www., no :80/:443, %7E as ~, lower case, no trailing slash."""
    u = re.sub(r'^https?://', '', (u or '').strip()).replace('%7E', '~').replace('%7e', '~')
    u = re.sub(r'^www\.', '', u)
    return re.sub(r':(?:80|443)(?=/|$)', '', u).rstrip('/').lower()


def directory(url):
    u = url.split('://', 1)[-1].split('?', 1)[0]
    return u.rsplit('/', 1)[0] + '/' if '/' in u else ''


PREFIX_LIMIT = 5000
PREFIX_MIN = 4     # URLs sharing one directory before ONE prefix CDX query replaces their exact queries


def prefix_groups(urls, min_urls=PREFIX_MIN):
    """{directory: [urls]} for directories holding at least `min_urls` of the person URLs (a personal-site root such as host/~user/ never groups)."""
    by = collections.defaultdict(list)
    for u in urls:
        if u and directory(u).count('/') >= 2:
            by[directory(u)].append(u)
    return {d: v for d, v in by.items() if len(v) >= min_urls}


def prefix_answers(wb, con, directory_, items_by_url, log=print):
    """ONE matchType=prefix CDX query for a directory over all the halves still open for its URLs (only lists captures, fetches no page).
    -> {norm url: [cdx rows]} for those URLs, or None when the query failed or hit the limit (the caller then asks exact URLs)."""
    halves = {(y, h) for v in items_by_url.values() for y, h, _ in v}
    lo = min(half_bounds(y, h)[0] for y, h in halves)
    hi = max(half_bounds(y, h)[1] for y, h in halves)
    rows = wb.cdx({'url': directory_, 'matchType': 'prefix', 'from': lo, 'to': hi, 'output': 'json', 'fl': 'timestamp,original,statuscode,digest',
                   'filter': 'statuscode:200', 'collapse': 'timestamp:6', 'limit': str(PREFIX_LIMIT)}, con)
    if rows is None or len(rows) >= PREFIX_LIMIT:
        log(f'  prefix CDX of {directory_} {"failed" if rows is None else "hit the limit"}: exact-URL queries instead')
        return None
    out = collections.defaultdict(list)
    for r in rows:
        out[norm_url(r['original'])].append(r)
    return out


def set_status(con, dept, year, half, person, url, status, reason=None, **cols):
    sets = ['status=?', 'reason=?', 'updated_at=?'] + [f'{k}=?' for k in cols]
    con.execute(f'update profile_plan set {", ".join(sets)} where dept=? and year=? and half=? and person=? and url=?',
                [status, reason, time.strftime('%Y-%m-%dT%H:%M:%S'), *cols.values(), dept, year, half, person, url])


def process_url(sw, con, sc, key, dept, pe, url, items, names, log, rows_known=None):
    """One person URL: robots per half, ONE exact-URL CDX call over the halves still open, then a capture per half."""
    wb = sw.wb
    live = []
    for year, half, person in items:
        allowed, why = robots_ok(con, sc, wb, key, url, year)
        if why.endswith('(retry next run)'):
            continue
        if allowed:
            live.append((year, half, person))
        else:
            set_status(con, dept, year, half, person, url, 'robots_refused', why)
    con.commit()
    if not live:
        return
    lo = min(half_bounds(y, h)[0] for y, h, _ in live)
    hi = max(half_bounds(y, h)[1] for y, h, _ in live)
    if rows_known is not None:      # the directory's ONE prefix query answered for this URL ([] = no 200 capture in the open halves)
        rows = rows_known
    else:
        rows = wb.cdx({'url': url.split('://', 1)[-1], 'from': lo, 'to': hi, 'output': 'json', 'fl': 'timestamp,original,statuscode,digest',
                       'filter': 'statuscode:200', 'collapse': 'timestamp:8'}, con)
    if rows is None:
        log(f'  CDX failed for {url}; left for a re-run')
        return
    for year, half, person in live:
        r = pick_capture(rows, year, half)
        if not r:
            set_status(con, dept, year, half, person, url, 'nocapture', 'no archived 200 capture of this URL in the half-year')
            continue
        cap = wb.fetch_capture(r['timestamp'], r['original'], url, dept, con)
        status, reason, parsed = judge(sw, con, cap, pe['format'], person, names.get(person, person), year, half)
        if status == 'ok':
            sha = con.execute('select sha256 from captures where capture_url=?', (cap,)).fetchone()[0]
            set_status(con, dept, year, half, person, url, 'ok', None, capture_url=cap, wayback_timestamp=r['timestamp'], name_found=parsed['name_listed'],
                       titles_json=json.dumps(parsed['titles']), quote=json.dumps(parsed['quote_parts']), sha256=sha)
        else:
            set_status(con, dept, year, half, person, url, status, reason, capture_url=cap, wayback_timestamp=r['timestamp'])
        log(f'  {year}{half} {person}: {status} {reason or ""}')
    con.commit()


# ---------------------------------------------------------------- rows and coverage (called by listing_rows.main)

def evidence_row(dept, slot, year, half, observed, name_listed, titles, dept_title, rank, profile, capture_url, sha256, quote, source_kind, note, **extra):
    """The one row shape of every partial dated source (archived profile pages here, tools/listing_rows.dated_evidence_rows for reviewed
    dated evidence): a listing row whose source_kind says where it comes from and whose observed date is the EVIDENCE date."""
    return dict(name=name_listed, name_listed=name_listed, dept=dept, slot=slot, kind='main', year=year, half=half, observed=observed, titles=titles,
                dept_title=dept_title, rank=rank, division=None, homepage=None, profile=profile, capture_url=capture_url, sha256=sha256, quote=quote,
                source_kind=source_kind, evidence_note=note, **extra)


def rows_and_coverage(cfg, listing_db, rank_words, title_match, listing_rank, given_first, public_quote):
    """([row], [(dept, year, 'profile evidence H1', coverage string)], Counter) from the stored profile_plan.

    The quote parts (name, titles) were checked to be verbatim in the page text when the capture was judged (judge / quote_parts)."""
    counts, rows, cov = collections.Counter(), [], []
    if not any(d.get('profile_evidence') for d in cfg.get('departments') or []):
        return rows, cov, counts
    c = listing_db
    if not c.execute("select 1 from sqlite_master where name='profile_plan'").fetchone():
        return rows, cov, counts
    for dept in (d['code'] for d in cfg.get('departments') or [] if d.get('profile_evidence')):
        halves = collections.defaultdict(lambda: dict(people=set(), found={}))
        for (year, half, person, status, cap, ts, name_found, titles, quote, sha, url) in c.execute(
                'select year, half, person, status, capture_url, wayback_timestamp, name_found, titles_json, quote, sha256, url from profile_plan '
                'where dept=? order by year, half, person, url', (dept,)):
            h = halves[(year, half)]
            h['people'].add(person)
            if status == 'ok' and person not in h['found']:
                h['found'][person] = (cap, ts, name_found, json.loads(titles), json.loads(quote), sha, url)
        for (year, half), h in sorted(halves.items()):
            n, m = len(h['found']), len(h['people'])
            for person, (cap, ts, name_found, titles, parts, sha, url) in sorted(h['found'].items()):
                dt = [t for t in titles if title_match[dept].search(t)]
                semantic_name = given_first(name_found) if ',' in name_found else name_found
                if (settings(next(d for d in cfg['departments'] if d['code'] == dept))['format'] == 'cityu_staff_profile'
                        and PF.caps_family_first(name_found)
                        and PF.same_person(name_found, person, family_first_caps=True)):
                    # The plan binds this exact adjacent-roster person to this exact profile URI.
                    # Keep that semantic identity and the printed profile name as separate fields.
                    semantic_name = person
                rows.append(evidence_row(dept, f'{dept} {SLOT_SUFFIX}', year, half, ts, semantic_name, titles, dt,
                                         listing_rank(titles, dt, 'main', rank_words, None, year), url, cap, sha, public_quote(' [...] '.join(parts)), SOURCE_KIND,
                                         f'archived profile page dated {ts[:8]}; person listed in an adjacent-half roster'))
                rows[-1]['name_listed'] = name_found
                counts['profile_rows'] += 1
            cov.append((dept, year, f'{SLOT_SUFFIX} {half}',
                        f'partial: profile evidence ({n} of {m} adjacent-roster people found)' if n else
                        f'nocapture: profile evidence found 0 of {m} adjacent-roster people'))
    return rows, cov, counts


# ---------------------------------------------------------------- edition-dated captures

EDITION_COVERS = ('academic_year',)


def parse_edition(flat, rx):
    """'YYYY-YYYY' of the edition a catalog page prints, read by the charter regex (two groups: start year, end year of 2 or 4 digits;
    '2019-2020', '2019-20', '2017-19'), or None (no match, or a label that is not a 1-3 year span: no extension)."""
    m = rx.search(flat or '')
    if not m or len(m.groups()) < 2:
        return None
    a, b = m.group(1), m.group(2)
    if not (a and b and a.isdigit() and b.isdigit() and len(a) == 4 and len(b) in (2, 4)):
        return None
    start = int(a)
    end = int(b) if len(b) == 4 else start - start % 100 + int(b) + (100 if int(b) < start % 100 else 0)
    return f'{start}-{end}' if 2000 <= start <= 2100 and 1 <= end - start <= 3 else None


def edition_halves(label):
    """The half-years an academic-year edition 'S-E' covers: S H2 through E H1 (2019-2020: 2019H2, 2020H1; 2017-2019: four halves)."""
    s, e = (int(x) for x in label.split('-'))
    return [(y, h) for y in range(s, e + 1) for h in ('H1', 'H2') if half_index(s, 'H2') <= half_index(y, h) <= half_index(e, 'H1')]


def edition_extension(rows, slots, edition_of, own_ok):
    """(new rows, [(dept, year, half, slot, label, kind)]): for every roster row whose capture printed an edition (edition_of[capture_url] = 'YYYY-YYYY'),
    the same row for each OTHER half-year the edition covers that has no ok capture of its own (own_ok(dept, slot, year, half)). observed stays the
    capture date; every row of the capture (own half included) records `edition` and evidence_basis = 'printed_edition'. Slots without an
    `edition` setting, and captures with no label, are untouched."""
    new, covered = [], []
    for r in rows:
        label = edition_of.get(r.get('capture_url')) if r.get('slot') in slots else None
        if not label:
            continue
        r['edition'], r['evidence_basis'] = label, 'printed_edition'
        for y, h in edition_halves(label):
            if (y, h) != (r['year'], r['half']) and not own_ok(r['dept'], r['slot'], y, h):
                new.append(dict(r, year=y, half=h, edition_extended_from=f"{r['year']}{r['half']}"))
                covered.append((r['dept'], y, h, r['slot'], label, r['kind']))
    return new, sorted(set(covered))


def edition_coverage(covered, names):
    """[(dept, year, coverage name, status)]: 'ok' for a main (full roster) slot, else 'partial: edition_dated (N names)'. `names` = {(dept, year, half, slot): count}."""
    out = []
    for dept, y, h, slot, label, kind in covered:
        out.append((dept, y, f'{slot} edition {label} {h}', 'ok' if kind == 'main' else f"partial: edition_dated ({names.get((dept, y, h, slot), 0)} names)"))
    return out


# ---------------------------------------------------------------- reviewed dated evidence (ladder steps 3 and 5 share one row path)

DATED_KINDS = re.compile(r'[a-z][a-z0-9_]{2,40}$')
DATED_EDITION = re.compile(r'(\d{4})\s*[-–—/]\s*(\d{4}|\d{2})(?!\d)')
DATED_PARTIAL = re.compile(r'partial: ([a-z][a-z0-9_]+) \((\d+) names?\)')


def reviewed_html_content_type(raw, content_type, encoding):
    """A reviewed reader setting never rewrites the original receipt or its bytes.

    Western legacy HTML can omit a charset and contain non-UTF-8 names. Require
    an explicit reviewed choice; never override a declaration or guess a codec.
    https://html.spec.whatwg.org/multipage/parsing.html#determining-the-character-encoding
    """
    if encoding is None:
        return content_type
    if (encoding != 'windows-1252' or not (content_type or '').lower().startswith('text/html')
            or re.search(r'charset\s*=', content_type or '', re.I)
            or re.search(rb'<meta\b[^>]*charset\s*=', raw, re.I)
            or raw.startswith((b'\xef\xbb\xbf', b'\xff\xfe', b'\xfe\xff'))):
        raise ValueError('source_encoding requires undeclared legacy HTML and windows-1252')
    try:
        raw.decode('utf-8')
    except UnicodeDecodeError:
        pass
    else:
        raise ValueError('source_encoding is unnecessary for valid UTF-8')
    raw.decode('windows-1252')  # fail on unmappable bytes rather than supplying replacement names
    return content_type + '; charset=windows-1252'


def dated_table_name_order(raw_zlib):
    """Read explicit family/given columns; a flat name never authorizes reversal."""
    from bs4 import BeautifulSoup
    from school_web import body
    expected = ['Last Name', 'First Name', 'Title', 'Department']
    found, names = False, collections.defaultdict(list)
    for table in BeautifulSoup(body(raw_zlib), 'html.parser').select('table'):
        rows = table.find_all('tr')
        if not rows:
            continue
        cells = lambda row: [' '.join(c.get_text(' ', strip=True).split())  # noqa: E731
                             for c in row.find_all(['td', 'th'], recursive=False)]
        if cells(rows[0]) != expected:
            continue
        if found:
            raise ValueError('dated evidence family_given_table has ambiguous original column headers')
        found = True
        for row in rows[1:]:
            values = cells(row)
            if len(values) == 4 and all(values):
                family, given, title, department = values
                names[(family + ' ' + given, title, ' '.join(values))].append(
                    dict(name=given + ' ' + family, family=family, given=given,
                         department=department))
    if not found:
        raise ValueError('dated evidence family_given_table needs explicit original Last Name / First Name / Title / Department columns')
    return names


def dated_evidence_rows(manifest, live_con, dept_codes, rank_words, title_match, listing_rank, public_quote, flat_of, window=(2000, 2100), given_first=None):
    """([row], [(dept, year, coverage name, status)], Counter) from the reviewed hierarchy/<key>/reviewed/dated-evidence.json.

    Evidence that was FETCHED now (school_web.live, table `live`) but PRINTS a past date: a live past unit outline, a live copy of a past catalog edition,
    a PDF annual report. Each source: dept, slot, source_kind, url, sha256, fetched_at (the receipt of the stored page), evidence_date ({year, half} or
    {year, academic_year}), date_text (text that proves the date: it must occur in the page text or its URL), entries [{name, title?, quote, profile?}], and
    complete + expected_entries when the source is a whole roster. Every quote must be verbatim in the stored page, hold the name and title, and
    the stored bytes must hash to sha256. Rows carry the source_kind, observed = the evidence date, fetched_at apart; coverage is
    'partial: <source_kind> (N names)' unless every source of the half is complete (then 'ok'). An explicit profile:null keeps a collective document
    from becoming a personal identity pointer; omission retains the legacy source-URL pointer. flat_of(raw_zlib, content_type, url) -> page text.
    """
    rows, cov, counts = [], [], collections.Counter()
    groups = collections.defaultdict(lambda: dict(names=set(), complete=True))
    for src in manifest.get('sources') or []:
        where = f"{src.get('dept')}/{src.get('source_kind')}/{src.get('url') or src.get('capture_url')}"
        dept, kind, url, ev = src.get('dept'), src.get('source_kind'), src.get('url'), src.get('evidence_date') or {}
        if dept not in dept_codes or not isinstance(kind, str) or not DATED_KINDS.match(kind) or not isinstance(src.get('slot'), str):
            raise ValueError(f'dated evidence source needs a known dept, a slot and a source_kind: {where}')
        year, half, ay = ev.get('year'), ev.get('half'), ev.get('academic_year')
        if type(year) is not int or not window[0] <= year <= window[1] or (half not in ('H1', 'H2')) == (not re.fullmatch(r'\d{4}-\d{4}', ay or '')):
            raise ValueError(f'dated evidence needs year plus exactly one of half (H1/H2) or academic_year (YYYY-YYYY): {where}')
        complete, expected, entries = src.get('complete') is True, src.get('expected_entries'), src.get('entries') or []
        if not entries or not isinstance(src.get('date_text'), str) or not src['date_text'].strip():
            raise ValueError(f'dated evidence needs entries and the date_text that proves the date: {where}')
        if ay and (parse_edition(src['date_text'], DATED_EDITION) != ay or not int(ay[:4]) <= year <= int(ay[-4:])):
            raise ValueError(f'dated evidence academic_year must match its explicit edition date_text and include its anchor year: {where}')
        if complete and (type(expected) is not int or expected != len(entries)):
            raise ValueError(f'complete dated evidence needs expected_entries equal to the entries: {where}')
        cap_url = src.get('capture_url')
        if cap_url:    # a Wayback-only source (live host behind a challenge): receipt = the stored capture's sha256 and wayback_timestamp
            row = live_con.execute('select fetched_at,http_status,sha256,raw_zlib,content_type,wayback_timestamp,page_url from captures where capture_url=?', (cap_url,)).fetchone()
            if not row or row[1] != 200 or not row[3] or row[2] != src.get('sha256') or row[5] != src.get('wayback_timestamp') or not src.get('wayback_timestamp'):
                raise ValueError(f'dated evidence receipt (sha256, wayback_timestamp) does not match the stored capture: {where}')
            if src.get('fetched_at') not in (None, row[0]):
                raise ValueError(f'dated evidence fetched_at does not match the stored capture: {where}')
            saved, url = row[:5], cap_url
            cap_extra = dict(wayback_timestamp=row[5])
        else:
            cap_extra = {}
            saved = live_con.execute('select fetched_at,status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
            if not saved or saved[1] != 200 or not saved[3] or saved[2] != src.get('sha256') or saved[0] != src.get('fetched_at'):
                raise ValueError(f'dated evidence receipt (sha256, fetched_at) does not match the stored live page: {where}')
        if hashlib.sha256(zlib.decompress(saved[3])).hexdigest() != saved[2]:
            raise ValueError(f'dated evidence stored bytes do not hash to the receipt: {where}')
        encoding = src.get('source_encoding')
        reader_type = reviewed_html_content_type(zlib.decompress(saved[3]), saved[4], encoding)
        flat = flat_of(saved[3], reader_type, url)
        norm = lambda t: ' '.join((t or '').split())  # noqa: E731
        if norm(src['date_text']) not in flat and norm(src['date_text']) not in url:
            raise ValueError(f'dated evidence date_text is not in the page or its URL: {where}')
        order = src.get('name_order')
        if order not in (None, 'family_given_table'):
            raise ValueError(f'dated evidence unknown name_order: {where}')
        ordered_names = dated_table_name_order(saved[3]) if order else None
        # an academic-year source covers S H2 .. E H1 (2018-2019: 2018H2, 2019H1; the same rule as an edition-dated capture); a half source its own half
        spans = [(y, h) for y, h in edition_halves(ay) if window[0] <= y <= window[1]] if ay else [(year, half)]
        norm = lambda t: ' '.join((t or '').split())  # noqa: E731
        for e in entries:
            name, title, quote = norm(e.get('name')), norm(e.get('title')), norm(e.get('quote'))
            profile = e.get('profile', url)
            if profile is not None and profile != url:
                raise ValueError(f'dated evidence profile must be null or the receipted source URL: {where}')
            parts = e.get('quote_parts')
            if parts is not None:
                if (quote or not isinstance(parts, list) or not parts
                        or any(not isinstance(p, str) or not norm(p) for p in parts)):
                    raise ValueError(f'dated evidence quote_parts must be nonempty excerpts without another quote: {where}')
                parts = [norm(p) for p in parts]
                if (not name or name not in parts[0] or any(p not in flat for p in parts)
                        or (title and not any(title in p for p in parts))):
                    raise ValueError(f'dated evidence quote_parts/name/title are not verbatim in the page: {where}: {name!r}')
                quote = ' [...] '.join(parts)
            elif not name or not quote or quote not in flat or name not in quote or (title and title not in quote):
                raise ValueError(f'dated evidence entry quote/name/title is not verbatim in the page: {where}: {name!r}')
            ordered = None
            if ordered_names is not None:
                matches = ordered_names.get((name, title, quote), [])
                if len(matches) != 1:
                    raise ValueError(f'dated evidence family_given_table needs one exact original name/title/department row: {where}: {name!r}')
                ordered = matches[0]
            titles = [title] if title else []
            for y, h in spans:
                dt = [t for t in titles if title_match[dept].search(t)]
                observed = f'{y}{"0101" if h != "H2" else "0701"}' if not ay else f'{spans[0][0]}0701'
                extra = dict(fetched_at=saved[0], date_text=norm(src['date_text']), **cap_extra, **({'academic_year': ay} if ay else {}),
                             **({'source_encoding': encoding} if encoding else {}))
                row = evidence_row(dept, src['slot'], y, h, observed, name, titles, dt, listing_rank(titles, dt, 'main', rank_words, None, y),
                                   profile, url, saved[2], public_quote(quote), kind, f'{kind}: evidence date {ay or str(y) + h}, fetched {saved[0][:10]}', **extra)
                if given_first:   # the listing formats' normalisation: 'Last, First' -> 'First Last' (name_listed keeps the printed form)
                    row['name'] = given_first(name)
                if ordered:
                    canonical = given_first(ordered['name']) if given_first else ordered['name']
                    row.update(name=canonical, reviewed_name_forms=list(dict.fromkeys([canonical, name])), source_name_order=order,
                               source_name_parts=dict(family=ordered['family'], given=ordered['given']),
                               source_table_department=ordered['department'])
                rows.append(row)
                counts['dated_rows'] += 1
                groups[(dept, y, f'{kind} {h}')]['names'].add(row['name'])
        for y, h in spans:
            groups[(dept, y, f'{kind} {h}')]['complete'] &= complete
    for (dept, year, name), g in sorted(groups.items()):
        cov.append((dept, year, name, 'ok' if g['complete'] else f"partial: {name.rsplit(' ', 1)[0]} ({len(g['names'])} names)"))
    return rows, cov, counts


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('key')
    ap.add_argument('--max-requests', type=int, default=400)
    ap.add_argument('--budget', type=int, default=3300, help='seconds; no new person URL starts after it (a 59-minute job)')
    ap.add_argument('--dept', action='append', help='only this department code (repeatable)')
    ap.add_argument('--status', action='store_true', help='print the plan summary and exit')
    a = ap.parse_args(argv)
    if a.status:
        import school_web as sw
        con = sw.wb.db(a.key)
        ensure_tables(con)
        for (d, h), v in sorted(summary(con).items()):
            print(d, h, json.dumps(v))
        return 3 if pending(con) else 0
    return run(a.key, a.max_requests, a.budget, set(a.dept or []))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
