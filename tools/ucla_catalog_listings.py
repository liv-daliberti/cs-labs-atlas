"""UCLA Registrar General Catalog PDFs -> dated department faculty rosters (D-0109, 2026-12-02).

The department sites www.cs.ucla.edu and www.ee.ucla.edu name ClaudeBot with Disallow: /, so they are never used, live or through Wayback. The
Registrar's annual General Catalog PDFs (registrar.ucla.edu catalog archive, robots-allowed; the archive URL answers 302 to /file/<uuid> on the
same host) print each department's faculty roster: a rank heading ("Professors", "Professors Emeriti", "Lecturers"), then one "Name, PhD" entry
per person, with an endowed title in brackets that may wrap onto the next line.

  atlas run tools/ucla_catalog_listings.py fetch [year ...]   fetch each PDF once through school_web.live (robots checked, per-host delay)
  atlas run tools/ucla_catalog_listings.py build              parse the stored PDFs and rendered catalog pages and write reviewed/bulletin-listing-sources.json
  tools/js_render_capture.py ucla <js_url(dept, year)>...     (compute node) render the 2022-23 .. 2026-27 General Catalog faculty-roster pages (catalog.registrar.ucla.edu, robots
                                                              allow; the site's ?siteYear=YYYY selects the catalog edition); the rendered DOM is parsed by parse_dom

parse_text(text) -> {dept: {'quote': section text, 'entries': [entry]}}; entry = name, degree, heading, title, note, quote (a substring of the
whitespace-collapsed section text). verified_sections(key) / person_rows(key, rank_words, rank_of) are used by tools/listing_rows.py.
An edition covers the calendar year its academic year starts in (the PDF's own creation date is the observation date); it proves no appointment dates.
"""
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import atlas_paths as P
import school_web as W

KEY = 'ucla'
BASE = 'https://registrar.ucla.edu/portals/50/documents/catalog-archive/2001-2049/'
# academic edition start year -> archive file name (registrar.ucla.edu/archives/general-catalog-archive/general-catalog-2011-2020 and -2021-2030)
EDITIONS = {2016: '16-17catalog.pdf', 2017: '17-18catalog.pdf', 2018: 'ucla-catalog2018-19.pdf', 2019: 'ucla-catalog2019-20.pdf',
            2020: 'ucla-catalog2020-21.pdf', 2021: 'ucla-catalog2021-22.pdf'}
# charter department code -> heading texts of the department's catalog chapter (whitespace-collapsed, as the PDF prints them; some editions wrap them over lines)
HEADINGS = {'CS': ['COMPUTER SCIENCE'], 'ECE': ['ELECTRICAL ENGINEERING', 'ELECTRICAL AND COMPUTER ENGINEERING'], 'STAT': ['STATISTICS'], 'MATH': ['MATHEMATICS']}
DEGREE = r'(?:PhD|MD|MS|MA|MBA|JD|DPhil|ScD|DSc|DrPH|DDS|MPH|BS|BA|BSc|MFA|MSc|MSW|MAT|MEd|MLIS|MPA|MEng|EdD|LLM|PharmD|DVM|Dr\.-Ing\.|Dipl\.-Ing\.|DEng)'
RANK_HEAD = re.compile(r'^(?:(?:Acting|Visiting|Adjunct|Senior|Distinguished|Research|Continuing|Assistant|Associate)\s+)*(?:Professors?|Lecturers?)(?:\s+(?:Emeriti|Emeritus|S\.?O\.?E\.?|P?SOE|in Residence|of [A-Za-z ]+))*$')
ENTRY = re.compile(r'^(?P<name>[A-ZÀ-ÝŁ](?:[^,()]|\([A-Za-z.\' -]+\))*?(?:,\s*(?:Jr|Sr)\.)?),\s*(?P<deg>' + DEGREE + r'\b.*)$')
FURNITURE = re.compile(r'^(?:[A-Za-z ,&-]+ / \d+|\d+ / [A-Za-z ,&-]+|UCLA General Catalog.*|\d{1,4})$')
NAME_ONLY = re.compile(r"^[A-ZÀ-ÝŁ][\w.'’-]*(?: [\w.'’()-]+){1,6}$")
CHAPTER_START = re.compile(r'^(?:Henry Samueli School|College of Letters and Science)')


def heading_title(h):
    """Singular catalog title of a rank heading ('Professors Emeriti' -> 'Professor Emeritus')."""
    t = re.sub(r'Professors Emeriti', 'Professor Emeritus', h)
    return re.sub(r'(Professor|Lecturer)s\b', r'\1', t)


def _find_chapter(lines, headings):
    """Index of the first line that starts a department chapter: the heading (possibly wrapped over up to three lines), followed within 14 lines by the school line."""
    for i in range(len(lines)):
        for k in (1, 2, 3):
            joined = ' '.join(lines[i:i + k]).strip()
            if joined in headings and any(CHAPTER_START.match(x) for x in lines[i + k:i + k + 14]):
                return i, k
    return None


def roster(body, lenient=False):
    """(section text, entries, unread lines) of the lines of one department's roster (from the first rank heading), or None without a rank heading.
    lenient (HTML list items, one person per item): an item that is only a name, with no degree, is an entry too."""
    first = next((j for j, ln in enumerate(body) if RANK_HEAD.match(ln)), None)
    if first is None:
        return None
    entries, heading, cur, unread = [], None, None, []
    for ln in body[first:]:
        if not ln or ln == 'Faculty Roster' or FURNITURE.match(ln):
            continue
        if RANK_HEAD.match(ln) and (cur is None or cur['open'] == 0):
            heading, cur = ln, None
            continue
        m = ENTRY.match(ln)
        if m and (cur is None or cur['open'] <= 0):
            printed_name = name = m.group('name').strip()
            if ' ' not in name:
                name = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name)   # a PDF text run that lost its spaces ('LievenVandenberghe')
            cur = dict(name=name, quote_name=printed_name, deg=m.group('deg'), heading=heading, lines=[ln], open=ln.count('(') - ln.count(')'))
            entries.append(cur)
        elif cur is not None and (cur['open'] > 0 or ln[0].islower() or ln.startswith('(')):
            cur['lines'].append(ln)
            cur['open'] += ln.count('(') - ln.count(')')
        elif lenient and NAME_ONLY.match(ln) and (cur is None or cur['open'] <= 0):
            cur = dict(name=ln, deg='', heading=heading, lines=[ln], open=0)
            entries.append(cur)
        else:
            unread.append(ln)
    section = ' '.join(' '.join(body[first:]).split())
    res = []
    for e in entries:
        quote = ' '.join(' '.join(e['lines']).split())
        if quote not in section:
            continue
        note = re.sub(r'^' + DEGREE + r'\b[,\s]*', '', e['deg'])
        res.append(dict(name=e['name'], quote_name=e.get('quote_name', e['name']), degree=e['deg'].split(',')[0] if e['deg'] else '', heading=e['heading'], title=heading_title(e['heading'] or ''),
                        note=' '.join(note.split()), quote=quote))
    return section, res, unread


def parse_text(text):
    lines = []
    for ln in text.split('\n'):
        ln = ln.strip()
        if ln.startswith('. ') and lines:   # a text run split after an initial ('Mary P' / '. Greene, MS')
            lines[-1] += ln
        else:
            lines.append(ln)
    out = {}
    for dept, headings in HEADINGS.items():
        found = _find_chapter(lines, headings)
        if not found:
            continue
        start, k = found
        end = next((j for j in range(start + k, min(start + k + 500, len(lines))) if lines[j] in ('Scope and Objectives', 'Overview')), None)
        if end is None:
            continue
        got = roster(lines[start + k:end])
        if got is None:
            continue
        section, res, unread = got
        out[dept] = dict(quote=section, entries=res, unread=unread, heading=' '.join(lines[start:start + k]))
    return out


SITE = 'https://catalog.registrar.ucla.edu'
JS_YEARS = range(2022, 2027)
JS_SLUGS = {'CS': 'ComputerScience', 'ECE': 'ElectricalandComputerEngineering', 'STAT': 'StatisticsandDataScience', 'MATH': 'Mathematics'}


def js_url(dept, year):
    """The roster page of a catalog edition. The current edition (2026-27) is the page without siteYear (siteYear=2026 answers an empty page);
    the department was 'Statistics' in the 2022-23 edition (its StatisticsandDataScience page is a 404 there)."""
    slug = 'Statistics' if (dept, year) == ('STAT', 2022) else JS_SLUGS[dept]
    return f'{SITE}/browse/Departments/{slug}/Faculty-Roster' + ('' if year == 2026 else f'?siteYear={year}')


def parse_dom(dom):
    """(edition label, section, entries, unread) of a rendered General Catalog 'Faculty Roster' page: h2.faculty rank headings, each followed by a ul of 'Name, PhD (title)' items."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(dom, 'html.parser')
    for x in soup(['script', 'style']):
        x.decompose()
    msg = soup.select_one('#viewing-year-message')
    m = re.search(r'viewing the (\d{4}-\d\d) Catalog', msg.get_text(' ', strip=True)) if msg else None
    lines = []
    for h in soup.select('h2.faculty'):
        lines.append(' '.join(h.get_text(' ', strip=True).split()))
        ul = h.find_next_sibling('ul')
        for li in (ul.find_all('li', recursive=False) if ul else []):
            lines.append(' '.join(li.get_text(' ', strip=True).split()))
    got = roster(lines, lenient=True)
    if got is None or not m:
        return None
    return (m.group(1),) + got


def stored_dom(c, url):
    """(fetched_at, dom bytes, dom sha256) of the latest rendered page of a URL in the js_render table, hashes verified, or None."""
    row = c.execute("select fetched_at, status, dom_sha256, dom_zlib from js_render where url=? order by fetched_at desc limit 1", (url,)).fetchone()
    if not row or row[1] != 'ok':
        return None
    dom = zlib.decompress(row[3])
    if hashlib.sha256(dom).hexdigest() != row[2]:
        raise ValueError(f'js_render hash mismatch: {url}')
    return row[0], dom, row[2]


def pdf_text(raw):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(raw)
        f.flush()
        txt = subprocess.run(['pdftotext', '-raw', f.name, '-'], capture_output=True, check=True, text=True).stdout
        info = subprocess.run(['pdfinfo', f.name], capture_output=True, check=True, text=True).stdout
    created = re.search(r'^CreationDate:\s*(.+)$', info, re.M)
    return txt, (dt.datetime.strptime(' '.join(created.group(1).split()[:5]).replace('  ', ' '), '%a %b %d %H:%M:%S %Y').date().isoformat() if created else None)


def fetch_all(key=KEY, years=None):
    c = W.con(key)
    for year, name in sorted(EDITIONS.items()):
        if years and year not in years:
            continue
        url = BASE + name
        res = W.live(c, url, same_origin=True)
        rec = dict(year=year, url=url, status=res[0] if res else 'disallowed')
        row = c.execute('select content_type, raw_zlib from live where url=?', (url,)).fetchone()
        loc = json.loads(zlib.decompress(row[1])).get('location') if res and row and row[0] == 'application/json' else None
        if loc and loc.startswith('/file/'):   # same host, path allowed by robots.txt (only /core/, /profiles/, /admin/ ... are disallowed)
            target = 'https://registrar.ucla.edu' + loc
            res2 = W.live(c, target, same_origin=True)
            rec.update(target=target, target_status=res2[0] if res2 else 'disallowed')
        print(json.dumps(rec), flush=True)


def stored_pdf(c, year):
    """(archive url, target url, raw bytes) of an edition from the live table, or None."""
    url = BASE + EDITIONS[year]
    row = c.execute('select raw_zlib, content_type from live where url=?', (url,)).fetchone()
    if not row or row[1] != 'application/json':
        return None
    loc = json.loads(zlib.decompress(row[0])).get('location')
    target = 'https://registrar.ucla.edu' + loc
    r2 = c.execute('select status, raw_zlib from live where url=?', (target,)).fetchone()
    if not r2 or r2[0] != 200:
        return None
    return url, target, zlib.decompress(r2[1])


def build(key=KEY, out=None):
    c = W.con(key)
    sources = []
    for year in sorted(EDITIONS):
        got = stored_pdf(c, year)
        if not got:
            continue
        url, target, raw = got
        if not raw.startswith(b'%PDF-'):
            raise ValueError(f'{target} is not a PDF')
        text, created = pdf_text(raw)
        secs = parse_text(text)
        sources.append(dict(url=url, target_url=target, sha256=hashlib.sha256(raw).hexdigest(), academic_edition=f'{year}-{str(year + 1)[-2:]}', year=year,
                            pdf_created=created, sections={d: dict(heading=s['heading'], quote=s['quote'], entries=len(s['entries']), unread=s['unread']) for d, s in secs.items()}))
        print(json.dumps(dict(year=year, created=created, sections={d: (len(s['entries']), len(s['unread'])) for d, s in secs.items()})), flush=True)
    for year in JS_YEARS:
        for dept in JS_SLUGS:
            url = js_url(dept, year)
            got = stored_dom(c, url)
            if not got:
                print(json.dumps(dict(year=year, dept=dept, status='not rendered')), flush=True)
                continue
            fetched_at, dom, dsha = got
            parsed = parse_dom(dom)
            if not parsed or parsed[0] != f'{year}-{str(year + 1)[-2:]}':
                print(json.dumps(dict(year=year, dept=dept, status='no roster or wrong edition', edition=parsed[0] if parsed else None)), flush=True)
                continue
            edition, section, entries, unread = parsed
            sources.append(dict(kind='catalog_html', url=url, dom_sha256=dsha, fetched_at=fetched_at, academic_edition=edition, year=year,
                                sections={dept: dict(quote=section, entries=len(entries), unread=unread)}))
            print(json.dumps(dict(year=year, dept=dept, edition=edition, entries=len(entries), unread=len(unread))), flush=True)
    out = Path(out) if out else P.data('bulletin-listing-sources.json', key)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(school=key, reviewed='2026-12-03', scope='UCLA General Catalog faculty rosters (D-0109): CS, ECE, STAT, MATH; PDF editions 2016-17 .. 2021-22, rendered catalog.registrar.ucla.edu pages 2022-23 .. 2026-27', sources=sources), indent=1, ensure_ascii=False))
    print('wrote', out)


_CACHE = {}


def verified_sections(key=KEY):
    """[(dept, year, slot, 'ok', record, entries)] for every reviewed section whose quote is verbatim in the stored PDF bytes (cached per manifest)."""
    manifest = P.data('bulletin-listing-sources.json', key)
    if not manifest.exists():
        return []
    ck = (key, str(manifest), hashlib.sha256(manifest.read_bytes()).hexdigest())
    if ck in _CACHE:
        return _CACHE[ck]
    data = json.loads(manifest.read_text())
    assert data['school'] == key
    c = W.con(key)
    out, seen = [], set()
    for src in data['sources']:
        year = src['year']
        if src.get('kind') == 'catalog_html':
            (dept, rec), = src['sections'].items()
            got = stored_dom(c, src['url'])
            if not got or got[2] != src['dom_sha256'] or got[0] != src['fetched_at']:
                raise ValueError(f'UCLA catalog page source mismatch: {dept} {year}')
            parsed = parse_dom(got[1])
            if (dept, year) in seen or not parsed or parsed[0] != src['academic_edition'] or parsed[1] != rec['quote'] or len(rec['quote']) < 400:
                raise ValueError(f'UCLA catalog roster page absent or changed: {dept} {year}')
            seen.add((dept, year))
            out.append((dept, year, f'official general catalog {src["academic_edition"]}', 'ok', dict(src, dept=dept), parsed[2]))
            continue
        got = stored_pdf(c, year)
        if not got or got[0] != src['url'] or got[1] != src['target_url'] or hashlib.sha256(got[2]).hexdigest() != src['sha256']:
            raise ValueError(f'UCLA catalog source mismatch: {year}')
        text, created = pdf_text(got[2])
        if created != src['pdf_created']:
            raise ValueError(f'UCLA catalog creation date mismatch: {year}')
        flat = ''.join(text.split())   # compared without whitespace: parse_text re-joins a run split after an initial ('Mary P' / '. Greene')
        secs = parse_text(text)
        for dept, rec in src['sections'].items():
            if (dept, year) in seen:
                raise ValueError(f'duplicate UCLA catalog section: {dept} {year}')
            seen.add((dept, year))
            if len(rec['quote']) < 400 or ''.join(rec['quote'].split()) not in flat or dept not in secs or secs[dept]['quote'] != rec['quote']:
                raise ValueError(f'UCLA catalog faculty section absent or changed: {dept} {year}')
            out.append((dept, year, f'official general catalog {src["academic_edition"]}', 'ok', dict(src, dept=dept), secs[dept]['entries']))
    _CACHE[ck] = out
    return out


def person_rows(key, rank_of):
    """Person rows of the verified sections: one per catalog entry, for the edition's start year, observed on the PDF's creation date."""
    rows = []
    for dept, year, slot, _, rec, entries in verified_sections(key):
        for e in entries:
            titles = [e['heading']] + ([e['note']] if e['note'] else [])
            rank_titles = [e['title']] + ([e['note']] if e['note'] else [])
            html = rec.get('kind') == 'catalog_html'
            rows.append(dict(name=e['name'], name_listed=e['name'], quote_name=e.get('quote_name', e['name']), dept=dept, slot=slot, kind='main', year=year, half='academic_year',
                             observed=f'{year} academic year' if html else rec['pdf_created'],
                             titles=titles, dept_title=titles, rank=rank_of(rank_titles), division=None, homepage=None, capture_url=rec['url'] if html else rec['target_url'],
                             sha256=rec['dom_sha256'] if html else rec['sha256'], quote=e['heading'] + ' [...] ' + e['quote'], source_kind='official_general_catalog', identity_status='full_name_as_printed_unmerged'))
    return rows


if __name__ == '__main__':
    if sys.argv[1:2] == ['fetch']:
        fetch_all(years={int(y) for y in sys.argv[2:]} or None)
    elif sys.argv[1:2] == ['build']:
        build(out=sys.argv[3] if sys.argv[2:3] == ['--out'] else None)
    else:
        sys.exit(__doc__)
