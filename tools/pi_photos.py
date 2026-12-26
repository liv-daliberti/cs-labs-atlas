"""Stage 13: one source-backed photo of every PI (owner request 2026-12-25; docs/PI-PHOTOS.md).

  atlas pi-photos collect <school> [--pi NAME] [--limit N] [--offline] [--wayback] [--retry]
        read the pages stage 3 already stored (own site, school profile, department listing), pick the image that the
        PAGE says is this PI, fetch it politely, keep the bytes in stores/<school>/pi-photos.sqlite as a PROPOSAL
  atlas pi-photos sheet <school> --out DIR      numbered contact sheets + sheet.json of the proposals awaiting review
  atlas pi-photos record <school> REVIEW.json   [{pi, sha256, decision: accept|reject|opt_out, reviewer, note}]
  atlas pi-photos status <school>|all [--write] per-PI outcome, counts, STAGE-13.md
  atlas pi-photos export <school> [...] --display link|thumbnail --out DIR     the website's data file

Rules
- Identity comes from the page (alt text, caption, file name, whose page it is), never from what a face looks like.
- An image whose text names somebody else is never proposed; a PI's own page is the only place a generic name
  ("me.jpg", "headshot.png") counts.
- Nothing is shown before a reviewer accepts it, and opt_out is permanent: collect, record and export all honour it.
- Fetching is school_web.live: robots.txt, per-host delay, refusals and challenges stop the host.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import re
import sqlite3
import string
import subprocess
import tempfile
import time
import unicodedata
import urllib.parse
import zlib
from pathlib import Path

import atlas_paths as P

HINT = re.compile(r'head-?_?shot|portrait|profile|photo|avatar|selfie|(?<![a-z])(?:me|face|pic|picture|bio|faculty)(?![a-z])|头像|照片|相片|證件照|证件照', re.I)
NOT_PORTRAIT = re.compile(r'logo|icon|sprite|banner|favicon|pixel|badge|spinner|tracking|header|footer|button|arrow|qr-?code|/flags?/|placeholder|default[-_]?(?:user|avatar|profile|image)|(?:user|avatar|profile|image|person)[-_]default|silhouette|^(?:error|loading|blank|menu)\b|^(?:nav|close|position|search|bg|btn|share|phone|wechat|weixin)(?:[-_.\d]|$)', re.I)
NOT_CONTENT = re.compile(r'statcounter|flagcounter|clustrmaps|piwik|matomo|facebook\.com/tr\b|linkedin\.com/collect|shields\.io|/badge/|d=identicon|spamspan|error-page|/spacer\.|img-404', re.I)   # counters, trackers, badges
GENERIC_ALT = set('''a an and the of for to my me i photo photograph picture pic image img headshot head shot portrait profile user avatar face bio
faculty professor prof dr phd thumbnail icon self selfie by in at on is with alt missing not available small large square cropped copy final web new
personal homepage home page jpg jpeg png gif webp 头像 照片 个人照片 教师照片 相片 证件照'''.split())
WAYBACK = re.compile(r'^https?://web\.archive\.org/web/(\d{4,14})[a-z_]*/(https?):/+(.+)$', re.I)
OWN = ('pi_homepage', 'school_profile')    # pages about one person; a lab_site shows the whole group
LISTING = ('department_listing',)          # many people: only an image that carries the PI's full name counts
MAGIC = ((b'\xff\xd8\xff', 'jpeg'), (b'\x89PNG\r\n\x1a\n', 'png'), (b'GIF8', 'gif'))
MIN_SIDE, MAX_BYTES, TRIES = 80, 20_000_000, 4
LOOKED_AT = ('on_several_pis_pages', 'not_an_image', 'too_small', 'not_portrait_shaped', 'rejected_by_review', 'archive_404')
DEAD = set()   # hosts whose robots.txt did not answer in this process
CLOSED = ('accepted', 'no_photo_on_checked_pages', 'opted_out')
DECISIONS = {'accept': 'accepted', 'reject': 'rejected', 'opt_out': 'opted_out'}


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def words(s):
    """Folded words; camelCase is split so ChrisRose.jpg reads as chris, rose."""
    s = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', urllib.parse.unquote(s or ''))
    s = ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).lower()
    return re.findall(r'[^\W\d_]+', s)


def name_keys(names):
    """(first, last) of every spelling of the PI; CJK and one-word names are kept whole."""
    out = []
    for n in names:
        w = words(re.sub(r'\([^)]*\)|\[[^\]]*\]|"[^"]*"', ' ', n))
        if len(w) >= 2:
            first, last = next((x for x in w[:-1] if len(x) > 1), w[0]), w[-1]
            if not given(last):   # surname first: CHAN, Katie K H is (katie, chan); (chan, h) would fit CHAN, Rosa H M (CityU)
                full = [x for x in w if given(x)]
                if full:
                    first, last = full[1] if len(full) > 1 else next(x for x in w if not given(x)), full[0]
            out.append((first, last))
        elif w:
            out.append((w[0], w[0]))
    return list(dict.fromkeys(out))


def given(first):
    """An initial is not a first name: CHAN, C H fits every Chan of a department (CityU). A CJK character is a name."""
    return len(first) > 1 or not first.isascii()


def without(tokens, keys):
    """The words left after one occurrence of the PI's own first and last name."""
    for a, b in keys:
        if a in tokens and b in tokens:
            left = list(tokens)
            for x in {a, b}:
                left[left.index(x)] = ''
            return left
    return tokens


def near(tokens, a, b):
    """First and last name within three words of each other, in either order."""
    return any(abs(i - j) <= 3 for i, x in enumerate(tokens) if x == a for j, y in enumerate(tokens) if y == b)


def original(url):
    """(original url, Wayback timestamp or None)."""
    m = WAYBACK.match(url or '')
    return (f'{m.group(2)}://{m.group(3)}', m.group(1)) if m else (url, None)


def has(tokens, part):
    """A name part as its own word, or inside a run-together file name (felzenszwalb, jeffhuang) when it is long enough."""
    return part in tokens or (len(part) >= 4 and any(part in t for t in tokens))


def together(tokens, a, b):
    """Both names in a file name: as words, or run together (jeffhuang, smithphoto). A part inside another name does not count
    (zhangjingzhao.jpg is not Zhao Hang)."""
    if a == b:   # a name kept whole: 정재웅교수.jpg
        return a in tokens or (len(a) >= 3 and any(t.startswith(a) for t in tokens))
    if any(len(a + b) >= 6 and (a + b in t or b + a in t) for t in tokens):
        return True
    edge = lambda x: x in tokens or (len(x) >= 4 and any(t.startswith(x) or t.endswith(x) for t in tokens))
    return edge(a) and edge(b) and (a in tokens or b in tokens or not any(a in t and b in t and len(t) < len(a) + len(b) for t in tokens))


NEWS_WORDS = 14
COMPANY = re.compile(r"\b(?:and|with|from|&)\s+[A-Z][\w'-]+\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+")


def score(text, filename, keys, page_kind, others=()):
    """(points, why) of one image for one PI; 0 = never propose. text = alt/title/caption; others = colleagues' (first, last)."""
    t, f = words(text), words(filename)
    others = [k for k in others if given(k[0])]
    # a PI known only by initials (R. Sekar) keeps them, unless a colleague has the same last name
    named = [k for k in keys if given(k[0])] or [k for k in keys if not any(b == k[1] for _, b in others)]
    own = page_kind in OWN
    full_text = any(a in t and b in t for a, b in named)
    full_file = any(together(f, a, b) for a, b in named)
    # names a colleague: another person's portrait, or a shot of several people
    # (the PI's own words do not count twice: Leong Wei Lin is not the colleague Wei Lin)
    rest_t, rest_f = without(t, named), without(f, named)
    if any(a != b and (near(rest_t, a, b) or near(rest_f, a, b)) for a, b in others if (a, b) not in keys):
        return 0, 'names_another_person'
    if full_text:
        # a sentence about an event is a worse bet than any plain portrait
        if len(t) > NEWS_WORDS or COMPANY.search(text):
            return 45, 'full_name_in_long_text'
        return 100, 'full_name_in_text'
    if full_file:
        return 90, 'full_name_in_file_name'
    if page_kind in LISTING:
        return 0, 'listing_image_without_full_name'
    last = any(b in t or has(f, b) for _, b in keys)
    first = any(a in t or a in f for a, _ in named)
    unknown = [x for x in t if x not in GENERIC_ALT and len(x) > 1 and not any(x in k for k in keys)]
    if page_kind == 'school_profile':   # an alt text that only repeats the file name (jfcai | jfcai.jpg) says nothing about someone else
        unknown = [x for x in unknown if x not in f]
    if unknown and not last and not first:
        return 0, 'text_about_something_else'
    if last:
        return (70 if own else 60), 'surname'
    if own and first:
        return 50, 'first_name_on_own_page'
    if own and HINT.search(filename + ' ' + text):
        return 40, 'portrait_word_on_own_page'
    return 0, 'nothing_ties_it_to_the_pi'


IMAGE_LINK = re.compile(r'^[^\s<>"]+\.(?:jpe?g|png|webp|gif)(?:\?[^\s<>"]*)?$', re.I)
NOT_A_HOME = re.compile(r'(?:^|\.)(?:orcid\.org|dblp\.org|dblp\.uni-trier\.de|google\.[a-z.]+|linkedin\.com|twitter\.com|x\.com|facebook\.com|youtube\.com|github\.com|wikipedia\.org|doi\.org|arxiv\.org|researchgate\.net|semanticscholar\.org)$', re.I)


def json_rows(html):
    """Every object of a JSON document, or None when the page is not JSON."""
    raw = html.encode() if isinstance(html, str) else html
    if raw.lstrip()[:1] not in (b'{', b'['):
        return None
    try:
        todo, rows = [json.loads(raw.decode('utf-8', 'replace'), strict=False)], []
    except ValueError:
        return None
    while todo:
        x = todo.pop()
        if isinstance(x, dict):
            rows.append(x)
        todo += [v for v in (x.values() if isinstance(x, dict) else x) if isinstance(v, (dict, list))]
    return rows


TSITES = re.compile(r'\.addimg\(\s*"([^"]+)"\s*,\s*"[^"]*"\s*,\s*"([^"]*)"')   # the faculty-homepage system many Chinese universities use


def script_rows(html):
    """Objects of the JSON arrays written inside a page's scripts (staff lists the browser draws: Beihang)."""
    text, rows, at = html.decode('utf-8', 'replace') if isinstance(html, bytes) else html, [], 0
    while (m := re.compile(r'\[\s*\{\s*"').search(text, at)):
        try:
            value, at = json.JSONDecoder(strict=False).raw_decode(text, m.start())
            rows += [d for d in value if isinstance(d, dict)]
        except ValueError:
            at = m.end()
    return rows


def script_images(html):
    """(link, name) of images drawn by a page's scripts. A name with two different pictures is two people: neither counts."""
    text = html.decode('utf-8', 'replace') if isinstance(html, bytes) else html
    pairs = [(m[1], m[2]) for m in TSITES.finditer(text)]
    pairs += [(v, row_name(d)) for d in script_rows(text) for v in d.values() if isinstance(v, str) and IMAGE_LINK.search(v)]
    links = {}
    for link, name in pairs:
        links.setdefault(name.strip(), set()).add(link)
    return [(link, name) for link, name in pairs if name.strip() and len(links[name.strip()]) == 1]


def row_name(d):
    return next((d[k] for k in ('name', 'fullName', 'full_name', 'displayName', 'title') if isinstance(d.get(k), str)), '')


def name_links(html, page_url, keys):
    """The page a listing or lab site gives for the PI: the link whose words hold the full name. Two different ones = ambiguous = none."""
    from bs4 import BeautifulSoup
    base, ts = original(page_url)
    if (rows := json_rows(html)) is not None:
        pairs = [(row_name(d), d[k]) for d in rows for k in ('link', 'url', 'href') if isinstance(d.get(k), str)]
    else:
        soup = BeautifulSoup(html, 'html.parser')
        pairs = [(a.get_text(' ') or a.get('title') or '', a['href']) for a in soup.find_all('a', href=True)]
        pairs += [(row_name(d), d[k]) for d in script_rows(html) for k in ('link', 'url', 'href') if isinstance(d.get(k), str)]
    found = {}
    for text, href in pairs:
        w = words(text)
        if len(w) > 12 or not any(given(a) and a in w and b in w for a, b in keys):
            continue
        try:
            url, stamp = original(urllib.parse.urldefrag(urllib.parse.urljoin(base, href.strip()))[0])
            u = urllib.parse.urlsplit(url)
        except ValueError:
            continue
        if u.scheme in ('http', 'https') and u.hostname and not NOT_A_HOME.search(u.hostname) and not re.search(r'\.(?:pdf|docx?|bib|vcf|jpe?g|png|gif)$', u.path, re.I):
            found.setdefault(re.sub(r'^https?://|/$', '', url), (url, stamp or ts))
    return list(found.values()) if len(found) == 1 else []


def images(html, page_url):
    """Every image of a page: (absolute original url, archive timestamp, text, file name). page_url may be a Wayback url."""
    from bs4 import BeautifulSoup
    base, ts = original(page_url)
    if (rows := json_rows(html)) is not None:   # a directory served as data (TAMU)
        found = {}
        for d in rows:
            for v in d.values():
                if isinstance(v, str) and IMAGE_LINK.search(v):
                    url = urllib.parse.urljoin(base, v)
                    if url.startswith(('http://', 'https://')):
                        found.setdefault(url, (url, ts, row_name(d), urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1]))
        return list(found.values())
    soup = BeautifulSoup(html, 'html.parser')
    tag = soup.find('base', href=True)
    if tag:
        base = original(urllib.parse.urljoin(base, tag['href']))[0]
    out = {}

    def add(src, text):
        src = (src or '').strip()
        if not src or src.startswith(('data:', 'blob:', 'about:')):
            return
        try:
            url, stamp = original(urllib.parse.urljoin(base, src))
            url = urllib.parse.urldefrag(url)[0]
            parts = urllib.parse.urlsplit(url)
        except ValueError:
            return
        if parts.scheme not in ('http', 'https') or not parts.hostname or parts.path.lower().endswith('.svg') or NOT_CONTENT.search(url):
            return
        out.setdefault(url, (url, stamp or ts, ' '.join(text.split())[:300], parts.path.rsplit('/', 1)[-1]))

    for link, name in script_images(html):
        add(link, name)
    for im in soup.find_all('img'):
        text = ' '.join(filter(None, (im.get('alt'), im.get('title'))))
        fig = im.find_parent('figure')
        cap = fig.find('figcaption') if fig else None
        if cap:
            text += ' ' + cap.get_text(' ')
        src = im.get('src') or ''
        if not src or src.startswith('data:'):
            src = next((im[a] for a in ('data-src', 'data-lazy-src', 'data-original') if im.get(a)), '')
        if not src and im.get('srcset'):
            src = im['srcset'].split(',')[0].split()[0]
        add(src, text)
    for m in soup.select('meta[property="og:image"], meta[name="twitter:image"]'):
        add(m.get('content'), '')
    return list(out.values())


def personal(url, keys):
    """The address itself carries the PI's name and no word for a group: ylmao.github.io, personal.ntu.edu.sg/anwitaman."""
    u = urllib.parse.urlsplit(original(url)[0])
    where = urllib.parse.unquote((u.hostname or '') + u.path).lower()
    return not re.search(r'lab|group|team|people|member|staff', where) and any(len(k) >= 3 and k in where for pair in keys for k in pair)


def candidates(pages, keys, others=()):
    """Best first. pages = [(html, url, kind, sha256)]."""
    found = {}
    for html, url, kind, sha in pages:
        if kind == 'lab_site' and personal(url, keys):
            kind = 'pi_homepage'
        lead = False   # the first content image of the page has been seen
        for order, (src, ts, text, fn) in enumerate(images(html, url)):
            if NOT_PORTRAIT.search(fn) or NOT_PORTRAIT.search(text):
                continue
            points, why = score(text, fn, keys, kind, others)
            if not points and why == 'nothing_ties_it_to_the_pi' and kind in OWN and not lead:
                points, why = (20, 'lead_image_on_own_homepage') if kind == 'pi_homepage' else (15, 'lead_image_on_own_profile')
            lead = True
            if points and (src not in found or points > found[src]['points']):
                found[src] = dict(url=src, archive_ts=ts, text=text, why=why, points=points, order=order,
                                  page=url, page_kind=kind, page_sha256=sha)
    return sorted(found.values(), key=lambda c: (-c['points'], c['order']))


# ---- stored pages (stage 3) ------------------------------------------------------------------------------------------
def unpack(raw):
    raw = raw.encode() if isinstance(raw, str) else raw or b''
    for f in (zlib.decompress, gzip.decompress):
        try:
            return f(raw)
        except (OSError, EOFError, zlib.error):
            pass
    return raw


class Pages:
    """The page bytes stage 3 kept, found by their recorded sha256 (read only)."""

    def __init__(self, school):
        self.audit = self._ro(P.data('labpage-audit-captures.sqlite', school))
        self.live = self._ro(P.data('school-captures.sqlite', school))
        self.listings = self._ro(P.data('listings-captures.sqlite', school))
        self.live_url, self.listing_url = {}, {}
        if self.listings:
            try:
                self.listing_url = {s: u for u, s in self.listings.execute('select capture_url, sha256 from captures where sha256 is not null')}
            except sqlite3.Error:
                pass
        if self.live:
            try:
                self.live_url = {s: u for u, s in self.live.execute('select url, sha256 from live where status=200 and sha256 is not null')}
            except sqlite3.Error:
                pass

    @staticmethod
    def _ro(path):
        return sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60) if Path(path).is_file() else None

    def get(self, sha):
        if not sha:
            return None
        if self.audit:
            r = self.audit.execute('select content from captures where sha256=? and content is not null limit 1', (sha,)).fetchone()
            if r:
                return unpack(r[0])
        if sha in self.live_url:
            r = self.live.execute('select raw_zlib from live where url=?', (self.live_url[sha],)).fetchone()
            return unpack(r[0]) if r and r[0] else None
        if sha in self.listing_url:
            r = self.listings.execute('select raw_zlib from captures where capture_url=?', (self.listing_url[sha],)).fetchone()
            return unpack(r[0]) if r and r[0] else None
        return None


def websites(school):
    path = P.data('lab-websites.json', school)
    return {row['pi']: row for row in json.loads(Path(path).read_text())['labs']} if Path(path).is_file() else {}


def page_refs(site):
    """[(sha256, url, kind)] recorded for one PI, the most personal first."""
    if not site:
        return []
    kind = site.get('kind') or 'lab_site'
    refs = [(site.get('sha256'), site.get('url'), kind)]
    for c in site.get('checks') or []:
        src = c.get('source')
        if not c.get('sha256') or not c.get('url'):
            continue
        if src in ('school_profile', *LISTING):
            refs.append((c['sha256'], c['url'], src))
        elif src in ('candidate_site', 'web_search_reviewed'):
            refs.append((c['sha256'], c.get('final_url') or c['url'], kind))
    best = {}
    for r in refs:
        if r[0] and r[1]:
            best.setdefault(r[0], r)
    return list(best.values())


# ---- the photo store -------------------------------------------------------------------------------------------------
def db_path(school):
    return P.store(school) / 'pi-photos.sqlite'


def connect(school, write=True):
    path = db_path(school)
    if not write:
        return sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60) if path.is_file() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=60)
    c.executescript('''
      create table if not exists images (sha256 text primary key, format text, width int, height int, bytes int, content blob);
      create table if not exists outcomes (pi text primary key, status text, at text, detail text);
      create table if not exists decisions (id integer primary key, pi text, sha256 text, decision text, reviewer text, note text, at text);
    ''')
    return c


def fetcher(c, school):
    """school_web on this store's own tables, starting from every refusal the school's other collectors met."""
    import school_web as W
    for sql in ('create table if not exists live (url text primary key, fetched_at text, status int, sha256 text, content_type text, raw_zlib blob, text text)',
                'create table if not exists robots (host text primary key, fetched_at text, status int, body text)',
                'create table if not exists blocked (host text primary key, at text, why text)'):
        c.execute(sql)
    c.commit()
    path = P.data('school-captures.sqlite', school)
    if Path(path).is_file():
        s = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60)
        for table, cols in (('blocked', 'host, at, why'),):
            try:
                c.executemany(f'insert or ignore into {table} values (?,?,?)', s.execute(f'select {cols} from {table}').fetchall())
            except sqlite3.Error:
                pass
        c.commit()
        s.close()
    return W


def image_format(b):
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        return 'webp'
    return next((f for m, f in MAGIC if b.startswith(m)), None)


def measure(b):
    """(format, width, height) or None. The format comes from the bytes, so ImageMagick never guesses a decoder."""
    f = image_format(b)
    if not f or len(b) > MAX_BYTES:
        return None
    r = subprocess.run(['identify', '-limit', 'memory', '512MiB', '-ping', '-format', '%w %h\n', f'{f}:-[0]'], input=b, capture_output=True, timeout=60)
    m = re.match(rb'(\d+) (\d+)', r.stdout)
    return (f, int(m.group(1)), int(m.group(2))) if m else None


def shape_problem(w, h):
    if min(w, h) < MIN_SIDE:
        return 'too_small'
    return 'not_portrait_shaped' if not 0.45 <= w / h <= 1.9 else None


def same_site(a, b):
    import school_web as W
    ha, hb = (urllib.parse.urlsplit(u).hostname or '' for u in (a, b))
    return ha == hb or W.registered_domain(ha) == W.registered_domain(hb)


def get_live(W, c, url, retry=False):
    """(bytes or None, result). Redirects are followed only inside the same site; each hop passes robots again."""
    for _ in range(4):
        host = urllib.parse.urlsplit(url).netloc
        if host in DEAD:   # did not answer earlier in this run: the next run asks again
            return None, 'http_-1'
        r = W.live(c, url, refresh=retry)
        if r is None:
            row = c.execute('select status from robots where host=?', (host,)).fetchone()
            if row and row[0] == -1:
                DEAD.add(host)
                return None, 'http_-1'
            return None, 'robots_or_host_refusal'
        st = r[0]
        if st == 200:
            raw = c.execute('select raw_zlib from live where url=?', (url,)).fetchone()[0]
            kept = None if raw else c.execute('select content from images where sha256=?', (r[1],)).fetchone()   # moved there by collect_one
            return (kept[0] if kept else unpack(raw)), 'ok'
        if not 300 <= st < 400:
            return None, f'http_{st}'
        loc = json.loads(unpack(c.execute('select raw_zlib from live where url=?', (url,)).fetchone()[0])).get('location')
        nxt = urllib.parse.urljoin(url, loc or '')
        if not loc or not same_site(url, nxt):
            return None, 'redirect_to_another_site'
        url = nxt
    return None, 'too_many_redirects'


def get_archived(W, cand):
    # a request line is ASCII: jiang_副本7.jpg goes percent-encoded; what is encoded already stays as it is
    url = f"https://web.archive.org/web/{cand['archive_ts'] or '2024'}id_/{urllib.parse.quote(cand['url'], safe=string.punctuation)}"
    _, st, _, body = W.wb.raw_get(url)
    return (body, 'ok') if st == 200 else (None, f'archive_{st}')


def opted_out(c):
    return {r[0] for r in c.execute("select pi from decisions where decision='opt_out'")}


def rejected(c, pi):
    """Images refused for this PI, and any the school uses as a stand-in for everybody (note starts with "placeholder")."""
    return {r[0] for r in c.execute("select sha256 from decisions where decision='reject' and (pi=? or note like 'placeholder%')", (pi,))}


def collect_one(c, W, pi, site, pages, others, wayback=False, retry=False):
    refs = page_refs(site)
    # the PI's two latest department listings: only an image with the full name counts there
    refs += [(x['sha256'], x['url'], LISTING[0]) for x in sorted(pi.get('listings') or [], key=lambda x: x.get('year') or 0)[-2:]
             if x.get('sha256') and x.get('url') and x['sha256'] not in {r[0] for r in refs}]
    read = [(b, url, kind, sha) for sha, url, kind in refs if (b := pages.get(sha))]
    own = (site or {}).get('url')
    if own and W is not None and not any(k not in LISTING for *_, k, _ in read):   # the recorded site was never stored: read it now
        body, _ = get_live(W, c, original(own)[0], retry)
        if body:
            read.insert(0, (body, original(own)[0], site.get('kind') or 'lab_site', hashlib.sha256(body).hexdigest()))
    detail = dict(pages_recorded=len(refs), pages_read=[dict(url=u, kind=k, sha256=s) for _, u, k, s in read], tried=[])
    if not read:
        return 'no_stored_page', detail
    keys = name_keys([pi['pi'], *(pi.get('names') or [])])
    cands = candidates(read, keys, others)
    detail['candidates'] = len(cands)
    no = rejected(c, pi['pi'])
    photo, failed, refused = try_images(c, W, pi['pi'], cands[:TRIES], no, detail, wayback, retry)
    stale = {t['url'] for t in detail['tried'] if t['result'] in ('http_404', 'http_410')}
    fresh = {}
    for page, kind in {x['page']: x['page_kind'] for x in cands if x['url'] in stale and x['page_kind'] in OWN and not photo}.items():
        # the stored page is older than its image links (EPFL signs them for a week): read the PI's own page again, once
        body, _ = get_live(W, c, original(page)[0], True)
        if body:
            fresh[page] = (body, original(page)[0], kind, hashlib.sha256(body).hexdigest())
        if len(fresh) == 2:
            break
    if fresh:
        detail['pages_read_again'] = [dict(url=u, kind=k, sha256=x) for _, u, k, x in fresh.values()]
        seen = {t['url'] for t in detail['tried']}
        new = [x for x in candidates(list(fresh.values()), keys, others) if x['url'] not in seen]
        photo, f2, r2 = try_images(c, W, pi['pi'], new[:TRIES], no, detail, wayback, retry)
        # a link the live page no longer shows is replaced by what it shows now
        failed, refused = (f2, r2) if new else (failed, refused)
    if not photo and W is not None:   # open the page that the listing or lab site links under the PI's name
        seen = {re.sub(r'^https?://|/$', '', original(u)[0]) for _, u, _, _ in read}
        links = {}
        for body, url, kind, _ in read:
            for link, ts in name_links(body, url, keys):
                inside = same_site(original(url)[0], link)
                if re.sub(r'^https?://|/$', '', link) not in seen and (inside or kind in LISTING):
                    links.setdefault(link, (ts, 'school_profile' if inside else 'pi_homepage'))
        followed = []
        for link, (ts, kind) in list(links.items())[-2:]:
            body, result = get_live(W, c, link, retry)
            if body is None and wayback and result in ('http_404', 'http_410', 'http_-1'):
                body, result = get_archived(W, dict(url=link, archive_ts=ts))
            detail.setdefault('pages_followed', []).append(dict(url=link, kind=kind, result=result, sha256=hashlib.sha256(body).hexdigest() if body else None))
            if body:
                followed.append((body, link, kind, hashlib.sha256(body).hexdigest()))
            refused |= result == 'robots_or_host_refusal'
        if followed:
            read += followed
            tried = {t['url'] for t in detail['tried']}
            new = [x for x in candidates(followed, keys, others) if x['url'] not in tried]
            photo, f2, r2 = try_images(c, W, pi['pi'], new[:TRIES], no, detail, wayback, retry)
            failed, refused = failed or f2, refused or r2
    if photo:
        detail['photo'] = photo
        return 'proposed', detail
    if not any(k not in LISTING for *_, k, _ in read):   # only a listing could be read, not the PI's own page
        if not own and not failed and not refused:
            return 'no_stored_page', detail
        failed = failed or bool(own)
    if failed or refused:   # a candidate nobody could look at is not an absence
        return ('fetch_failed' if failed else 'robots_or_host_refusal'), detail
    return 'no_photo_on_checked_pages', detail


def shared(c, sha, pi):
    return c.execute('select 1 from outcomes where pi<>? and instr(detail, ?) limit 1', (pi, f'"sha256": "{sha}", "format"')).fetchone() is not None


def try_images(c, W, pi, cands, no, detail, wayback, retry):
    """(photo or None, failed, refused): the first image that opens, looks like a portrait and was not rejected."""
    failed = refused = False
    for cand in cands:
        if W is None:
            detail['tried'].append(dict(url=cand['url'], why=cand['why'], result='offline'))
            failed = True
            continue
        body, result = get_live(W, c, cand['url'], retry)
        if body is None and wayback and result in ('http_404', 'http_410', 'http_-1'):   # gone, not refused
            body, result = get_archived(W, cand)
        m = measure(body) if body else None
        sha = hashlib.sha256(body).hexdigest() if body else None
        if body:
            result = ('not_an_image' if not m else shape_problem(*m[1:])) or ('rejected_by_review' if sha in no else 'ok')
            if result == 'ok' and cand['points'] <= 40 and shared(c, sha, pi):   # nothing names the PI and a colleague's page shows it too
                result = 'on_several_pis_pages'
        detail['tried'].append(dict(url=cand['url'], why=cand['why'], result=result))
        if result == 'ok':
            c.execute('insert or ignore into images values (?,?,?,?,?,?)', (sha, *m, len(body), body))
            if W is not None:   # one copy of the bytes is enough
                c.execute('update live set raw_zlib=null where sha256=?', (sha,))
            return dict(cand, sha256=sha, format=m[0], width=m[1], height=m[2], fetched_at=now(), licence='not_stated'), False, False
        refused |= result == 'robots_or_host_refusal'
        failed |= result not in LOOKED_AT and result != 'robots_or_host_refusal'
    return None, failed, refused


def collect(school, only=None, limit=None, offline=False, wayback=False, retry=False, again=False, gone=False):
    pis = json.loads(Path(P.data('pis.json', school)).read_text())
    keys = {p['pi']: name_keys([p['pi'], *(p.get('names') or [])]) for p in pis}
    sites, pages = websites(school), Pages(school)
    c = connect(school)
    W = None if offline else fetcher(c, school)
    out = opted_out(c)
    done = {pi for pi, st in c.execute('select pi, status from outcomes') if st in ('proposed', 'accepted', 'opted_out') or (st == 'no_photo_on_checked_pages' and not again)}
    todo = [p for p in pis if p['pi'] not in out and (p['pi'] == only if only else retry or p['pi'] not in done)][:limit]
    if gone:   # only the PIs whose image link is dead: the archive may still hold it, and its request slots are shared by every session
        lost = {pi for pi, d in c.execute("select pi, detail from outcomes where status='fetch_failed'")
                if any(t['result'] in ('http_404', 'http_410', 'http_-1') for t in json.loads(d).get('tried', []))}
        todo = [p for p in todo if p['pi'] in lost]
    for i, p in enumerate(todo, 1):
        others = {k for n, ks in keys.items() if n != p['pi'] for k in ks}
        try:
            status, detail = collect_one(c, W, p, sites.get(p['pi']), pages, others, wayback, retry)
        except Exception as e:  # noqa: BLE001  one PI's failure never stops the others
            status, detail = 'fetch_failed', dict(error=repr(e)[:300])
        c.execute('insert or replace into outcomes values (?,?,?,?)', (p['pi'], status, now(), json.dumps(detail, ensure_ascii=False)))
        c.commit()
        print(f"{i}/{len(todo)} {status:28} {p['pi']}  {(detail.get('photo') or {}).get('why', '')}", flush=True)
    c.close()


# ---- review, status, export ------------------------------------------------------------------------------------------
def current(school):
    """{pi: dict(status, at, detail, photo, decision)} for every PI of the package; a decision binds to the exact image bytes."""
    path = Path(P.data('pis.json', school))
    pis = json.loads(path.read_text()) if path.is_file() else []
    c = connect(school, write=False)
    rows, dec, out = {}, {}, set()
    if c:
        rows = {pi: (s, at, json.loads(d)) for pi, s, at, d in c.execute('select pi, status, at, detail from outcomes')}
        for pi, sha, d, who, note, at in c.execute('select pi, sha256, decision, reviewer, note, at from decisions order by id'):
            dec[pi, sha] = dict(decision=d, reviewer=who, note=note, at=at)
        out = opted_out(c)
        c.close()
    result = {}
    for p in pis:
        pi = p['pi']
        status, at, detail = rows.get(pi, ('not_collected', None, {}))
        photo = detail.get('photo')
        d = dec.get((pi, photo['sha256'])) if photo else None
        if pi in out:
            status, photo = 'opted_out', None
        elif d:
            status = DECISIONS[d['decision']]
        result[pi] = dict(status=status, at=at, detail=detail, photo=photo, decision=d)
    return result


def compute(school):
    cur = current(school)
    n = collections.Counter(r['status'] for r in cur.values())
    closed = sum(n[s] for s in CLOSED)
    return dict(school=school, stage=13, measured_at=now(), pis=len(cur), closed=closed, open=len(cur) - closed,
                photos=n['accepted'], by_status=dict(sorted(n.items())), gate='pass' if cur and closed == len(cur) else 'fail', rows=cur)


def gate_findings(school):
    r = compute(school)
    bad = [] if r['pis'] else ['pi-photos: no current PI package']
    if r['open']:
        bad.append(f"pi-photos: {r['open']:,}/{r['pis']:,} PIs have no accepted photo and no closing reason {r['by_status']}")
    return bad, dict(pi_photos={k: v for k, v in r.items() if k != 'rows'})


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.chmod(f.name, 0o644)
    os.replace(f.name, path)


def write(r):
    dest = P.school_part(r['school'], 'reports')
    atomic(dest / 'pi-photos.json', (json.dumps(r, ensure_ascii=False, indent=1) + '\n').encode())
    lines = ['# Stage 13: PI photos', '', f"Measured {r['measured_at']}; gate: {r['gate']}; {r['photos']} of {r['pis']} PIs have an accepted photo.", '',
             '| PI | Outcome | Found on |', '| --- | --- | --- |']
    lines += [f"| {pi.replace('|', '/')} | {x['status']} | {(x['photo'] or {}).get('page', '')} |" for pi, x in r['rows'].items()]
    atomic(dest / 'STAGE-13.md', ('\n'.join(lines) + '\n').encode())


def record(school, entries):
    """All or nothing. accept/reject must name the exact bytes that were reviewed."""
    cur = current(school)
    for e in entries:
        if e.get('decision') not in DECISIONS or e.get('pi') not in cur or not e.get('reviewer'):
            raise ValueError(f'needs a known pi, a decision of {tuple(DECISIONS)} and a reviewer: {e}')
        photo = cur[e['pi']]['photo']
        if e['decision'] != 'opt_out' and (not photo or photo['sha256'] != e.get('sha256')):
            raise ValueError(f"{e['pi']}: sha256 is not the current proposal")
        if e['decision'] == 'reject' and not e.get('note'):
            raise ValueError(f"{e['pi']}: a rejection needs a note")
    c = connect(school)
    with c:
        for e in entries:
            c.execute('insert into decisions (pi, sha256, decision, reviewer, note, at) values (?,?,?,?,?,?)',
                      (e['pi'], e.get('sha256'), e['decision'], e['reviewer'], e.get('note'), now()))
            if e['decision'] == 'opt_out':   # the person asked: the bytes go too
                photo = cur[e['pi']]['photo']
                shared = photo and any(x['photo'] and x['photo']['sha256'] == photo['sha256'] for n, x in cur.items() if n != e['pi'])
                if photo and not shared:
                    c.execute('delete from images where sha256=?', (photo['sha256'],))
                    if c.execute("select 1 from sqlite_master where name='live'").fetchone():
                        c.execute('delete from live where sha256=?', (photo['sha256'],))
            elif e['decision'] == 'reject':   # open again: the next collect tries the next candidate
                c.execute("update outcomes set status='rejected' where pi=?", (e['pi'],))
    c.close()


def thumbnail(content, fmt, side=320):
    r = subprocess.run(['convert', '-limit', 'memory', '512MiB', f'{fmt}:-[0]', '-auto-orient', '-thumbnail', f'{side}x{side}>',
                        '-background', 'white', '-alpha', 'remove', '-strip', '-quality', '82', 'jpeg:-'], input=content, capture_output=True, timeout=60)
    if r.returncode or not r.stdout:
        raise ValueError(r.stderr.decode('utf-8', 'replace')[:200])
    return r.stdout


def sheet(school, out, per=30):
    """The reviewer checks: one person's portrait (no logo, group, object), and the tie printed in sheet.json."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    c = connect(school, write=False)
    rows = [(pi, r['photo']) for pi, r in current(school).items() if r['status'] == 'proposed']
    index = []
    for start in range(0, len(rows), per):
        with tempfile.TemporaryDirectory() as tmp:
            args = []
            for i, (pi, ph) in enumerate(rows[start:start + per], start + 1):
                content = c.execute('select content from images where sha256=?', (ph['sha256'],)).fetchone()[0]
                f = Path(tmp) / f'{i:04}.jpg'
                f.write_bytes(thumbnail(content, ph['format'], 180))
                args += ['-label', f'{i} {" ".join(words(pi))[:24]}', str(f)]
                index.append(dict(n=i, pi=pi, sha256=ph['sha256'], why=ph['why'], text=ph['text'], url=ph['url'], page=ph['page'], page_kind=ph['page_kind']))
            subprocess.run(['montage', *args, '-tile', '6x', '-geometry', '180x180+6+6', str(out / f'{school}-{start // per + 1:02}.jpg')], check=True, timeout=120)
    (out / 'sheet.json').write_text(json.dumps(index, ensure_ascii=False, indent=1))
    return len(rows)


def lab_ids(school, hierarchy=None):
    """PI name -> the site's lab id: the published id when the site's hierarchy file has the lab, else the id the site would mint
    (site scripts/build-cs-hierarchy.py lab_identifier)."""
    def nfc(name):
        return unicodedata.normalize('NFC', name)
    path = Path(hierarchy) / f'{school}.json.gz' if hierarchy else None
    known = {}
    if path and path.is_file():
        known = {nfc(lab['pi']['name']): lab['id'] for lab in json.loads(gzip.decompress(path.read_bytes()))['labs']}

    def one(name):
        name = nfc(name)
        slug = re.sub('[^a-z0-9]+', '-', name.lower()).strip('-') or 'pi'
        return known.get(name) or f"{school}-pi-lab-{slug}-{hashlib.sha256(name.encode()).hexdigest()[:16]}"
    return one


def export(schools, display, out, hierarchy=None):
    """data/pi-photos/<school>.json for the site. link: only the source page. thumbnail: also a 320 px copy served by the site."""
    out, total = Path(out), 0
    for school in schools:
        labs = {}
        c, lab_id = connect(school, write=False), lab_ids(school, hierarchy)
        for pi, r in current(school).items():
            if r['status'] != 'accepted':
                continue
            ph = r['photo']
            page = original(ph['page'])[0]
            row = dict(name=pi, page=page, credit=urllib.parse.urlsplit(page).hostname)
            if display == 'thumbnail':
                content = c.execute('select content from images where sha256=?', (ph['sha256'],)).fetchone()[0]
                jpg = thumbnail(content, ph['format'])
                row['src'] = f"data/pi-photos/{hashlib.sha256(jpg).hexdigest()[:20]}.jpg"
                atomic(out / row['src'], jpg)
            labs[lab_id(pi)] = row
        atomic(out / f'data/pi-photos/{school}.json', json.dumps(dict(meta=dict(generated=now(), display=display, school=school), labs=labs),
                                                                 ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode())
        total += len(labs)
    return total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=('collect', 'sheet', 'record', 'status', 'export'))
    ap.add_argument('args', nargs='+', help='school(s); for record: school REVIEW.json')
    ap.add_argument('--pi')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--offline', action='store_true', help='select from stored pages only; fetch nothing')
    ap.add_argument('--wayback', action='store_true', help='an image gone from the live web is read from the archive (shared 6 s slot)')
    ap.add_argument('--retry', action='store_true', help='also PIs that already have an outcome, with fresh requests')
    ap.add_argument('--again', action='store_true', help='also judge again the PIs closed without a photo, from stored answers')
    ap.add_argument('--gone', action='store_true', help='with --wayback: only the PIs whose image link is dead')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--display', choices=('link', 'thumbnail'))
    ap.add_argument('--out')
    ap.add_argument('--hierarchy', help="the site's data/cs-hierarchy directory (export): published lab ids")
    a = ap.parse_args(argv)
    school = a.args[0]
    if a.action in ('sheet', 'export') and not a.out:
        ap.error('--out is required')
    if a.action == 'export' and not a.display:
        ap.error('--display is required (docs/PI-PHOTOS.md)')
    if a.action == 'collect':
        collect(school, a.pi, a.limit, a.offline, a.wayback, a.retry, a.again, a.gone)
    elif a.action == 'sheet':
        print(sheet(school, a.out), 'proposals')
        return 0
    elif a.action == 'record':
        record(school, json.loads(Path(a.args[1]).read_text()))
    elif a.action == 'export':
        print(export(a.args, a.display, a.out, a.hierarchy), 'photos')
        return 0
    if school == 'all':
        import school_config
        schools = list(school_config.keys())
    else:
        schools = [school]
    for s in schools:
        r = compute(s)
        if a.write or a.action in ('collect', 'record'):
            write(r)
        print(json.dumps({k: v for k, v in r.items() if k != 'rows'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
