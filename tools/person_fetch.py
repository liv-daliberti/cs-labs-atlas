"""Live, polite fetch of the person-website queue (scratch/websites-b/queue-<school>.jsonl) with the lab-page audit's fetcher.

Uses labpage_audit.Kit in live-only mode: robots.txt honoured (a host naming ClaudeBot / anthropic-ai / Claude-Web is never used), per-host
pacing and Crawl-delay from the toolkit, a challenged or 403/429 host is remembered and skipped, a charter 'wayback-only' host is not
fetched live, and nothing is fetched from Wayback here. Pages go to the existing capture-store format (lpcap schema), in
<scratch>/websites-b/captures-<school>.sqlite, never as loose files. Results (one line per URL, resumable) go to
<scratch>/websites-b/fetched-<school>.jsonl; person_websites.py reads them.

  person_fetch.py <school> [--workers 8] [--deadline 3000] [--limit N]
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P

DIR = Path(os.environ.get('CS_WEBSITES_DIR') or P.ROOT / 'scratch' / 'websites-b')
SKIP = re.compile(r'(?:^|\.)(?:scholar\.google\.[a-z.]+|linkedin\.com|twitter\.com|x\.com|facebook\.com|instagram\.com|researchgate\.net|'
                  r'academia\.edu|orcid\.org|dblp\.org|mathgenealogy\.org|academictree\.org|semanticscholar\.org|github\.com|'
                  r'deepblue\.lib\.umich\.edu|news\.umich\.edu|record\.umich\.edu)$', re.I)
TAGS = re.compile(r'<(script|style)\b.*?</\1>|<[^>]+>', re.S | re.I)


def han_text(body):
    """The page text with its Han characters, whitespace removed (UTF-8, else GBK/GB18030)."""
    import html
    try:
        raw = body.decode('utf-8')
    except UnicodeDecodeError:
        raw = body.decode('gb18030', 'replace')
    return re.sub(r'\s+', '', html.unescape(TAGS.sub(' ', raw)))


def text_of(body):
    import html
    import unicodedata
    try:
        raw = body.decode('utf-8')
    except UnicodeDecodeError:   # a GBK-encoded page (PKU college site www2.coe.pku.edu.cn, 谢广明 2026-11-25) read as UTF-8 loses every Han name
        raw = body.decode('gb18030', 'replace')
    t = html.unescape(TAGS.sub(' ', raw))
    t = unicodedata.normalize('NFKD', t)
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', ''.join(c for c in t if not unicodedata.combining(c)).lower()).split())


def names_person(body, person, names=None):
    """(True, quote) when the page text holds the person's first and last name; the quote is the text around the last name. A Han-keyed person
    (no Latin tokens) counts through pi_name_signal: the registry's Latin names `names`, then pinyin, family and given together."""
    if re.search(r'[\u4e00-\u9fff]', person):   # a Han-keyed person on a Han-language page: the full Han name verbatim (text_of keeps Latin letters only)
        han = han_text(body)
        i = han.find(person)
        if i >= 0:
            return True, han[max(0, i - 20):i + len(person) + 20]
    t = text_of(body)
    toks = [w for w in re.sub(r'[^a-z ]+', ' ', text_of(person.encode())).split() if len(w) > 1]
    if len(toks) < 2:
        import pi_name_signal as N
        if N.HAN.search(person) or any(N.HAN.search(str(n)) for n in names or []):
            if N.page_names_pi(t, person, names):
                i = min((t.find(f) for f, _ in N.readings(person, names) if f in t), default=0)
                return True, t[max(0, i - 60):i + 80]
        # A Hangul-keyed person (POSTECH 옥정슬, 2026-12-17) has no Latin tokens and no Han: try the registered Latin names below, under
        # the same full-name rule as everyone else; with none registered there is nothing to match.
        if not any(len([w for w in text_of(str(n).encode()).split() if len(w) > 1]) >= 2 for n in names or []):
            return False, None
    # A surname in the heading and a given name in an unrelated publication
    # are not one person's name (Jong-Hyeok Lee on WonKee Lee's website).
    # Ignore single-letter middle initials, but require a complete reviewed
    # spelling together, including the given-name parts of hyphenated names.
    page = ' '.join(w for w in t.split() if len(w) > 1)
    # The page side of the same convention: 'Vincent (Vince) W. Freeh', 'Kathryn (Katie) T. Stolee' (NC State 2026-12-14). A short
    # parenthesised word between name parts is dropped in a second view of the page; the full name must still be contiguous there.
    pages = [page]
    if isinstance(body, (bytes, bytearray)) and b'(' in body:
        pages.append(' '.join(w for w in text_of(re.sub(rb'\(\s*[A-Za-z][A-Za-z.\'-]{0,15}\s*\)', b' ', bytes(body))).split() if len(w) > 1))
    # A hyphenated given name is the same spelling as the joined one: 'Kyung-Tae Kim' on the page is registered 'Kyungtae Kim' (POSTECH
    # 2026-12-17). Only the hyphen between two letters is dropped; the full name must still be contiguous in that view.
    if isinstance(body, (bytes, bytearray)) and b'-' in body:
        pages.append(' '.join(w for w in text_of(re.sub(rb'(?<=[A-Za-z])-(?=[A-Za-z])', b'', bytes(body))).split() if len(w) > 1))
    # A registered name with a parenthesised short form ('Thrasyvoulos (Thrasos) Pappas', Northwestern 2026-12-13) is two complete
    # spellings, never the three words together: try it without the parentheses and with the short form as the given name.
    spellings = []
    for name in [person] + list(names or []):
        spellings.append(name)
        m = re.fullmatch(r'\s*(.*?)\s*\(([^()]+)\)\s*(.*?)\s*', str(name))
        if m and m[1] and m[3]:
            spellings += [f'{m[1]} {m[3]}', f'{m[2]} {m[3]}']
        joined = re.sub(r'(?<=[A-Za-z])-(?=[A-Za-z])', '', str(name))
        if joined != str(name):   # the hyphen rule above, from the registered side ('Kyung-Tae Kim' registered, 'Kyungtae Kim' printed)
            spellings.append(joined)
    for name in spellings:
        words = [w for w in text_of(str(name).encode()).split() if len(w) > 1]
        if len(words) < 2:
            continue
        phrase = ' '.join(words)
        for view in pages:
            hit = re.search(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)', view)
            if hit:
                i = hit.start()
                return True, view[max(0, i - 60):hit.end() + 80]
    return False, None


def plausible_owner(url, person):
    """A name token (3+ letters) of the person appears in the URL's host or path, e.g. eunhyesong.info, /~jag, /faculty/linsey."""
    import unicodedata
    u = unicodedata.normalize('NFKD', url or '').encode('ascii', 'ignore').decode().lower()
    toks = [w for w in re.sub(r'[^a-z ]+', ' ', unicodedata.normalize('NFKD', person).encode('ascii', 'ignore').decode().lower()).split() if len(w) >= 3]
    sp = urlsplit(u if '//' in u else '//' + u)
    host = sp.hostname or ''
    reg = registrable(host)
    if re.search(r'(?:^|\.)(?:edu|ac\.[a-z]{2}|edu\.[a-z]{2})$', reg):   # an institution's own domain names no person ('shi' is in 'washington.edu', UW 2026-11-22)
        host = host[:-len(reg)]
    where = host + ' ' + sp.path + ('?' + sp.query if sp.query else '')
    return any(t in where for t in toks) or any(t[:3] in re.sub(r'[^a-z]', '', sp.path) for t in toks[-1:])


GENERIC = re.compile(r'feedback|post-a-job|machineshop|studentaffairs|life-design|/directory|/jobs?\b|careers|/news|/events?\b|/contact|login|/admissions', re.I)


def last_name_on_page(body, person, names=None):
    t = text_of(body).split()
    toks = [w for w in re.sub(r'[^a-z ]+', ' ', text_of(person.encode())).split() if len(w) > 1]
    if not toks:
        import pi_name_signal as N
        return N.page_names_pi(text_of(body), person, names)
    return toks[-1] in t


def registrable(host):
    parts = (host or '').lower().split('.')
    k = 3 if len(parts) >= 3 and parts[-2] in ('co', 'ac', 'edu', 'com', 'org', 'gov', 'net') else 2
    return '.'.join(parts[-k:])


MAX_HOPS = 5


def follow(kit, school, url, locations):
    """Fetch url; follow same-registrable-domain 301/302/307/308 redirects (max 5 hops). Each hop goes through the toolkit's fetch,
    so robots.txt, AI-agent groups, pacing and host refusals are checked per hop. -> (result, hops [urls visited after the first])."""
    g, hops, cur = kit.lpcap.fetch(school, url), [], url
    while g.get('status') in (301, 302, 303, 307, 308) or g.get('http_status') in (301, 302, 307, 308) and g.get('status') is None:
        loc = locations.get(cur)
        if not loc or len(hops) >= MAX_HOPS:
            g['error'] = g.get('error') or ('redirect-without-location' if not loc else 'too-many-redirects')
            break
        from urllib.parse import urljoin
        dest = urljoin(cur, loc)
        if registrable(urlsplit(dest).hostname) != registrable(urlsplit(url).hostname) or urlsplit(dest).scheme not in ('http', 'https'):
            g['error'] = 'redirect-to-other-site'
            g['redirect_to'] = dest
            break
        hops.append(dest)
        cur = dest
        g = kit.lpcap.fetch(school, dest)
    return g, hops


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('school')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--deadline', type=int, default=3000, help='seconds; remaining URLs stay queued')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--refetch-redirects', action='store_true', help='re-fetch URLs whose recorded result was an unfollowed 3xx')
    a = ap.parse_args()
    os.environ['CS_ATLAS_LABPAGE_LIVE_ONLY'] = '1'
    import labpage_audit as L
    DIR.mkdir(parents=True, exist_ok=True)
    store = DIR / f'captures-{a.school}.sqlite'
    kit = L.Kit(a.school)
    os.environ['LPCAP_LOCAL'] = str(store)   # new captures go to the scratch store; reads still cover the school's earlier stores
    kit.store = store
    kit.lpcap.connect(a.school).close()
    locations = {}
    send = kit.lpcap._sess.send

    def send_keep_location(request, **kw):   # the live-only transport returns 3xx unfollowed; remember where it points
        r = send(request, **kw)
        if getattr(r, 'status_code', None) in (301, 302, 303, 307, 308) and r.headers.get('Location'):
            locations[request.url] = r.headers['Location']
        return r
    kit.lpcap._sess.send = send_keep_location
    out = DIR / f'fetched-{a.school}.jsonl'
    latest = {}
    if out.exists():
        for line in out.open():
            x = json.loads(line)
            latest[x['url']] = x
    done = {u for u, x in latest.items() if not (a.refetch_redirects and x.get('status') in (301, 302, 303, 307, 308))}
    rows = [json.loads(line) for line in (DIR / f'queue-{a.school}.jsonl').open()]
    todo, seen = [], set(done)
    for r in rows:
        u = r.get('url')
        if not u or u in seen or r.get('mode') == 'wayback_only' or SKIP.search(urlsplit(u).hostname or ''):
            continue
        if a.refetch_redirects and u not in latest:
            continue
        seen.add(u)
        todo.append(r)
    byhost = {}
    for r in todo[:a.limit]:
        byhost.setdefault(urlsplit(r['url']).hostname or '', []).append(r)
    t0 = datetime.datetime.now()

    def work(group):
        res = []
        for r in group:
            if (datetime.datetime.now() - t0).total_seconds() > a.deadline:
                break
            at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
            g, hops = follow(kit, a.school, r['url'], locations)
            body = g.get('content') or b''
            ok = g.get('status') == 200 and bool(body)
            who = r['person']
            named, quote = names_person(body, who) if ok else (False, None)
            res.append(dict(url=r['url'], person=who, role=r.get('role'), kind=r.get('kind'), lab=r.get('lab'), at=at,
                            status=g.get('http_status') or g.get('status'), error=g.get('error'), sha256=g.get('sha256') if ok else None,
                            final_url=g.get('final_url') or r['url'], redirect_hops=hops or None, redirect_to=g.get('redirect_to'),
                            names_person=named, last_name_on_page=bool(ok and last_name_on_page(body, who)), quote=quote))
        return res

    n = 0
    with cf.ThreadPoolExecutor(a.workers) as ex, out.open('a') as f:
        for res in ex.map(work, byhost.values()):
            for x in res:
                f.write(json.dumps(x, ensure_ascii=False) + '\n')
                n += 1
            f.flush()
    print(a.school, 'queued', len(todo), 'fetched_now', n, 'previously_done', len(done))


if __name__ == '__main__':
    sys.exit(main())
