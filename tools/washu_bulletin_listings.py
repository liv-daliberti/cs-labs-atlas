"""WashU engineering Bulletin PDFs -> dated department faculty-listing entries (WashU deep dive, 2026-11-09).

The Bulletin's "Engineering & Applied Science" PDFs (bulletin.wustl.edu/about/prior/, robots-allowed path, already cached by school_web in the
`live` table of school-captures.sqlite and reviewed by tools/washu_bulletin_review.py) print each department's faculty section: a rank heading
(12 pt bold: "Professors", "Associate Professors", "Lecturers", "Professors Emeriti"), then one bold name per person, the endowed title, the
degree line ("PhD, University") and research interests. The document prints its own date "(10/04/16)", which is the observation date of the listing.

parse_pdf(raw) -> {dept: [entry]}; entry = name, section (the rank heading), titles, degree, profile (the printed engineering.wustl.edu profile
URL), quote (the lines from the name through the degree, a substring of the whitespace-collapsed section text) and the document's printed date.
Used by tools/listing_rows.py (bulletin-listing-sources.json), never by itself.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import zlib

import atlas_paths as P

DEPARTMENTS = {'Computer Science & Engineering': 'CSE', 'Electrical & Systems Engineering': 'ESE', 'Biomedical Engineering': 'BME',
               'Mechanical Engineering & Materials Science': 'MEMS', 'Energy, Environmental & Chemical Engineering': 'EECE'}
DEGREE = re.compile(r'^(?:PhD|DSc|ScD|MD|MS|MA|MBA|MFA|JD|DPhil|DEng|PharmD|DrIng|Dr\.? ?rer\.? ?nat|BS|BA|MSc|MPH|DPT|DVM|MME|MEng|MSME)\b')
TITLE_WORDS = re.compile(r'Professor|Chair|Dean|Director|Lecturer|Practice|Fellow|Head|Provost|Vice|Scientist', re.I)
URL_PART = re.compile(r'^\(?https?://|\.aspx\)?$|^Pages/|^\(?https?:')
FURNITURE = re.compile(r'^Bulletin \d{4}-\d\d\b|\(\d\d/\d\d/\d\d\)\s*$|^\d{1,3}$|^(?:Engineering & Applied Science|McKelvey School of Engineering)\b')
PRINTED = re.compile(r'\((\d\d/\d\d/\d\d)\)')


def heading_rank(h):
    """The rank a section heading gives (census rank vocabulary), and the singular title to attach."""
    t = h.lower()
    if 'emerit' in t:
        return 'emeritus', 'Professor Emeritus'
    if t.startswith(('joint faculty', 'affiliated faculty')):
        return 'courtesy', h
    if t.startswith('adjunct'):
        return 'adjunct', h
    if t.startswith('visiting'):
        return 'visiting', h
    if t.startswith('research') or 'research ' in t:
        return 'research', 'Research ' + re.sub(r'^research\s+', '', h).rstrip('s')
    if 'lecturer' in t:
        return 'lecturer', re.sub(r's$', '', h)
    if 'practice' in t or t.startswith('teaching'):
        return 'teaching', re.sub(r'^(Professors) of', 'Professor of', h)
    if t.startswith('senior professor') or t.startswith('senior and'):
        return 'other', 'Senior Professor'
    if 'professor' in t:
        return 'ladder', re.sub(r's$', '', h)
    if t in ('chair', 'associate chair'):
        return 'chair', h
    return 'other', h


def _lines(doc, first_page, last_page=None):
    """(text, size, bold) of every line from the page of the department's bookmark on, until the next large heading after 'Faculty'."""
    on = False
    for pno in range(first_page - 1, min(first_page + 7, len(doc), last_page if last_page is not None else len(doc))):
        for b in doc[pno].get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                sp = ln['spans']
                text = ''.join(s['text'] for s in sp).strip()
                if not text:
                    continue
                size, bold = round(sp[0]['size']), bool(sp[0]['flags'] & 16)
                if not on:
                    on = text == 'Faculty' and size >= 14
                    continue
                if bold and size >= 14:
                    return
                yield text, size, bold, ''.join(s['text'] for s in sp if s['flags'] & 16).strip()


def parse_pdf(raw, *, audit=None):
    import pymupdf
    out = {}
    with pymupdf.open(stream=raw, filetype='pdf') as doc:
        pages = [p.get_text() for p in doc]
        printed = {m for p in pages for m in PRINTED.findall(p[:300])}
        if len(printed) != 1:
            raise ValueError(f'expected one printed date, found {sorted(printed)}')
        printed = dt.datetime.strptime(printed.pop(), '%m/%d/%y').date().isoformat()
        toc = doc.get_toc()
        for i, (level, name, page) in enumerate(toc):
            if name not in DEPARTMENTS:
                continue
            end = next((x[2] - 1 for x in toc[i + 1:] if x[0] <= level), len(pages))
            section = ' '.join('\n'.join(pages[page - 1:min(page + 7, end)]).split())
            entries, heading, cur = [], None, None

            def close():
                nonlocal cur
                if cur and cur['degree']:
                    entries.append(cur)
                elif cur and audit is not None:
                    audit.append(dict(dept=DEPARTMENTS[name], issue='entry_without_degree', name=cur['name']))
                cur = None
            for text, size, bold, boldtext in _lines(doc, page, end):
                if FURNITURE.search(text) and (bold or re.match(r'^\d{1,3}$', text)):
                    continue
                if bold and size >= 12:
                    close()
                    heading = text
                    continue
                if bold and cur is None:
                    cur = dict(name=boldtext, section=heading, lines=[text], titles=[], degree=None, profile=text[len(boldtext):].strip().strip('()'))
                    continue
                if bold and cur is not None and cur['degree'] is None and not cur['titles']:
                    cur['name'] += ' ' + boldtext   # a long name wrapped onto a second bold line
                    cur['lines'].append(text)
                    continue
                if bold:
                    close()
                    cur = dict(name=boldtext, section=heading, lines=[text], titles=[], degree=None, profile=text[len(boldtext):].strip().strip('()'))
                    continue
                if cur is None or cur['degree'] is not None:
                    continue
                cur['lines'].append(text)
                if URL_PART.search(text):
                    cur['profile'] += text.strip('()')
                elif DEGREE.match(text):
                    cur['degree'] = text
                elif TITLE_WORDS.search(text) or (cur['titles'] and not cur['degree'] and len(cur['titles']) < 3 and not DEGREE.match(text)):
                    cur['titles'].append(text)
            close()
            res = []
            for e in entries:
                quote = ' '.join(' '.join(e['lines']).split())
                if quote not in section:
                    if audit is not None:
                        audit.append(dict(dept=DEPARTMENTS[name], issue='entry_quote_not_in_section', name=e['name']))
                    continue
                prof = re.sub(r'\s+', '', e['profile'])
                nm = re.sub(r'\s*\(?https?://.*$', '', ' '.join(e['name'].split()))
                if nm != ' '.join(e['name'].split()):   # the URL was set in the bold run: it is the profile, not the name
                    prof = re.sub(r'\s+', '', ' '.join(e['name'].split())[len(nm):] + e['profile']).strip('()')
                nm = re.sub(r'\s*\([^()]*\)$', '', nm)   # a joint-faculty entry names its home unit in brackets: 'Kenneth F. Kelton (Physics)'
                if len(nm.split()) < 2 or re.search(r'[)/0-9:.]\w*$|^\W', nm) and not re.search(r'\b(?:[A-Z]|Jr|Sr)\.$', nm):
                    if audit is not None:
                        audit.append(dict(dept=DEPARTMENTS[name], issue='unread_name', name=nm))
                    continue   # a name broken by a wrapped profile URL ('Axelbaum.html)') is not a person
                res.append(dict(name=nm, section=e['section'], titles=[' '.join(t.split()) for t in e['titles']],
                                degree=e['degree'], profile=prof if prof.startswith('http') else '', quote=quote, printed=printed))
            out[DEPARTMENTS[name]] = res
    return out


def verified_sources(key, manifest=None, cache=None):
    """Only explicitly reviewed department counts can establish complete rosters.

    The official academic edition supplies its start year; the later PDF print
    date and actual fetch date remain separate. No capture day is inferred.
    """
    if key != 'washu':
        return []
    import pymupdf
    manifest = manifest or P.reviewed_path('bulletin-listing-sources.json', key,
                                          code=Path(__file__).resolve().parents[1])
    cache = cache or P.data('school-captures.sqlite', key)
    data = json.loads(Path(manifest).read_text())
    if data.get('school') != key:
        raise ValueError('WashU Bulletin manifest school mismatch')
    selected = [s for s in data.get('sources', []) if s.get('reviewed_department_counts')]
    if not selected:
        return []
    out, seen = [], set()
    with sqlite3.connect(Path(cache).resolve().as_uri() + '?mode=ro', uri=True) as c:
        index = c.execute('select status,sha256,raw_zlib from live where url=?',
                          ('https://bulletin.wustl.edu/about/prior/',)).fetchone()
        if not index or index[0] != 200 or not index[2]:
            raise ValueError('WashU Bulletin official archive index missing')
        index_body = zlib.decompress(index[2])
        if hashlib.sha256(index_body).hexdigest() != index[1]:
            raise ValueError('WashU Bulletin official index hash mismatch')
        for src in selected:
            url, edition = src['url'], src['academic_edition']
            if (not re.fullmatch(r'20\d{2}-\d{2}', edition)
                    or int(edition[-2:]) != (int(edition[:4]) + 1) % 100
                    or not url.startswith('https://bulletin.wustl.edu/about/prior/')
                    or f'Bulletin_{edition}_' not in url
                    or url.rsplit('/', 1)[-1].encode() not in index_body):
                raise ValueError('WashU Bulletin edition or official index link mismatch')
            saved = c.execute('select fetched_at,status,sha256,raw_zlib from live where url=?', (url,)).fetchone()
            if not saved or saved[1] != 200 or not saved[3] or saved[2] != src['sha256']:
                raise ValueError('WashU Bulletin source receipt mismatch')
            raw = zlib.decompress(saved[3])
            if not raw.startswith(b'%PDF-') or hashlib.sha256(raw).hexdigest() != saved[2]:
                raise ValueError('WashU Bulletin PDF hash mismatch')
            with pymupdf.open(stream=raw, filetype='pdf') as doc:
                flat = ' '.join(' '.join(p.get_text() for p in doc).split())
                for _, name, page in doc.get_toc():
                    if DEPARTMENTS.get(name) in src['reviewed_department_counts']:
                        if name not in ' '.join(doc[page - 1].get_text().split()):
                            raise ValueError('WashU Bulletin department heading absent at its bookmark')
            if f'Bulletin {edition}' not in flat:
                raise ValueError('WashU Bulletin academic edition absent from PDF text')
            audit = []
            parsed = parse_pdf(raw, audit=audit)
            for dept, expected in src['reviewed_department_counts'].items():
                if dept not in DEPARTMENTS.values() or type(expected) is not int or expected < 1:
                    raise ValueError('WashU Bulletin needs a known department and positive reviewed count')
                entries = parsed.get(dept, [])
                if (dept, edition) in seen:
                    raise ValueError('duplicate reviewed WashU department edition')
                seen.add((dept, edition))
                if (len(entries) != expected or len({(e['name'], e['section'], e['quote']) for e in entries}) != expected
                        or any(a['dept'] == dept for a in audit)):
                    raise ValueError(f'incomplete WashU Bulletin department: {edition} {dept}')
                for entry in entries:
                    parts = [entry['section'], entry['quote'], *entry['titles']]
                    if (entry['printed'] != src['printed_date'] or entry['name'] not in entry['quote']
                            or any(not p or p not in flat for p in parts)):
                        raise ValueError('WashU Bulletin name, role, quote or printed date mismatch')
                out.append(dict(dept=dept, year=int(edition[:4]), academic_edition=edition,
                                printed_date=src['printed_date'], fetched_at=saved[0], url=url,
                                sha256=saved[2], entries=entries))
    return out
