"""Source-checked Computer Science faculty sections in Toronto's dated calendars.

Initials and campus annotations stay as printed. No identity resolution or
appointment interval is inferred from an edition.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import zlib

import atlas_paths as P


# This one retained PDF omits the Arial Unicode map. Its CID-to-ASCII mapping
# was checked against the rendered original faculty pages 204–205. It is not
# a general text repair: another original, font, or glyph must be reviewed.
CID_SOURCE_SHA = '3ab837e15af905bfe462f786ff50e590a9b4d9aab1556ea81a631e364a7bd581'
CID_ASCII = {code - 29: chr(code) for code in range(32, 127)}
NAME = re.compile(r'^[A-Z](?:[A-Z.\-]*\.)\s*[^\W\d_]', re.UNICODE)
HEADING = re.compile(r'^(?:(?:University |Associate |Assistant )?Professors?|Senior Lecturers?|Cross Appointed|Adjunct and Status Only)\b')
_CACHE = {}


def cid_span(text, font):
    """Decode only reviewed Arial glyph IDs, within spans (never newlines)."""
    if font not in {'Arial', 'Arial,Bold'} or any(ord(ch) not in CID_ASCII for ch in text):
        raise ValueError(f'Toronto calendar has an unreviewed font or glyph: {font} '
                         f'{sorted({ord(ch) for ch in text if ord(ch) not in CID_ASCII})}')
    return ''.join(CID_ASCII[ord(ch)] for ch in text)


def page_text(page, repair=False, stop_at_intro=False):
    if not repair:
        return page.get_text()
    lines = []
    for block in page.get_text('dict')['blocks']:
        for line in block.get('lines', []):
            text = ''.join(cid_span(span['text'], span['font']) for span in line['spans'])
            lines.append(text)
            if stop_at_intro and text.strip() == 'Introduction':
                return '\n'.join(lines)
    return '\n'.join(lines)


def faculty_entries(text):
    """Consume every printed line from Faculty List through Introduction."""
    if '\nFaculty List' not in text or '\nIntroduction' not in text:
        raise ValueError('Toronto calendar faculty section boundaries are missing')
    section = text.split('\nFaculty List', 1)[1].split('\nIntroduction', 1)[0]
    section = re.sub(r'\A\s*\(As of.*?\)\s*', '', section, count=1, flags=re.S)
    entries, pending, role, current = [], [], None, None

    def close():
        nonlocal current
        if current:
            entries.append(current)
            current = None

    for raw in section.splitlines():
        line = ' '.join(raw.split())
        if not line or line.isdigit() or line == 'Computer Science':
            continue
        if HEADING.match(line):
            close()
            if pending:
                raise ValueError('Toronto calendar role has no faculty entries')
            pending = [line]
        elif NAME.match(line):
            close()
            if pending:
                role, pending = ' '.join(pending), []
            if not role:
                raise ValueError('Toronto calendar faculty name has no role heading')
            name = line.partition(',')[0]
            # Parenthesized employment annotations are not part of a name.
            name = re.split(r'\s+\(', name, maxsplit=1)[0]
            current = dict(name_listed=name, title=role, printed_entry=[line],
                           quote=f'{line} [...] {role}')
        elif pending:
            pending.append(line)
        elif current:
            current['printed_entry'].append(line)
        else:
            raise ValueError(f'Toronto calendar has an unread faculty line: {line}')
    close()
    if pending or not entries or entries[-1]['title'] != 'Adjunct and Status Only':
        raise ValueError('Toronto calendar faculty section is incomplete')
    if not {'Professors', 'Cross Appointed', 'Adjunct and Status Only'} <= {e['title'] for e in entries}:
        raise ValueError('Toronto calendar lacks required faculty categories')
    pairs = [(e['name_listed'], e['title']) for e in entries]
    if len(set(pairs)) != len(pairs):
        raise ValueError('Toronto calendar repeats a name within a role')
    return entries


def parse_pdf(raw, year):
    import pymupdf

    repair = hashlib.sha256(raw).hexdigest() == CID_SOURCE_SHA
    if repair and year != 2019:
        raise ValueError('Reviewed Toronto font repair belongs to the 2019 edition')
    with pymupdf.open(stream=raw, filetype='pdf') as doc:
        cover = ' '.join(page_text(doc[0], repair).split())
        edition = re.search(rf'\b{year}\s*[-–]\s*(?:{year + 1}|{str(year + 1)[2:]})\b', cover)
        if not edition:
            raise ValueError('Toronto calendar printed edition year mismatch')
        sections = [item for item in doc.get_toc() if item[1].strip() == 'Computer Science']
        if len(sections) != 1:
            raise ValueError('Toronto calendar must have one Computer Science bookmark')
        start = sections[0][2] - 1
        pages = []
        for i in range(start, min(start + 5, len(doc))):
            pages.append(page_text(doc[i], repair, stop_at_intro=True))
            if '\nIntroduction' in pages[-1]:
                break
        text = '\n'.join(pages)
        entries = faculty_entries(text)
        flat = ' '.join(text.split())
        for entry in entries:
            if any(part not in flat for part in entry['quote'].split(' [...] ')):
                raise ValueError('Toronto calendar quote is absent from original section')
        date = re.search(r'As of [A-Za-z]+(?: \d{1,2})?,? \d{4}', flat)
        if date and not date[0].endswith(str(year)):
            raise ValueError('Toronto calendar faculty date differs from edition year')
        return dict(entries=entries, first_page=start + 1, last_page=start + len(pages),
                    edition_quote=edition[0], date_quote=date[0] if date else edition[0],
                    text_encoding='reviewed_arial_cid_ascii' if repair else 'pdf_unicode')


def verified_sources():
    manifest = P.reviewed_path('bulletin-listing-sources.json', 'toronto', code=Path(__file__).resolve().parents[1])
    if not manifest.exists():
        return []
    db = P.data('school-captures.sqlite', 'toronto')
    stamp = (str(manifest), hashlib.sha256(manifest.read_bytes()).hexdigest(),
             tuple(p.stat().st_mtime_ns if p.exists() else None for p in [db, Path(str(db) + '-wal')]))
    if stamp in _CACHE:
        return _CACHE[stamp]
    doc = json.loads(manifest.read_text())
    if doc.get('school') != 'toronto':
        raise ValueError('Toronto calendar manifest names another school')
    out, years = [], set()
    with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as con:
        for record in doc['sources']:
            year = record['year']
            if year in years or record.get('dept') != 'CS' or record.get('source_type') != 'official_arts_science_calendar':
                raise ValueError('Toronto calendar repeats a year or names an unreviewed department')
            years.add(year)
            saved = con.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (record['url'],)).fetchone()
            if (not saved or saved[0] != 200 or saved[1] != record['sha256'] or saved[4] != record['fetched_at']
                    or 'application/pdf' not in (saved[3] or '').lower()):
                raise ValueError('Toronto calendar source metadata mismatch')
            raw = zlib.decompress(saved[2])
            if not raw.startswith(b'%PDF-') or hashlib.sha256(raw).hexdigest() != record['sha256']:
                raise ValueError('Toronto calendar original bytes mismatch')
            parsed = parse_pdf(raw, year)
            digest = hashlib.sha256(json.dumps(parsed['entries'], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
            if type(record.get('expected_entries')) is not int or len(parsed['entries']) != record['expected_entries'] or digest != record['entries_sha256']:
                raise ValueError('Toronto calendar complete faculty entry review mismatch')
            for field in ['first_page', 'last_page', 'edition_quote', 'date_quote', 'text_encoding']:
                if record.get(field) != parsed[field]:
                    raise ValueError(f'Toronto calendar reviewed {field} mismatch')
            out.append(dict(record, entries=parsed['entries']))
    _CACHE[stamp] = out
    return out
