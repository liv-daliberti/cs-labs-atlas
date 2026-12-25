"""Lab papers whose affiliation OpenAlex never recorded: the PI's own works (by their anchored OpenAlex author ids) whose
PI authorship lists no institution, checked against page 1 of the paper itself.

works    every 2016-2026 work of each PI's anchored or reviewed OpenAlex author ids (hierarchy/<school>/pis.json
         oaAuthorIds + reviewedOpenAlex), 25 PIs per list query, cached in hierarchy/<school>/pi-works.sqlite
pdf      for a work whose PI authorship lists no institution at all and that has an arXiv id: version 1 of its arXiv PDF
         from arXiv's public bulk copy (storage.googleapis.com/arxiv-dataset; never arxiv.org), page 1 through
         pdftotext. The first version shows where the work was done. The PDF itself is not kept: its sha256, the page-1
         text and the matched passage are. A work without an arXiv id whose PDF the school's full-text catalog already
         holds (homogenizing-science/data/fulltext/<school>/catalog.sqlite, matched by DOI or <school>_oa_<W id>) is
         read from that local copy instead (pages.arxiv is null, pages.url is 'local:<catalog id>').
rule     page 1 ties the school to the PI (the same institutional pattern as pi_hierarchy.AFF, never a bare town name):
           marker  the PI's name carries an affiliation marker ("Adams1", "Adams*") and the line with that marker names
                   the school;
           near    the school is named within 160 characters after the PI's name (author blocks "Name / Department /
                   University");
           single  the school is the only institution named in the author block (the text before the abstract).
         A school named anywhere else on the page (a co-author's affiliation, a reference) does not count. The quotes
         are the passage with the PI's name and the passage naming the school, both substrings of the page text.
-> hierarchy/<school>/pi-works.sqlite (tables works, pages), read by pi_hierarchy.py
           footnote (R8, 2026-10-29) the PI's symbol marker opens a footnote line at the foot of page 1 that names the
                   school (mathematics papers: 'Jacob Fox∗' ... '∗ Stanford University, Stanford, CA.').
usage: pi_fulltext_affiliation.py works <school> | pdf <school> [--workers 4] | retie <school>
       works <school> --snapshot-cutoff YYYY-MM-DD --source-cache PATH [--orcid ID]
       retains full API source records separately, adds only pre-cutoff records,
       preserves existing native bodies, and holds newer/undated works for review.
"""
import unicodedata
import collections
import datetime
import hashlib, json, os, re, sqlite3, subprocess, sys, tempfile, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).parent))
import atlas_paths as P  # noqa: E402  (every path in one place)
from pi_hierarchy import INST, AFF, read  # noqa: F401,E402
HERE = P.WORK
UA = 'HomogenizingScienceResearch/0.2 (academic metadata inventory)'
SELECT = 'id,doi,title,publication_year,publication_date,type,authorships,ids,primary_location,locations'


def db(school):
    c = sqlite3.connect(P.data('pi-works.sqlite', school), timeout=60)
    c.execute('create table if not exists queries (batch text primary key, done int)')
    c.execute('create table if not exists works (id text primary key, body blob)')
    c.execute('create table if not exists pages (work text primary key, arxiv text, url text, status text, pdf_sha256 text, page1 blob, school_named int, quote text, fetched_at text)')
    return c


def works_from_snapshot(school):
    """pi-works from the OpenAlex snapshot (the school's extension holds every work of our PIs' author ids, tools/oa_snapshot.py): no API credit.
    Returns the author ids it found no work for (the caller may ask the API for those only)."""
    import oa_snapshot as O
    c = db(school)
    pis = read(P.data('pis.json', school))
    ids = sorted({a.rsplit('/', 1)[-1] for p in pis for a in (p.get('oaAuthorIds') or [])[:6] + (p.get('reviewedOpenAlex') or [])})
    missing = []
    for a in ids:
        n = 0
        for w in O.works_by_author(a):
            if 2016 <= (w.get('publication_year') or 0) <= 2026:
                c.execute('insert or replace into works values (?,?)', (w['id'], zlib.compress(json.dumps(w).encode()))); n += 1
        if not n:
            missing.append(a)
    c.commit()
    print(json.dumps(dict(school=school, source='snapshot', author_ids=len(ids), without_snapshot_works=len(missing), works=c.execute('select count(*) from works').fetchone()[0])))
    return missing


def retain_author_works(native, source, records, cutoff):
    """Keep original API bodies; only dated pre-cutoff works may fill the native cache.

    Existing native records are never replaced. Newer or undated records remain
    research candidates in the separate source cache (D-0073), without admission.
    """
    limit = datetime.date.fromisoformat(cutoff)
    source.execute('create table if not exists records (id text, sha256 text, body blob, disposition text, fetched_at text, primary key(id, sha256))')
    counts = collections.Counter()
    for work in records:
        raw = json.dumps(work, sort_keys=True, ensure_ascii=False).encode()
        try:
            created = datetime.date.fromisoformat(str(work.get('created_date') or '')[:10])
        except ValueError:
            created = None
        if created is None:
            disposition = 'held_missing_creation_date'
        elif created > limit:
            disposition = 'held_post_snapshot_review'
        elif not 2016 <= int(work.get('publication_year') or 0) <= 2026:
            disposition = 'held_outside_window'
        else:
            inserted = native.execute('insert or ignore into works values (?,?)', (work['id'], zlib.compress(raw))).rowcount
            disposition = 'native_cache_added' if inserted else 'existing_native_preserved'
        source.execute('insert or ignore into records values (?,?,?,?,?)',
                       (work['id'], hashlib.sha256(raw).hexdigest(), zlib.compress(raw), disposition,
                        datetime.datetime.now(datetime.timezone.utc).isoformat()))
        counts[disposition] += 1
    native.commit()
    source.commit()
    return dict(counts)


def works_before_cutoff(school, cutoff, source_cache, orcids=()):
    """Budgeted, resumable author bibliographies with a separate post-snapshot queue."""
    import oa_api
    datetime.date.fromisoformat(cutoff)
    cache_path = Path(source_cache)
    assert cache_path.resolve() != P.data('pi-works.sqlite', school).resolve()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(cache_path)
    source.execute('create table if not exists queries (batch text primary key, cursor text, done integer)')
    native = db(school)
    pis = read(P.data('pis.json', school))
    ids = sorted({a.rsplit('/', 1)[-1] for p in pis for a in (p.get('oaAuthorIds') or [])[:6] + (p.get('reviewedOpenAlex') or [])})
    client = oa_api.Client(cap=int(os.environ.get('OPENALEX_CAP') or 400), kind='author-works-before-snapshot',
                           floor=int(os.environ.get('OPENALEX_FLOOR') or 6000))
    counts, stopped = collections.Counter(), None
    batches = ['|'.join(ids[i:i + 25]) for i in range(0, len(ids), 25)]
    query_orcids = sorted({re.sub(r'^https?://orcid.org/', '', value).rstrip('/') for value in orcids})
    assert all(re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', value) for value in query_orcids)
    batches += ['author.orcid:' + value for value in query_orcids]
    try:
        for batch in batches:
            previous = source.execute('select cursor,done from queries where batch=?', (batch,)).fetchone()
            if previous and previous[1]:
                continue
            cursor = previous[0] if previous else '*'
            while cursor:
                identity_filter = batch if batch.startswith('author.orcid:') else 'author.id:' + batch
                response, _headers = client.get('works', dict(filter=f'{identity_filter},publication_year:2016-2026',
                                                            **{'per-page': 200, 'cursor': cursor}))
                if not response or not isinstance(response.get('results'), list):
                    raise oa_api.OAError('Author query returned no result list; batch remains open')
                records = response['results']
                counts.update(retain_author_works(native, source, records, cutoff))
                cursor = (response.get('meta') or {}).get('next_cursor') if records else None
                source.execute('insert or replace into queries values (?,?,?)', (batch, cursor, int(not cursor)))
                source.commit()
                print(json.dumps(dict(school=school, captured=len(records), counts=dict(counts), completed_batch=not cursor)), flush=True)
    except (oa_api.Spent, oa_api.OAError) as error:
        stopped = oa_api.redact(str(error))
    complete = sum(bool(source.execute('select done from queries where batch=?', (batch,)).fetchone()[0])
                   for batch in batches if source.execute('select done from queries where batch=?', (batch,)).fetchone())
    print(json.dumps(dict(school=school, cutoff=cutoff, author_ids=len(ids), query_orcids=query_orcids, batches=len(batches), completed_batches=complete,
                          status='complete' if complete == len(batches) else 'partial', stopped=stopped,
                          calls=client.requests, credits=client.used, remaining=client.remaining, counts=dict(counts),
                          native_works=native.execute('select count(*) from works').fetchone()[0], source_cache=str(cache_path))), flush=True)
    native.close()
    source.close()


def works(school):
    if '--from-snapshot' in sys.argv:
        works_from_snapshot(school)
        return
    if '--snapshot-cutoff' in sys.argv:
        import argparse
        parser = argparse.ArgumentParser(description=works_before_cutoff.__doc__)
        parser.add_argument('--snapshot-cutoff', required=True)
        parser.add_argument('--source-cache', required=True)
        parser.add_argument('--orcid', action='append', default=[], help='Also retrieve source works for this exact ORCID; grants no identity binding')
        args = parser.parse_args(sys.argv[3:])
        works_before_cutoff(school, args.snapshot_cutoff, args.source_cache, args.orcid)
        return
    key = os.environ['OPENALEX_API_KEY']; floor = int(os.environ.get('OPENALEX_FLOOR') or 1500)
    c = db(school); s = requests.Session(); s.headers['User-Agent'] = UA
    pis = read(P.data('pis.json', school))
    ids = sorted({a.rsplit('/', 1)[-1] for p in pis for a in (p.get('oaAuthorIds') or [])[:6] + (p.get('reviewedOpenAlex') or [])})
    for i in range(0, len(ids), 25):
        batch = '|'.join(ids[i:i + 25])
        if c.execute('select done from queries where batch=?', (batch,)).fetchone():
            continue
        cursor = '*'
        while cursor:
            for attempt in range(5):
                try:
                    r = s.get('https://api.openalex.org/works', timeout=120, params={'api_key': key, 'filter': f'author.id:{batch},publication_year:2016-2026',
                                                                                     'per-page': 200, 'cursor': cursor, 'select': SELECT})
                    if r.status_code == 200:
                        break
                except requests.RequestException:
                    pass
                time.sleep(5 * (attempt + 1))
            else:
                print(json.dumps(dict(school=school, failed_batch=i))); return
            j = r.json()
            for w in j['results']:
                c.execute('insert or replace into works values (?,?)', (w['id'], zlib.compress(json.dumps(w).encode())))
            cursor = j['meta'].get('next_cursor') if j['results'] else None
            if int(r.headers.get('X-RateLimit-Remaining') or 10**6) < floor:
                c.commit(); print(json.dumps(dict(school=school, stopped='credit floor'))); return
            time.sleep(0.25)
        c.execute('insert into queries values (?,1)', (batch,)); c.commit()
    print(json.dumps(dict(school=school, author_ids=len(ids), works=c.execute('select count(*) from works').fetchone()[0])))


def arxiv_id(w):
    for loc in [w.get('primary_location') or {}] + list(w.get('locations') or []):
        for u in (loc.get('landing_page_url') or '', loc.get('pdf_url') or ''):
            m = re.search(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})', u or '')
            if m:
                return m.group(1)
    m = re.search(r'10\.48550/arxiv\.(\d{4}\.\d{4,5})', (w.get('doi') or '').lower())
    return m.group(1) if m else None


INSTITUTION = re.compile(r"universit|institute|college|école|ecole|eth z|inria|cnrs|max planck|laborator|research\b|\binc\b|corporation|google|microsoft|meta\b|"
                         r"facebook|amazon|ibm|nvidia|deepmind|openai|apple|adobe|intel\b|hospital|school of", re.I)


FOOTNOTE_UNIT = re.compile(r'^(?:[A-Z][\w&.\-]*,?\s+){0,8}?(?:Department|Dept|School|Institute|Laborator|Center|Centre|University|College|Group|Lab)\b')
COLLECTIVE_FOOTNOTE = re.compile(r'(?i)\b(?:all |the )?authors? (?:are|is) (?:with|associated with|affiliated with|at|from)\b')


def norm_quotes(s):
    """Curly and modifier apostrophes as the plain one ('Una-May O’Reilly' is the PI's name 'O'Reilly')."""
    return re.sub(r"[\u2018\u2019\u02bc\u2032]", "'", s)


def fold(s):
    """ASCII fold of letters ('Atamtürk', precomposed or with a combining diaeresis, -> 'Atamturk'), so name forms (which toks() reduces
    to ASCII) match accented bylines; every other character stays."""
    out = []
    for c in s:
        if unicodedata.category(c) == 'Mn':
            continue
        d = unicodedata.normalize('NFKD', c)[:1] if ord(c) > 127 else c
        out.append(d if d and d.isascii() and d.isalpha() else c)
    return ''.join(out)


def loose(word):
    """A name as a pattern that tolerates the apostrophe or hyphen toks() drops ('oreilly' also reads O'Reilly, 'jones' Jones)."""
    return r"['\-]?".join(re.escape(c) for c in word)


def tie(flat, names, aff, *, literal_names=()):
    """(how, quotes) when page 1 ties the school to the PI, else (None, []). The author block is the text before 'Abstract'; when the
    block names no school, the text after 'Abstract' is read too (2026-11-12: arXiv layouts that put the affiliations after the word:
    'Samyukta Yagati UC Berkeley ... Abstract Raluca Ada Popa UC Berkeley'), and so are footnotes at the foot of page 1: a numbered
    unit footnote ('1 Machine Learning Department, Carnegie Mellon University') and a collective one ('All authors are with the
    Department of ..., University of California, Berkeley'; 'The authors are associated with the ... Department, Stanford
    University'). A named footnote needs the complete byline name and an explicit
    'is with' statement. Optional literal_names are opaque Chinese source names;
    they require their own numbered institution in the pre-abstract header.
    The PI's own name must still stand in the author block, and the affiliation must name the school."""
    flat = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]', lambda m: unicodedata.normalize('NFKC', m.group(0)), flat)
    flat = fold(norm_quotes(flat))
    literal = _literal_indexed_tie(flat, literal_names, aff)
    if literal[0] is not None:
        return literal
    ab = re.search(r'\babstract\b', flat[:6000], re.I)
    head = flat[:ab.start()] if ab else flat[:2500]
    names = [(norm_quotes(f), norm_quotes(l)) for f, l in names]
    r = _tie_in(head, flat, head, names, aff, True)
    if r[0] is None and ab:
        r = _tie_in(flat[:ab.end() + 2500], flat, head, names, aff, False)
    if r[0] is None:
        r = _named_affiliation_footnote(flat, head, names, aff)
    return r


def _literal_indexed_tie(flat, names, aff):
    """Opaque Chinese bylines and their own numbered institution; no romanization.

    Callers must supply the actual source-bound literal names separately from
    Latin name pairs. Only the author header before the abstract is considered.
    A marker must have exactly one declared affiliation, including every marker
    printed on that author. No nearby-school or single-institution fallback.
    """
    boundary = re.search(r'\babstract\b|摘\s*要\s*[:：]', flat, re.I)
    if not boundary:
        return None, []
    head = flat[:boundary.start()]
    labels = list(re.finditer(r'(?<![0-9])([1-9][0-9]?)\s*[.．]\s*(?=[A-Za-z\u3400-\u9fff])', head))
    if not labels:
        return None, []
    groups = {}
    for i, label in enumerate(labels):
        end = labels[i + 1].start() if i + 1 < len(labels) else len(head)
        groups.setdefault(label[1], []).append(head[label.start():end].strip())
    byline = head[:labels[0].start()]
    for name in names:
        if not isinstance(name, str) or not re.fullmatch(r'[\u3400-\u9fff]{2,6}', name):
            continue
        pattern = (r'(?<![\u3400-\u9fff])' + re.escape(name) +
                   r'\s*([1-9][0-9]?(?:\s*[,，]\s*[1-9][0-9]?)*)(?!\s*[0-9A-Za-z\-–—/])')
        for match in re.finditer(pattern, byline):
            markers = re.split(r'\s*[,，]\s*', match[1])
            if len(set(markers)) != len(markers) or any(len(groups.get(m, [])) != 1 for m in markers):
                continue
            for marker in markers:
                quote = groups[marker][0]
                if len(quote) <= 500 and aff.search(quote):
                    return 'marker', [match[0], quote]
    return None, []


def _named_affiliation_footnote(flat, head, names, aff):
    """A full byline name repeated in an explicit page-one 'is with' statement.

    IEEE-style named affiliation footnotes can follow a long abstract and body.
    They need no superscript. Require the same complete name in the author
    header and statement, a unit at the statement's start, and the school as
    its first institution. Initials, biographical past roles and a coauthor's
    following sentence cannot supply a tie.
    """
    for first, last in names:
        if len(first) < 2 or len(last) < 2:
            continue
        person = r"(?<![A-Za-z'\-])" + loose(first) + r'\s+' + loose(last) + r"(?![A-Za-z'\-])"
        if not re.search(person, head, re.I):
            continue
        for match in re.finditer(person + r'\s+is\s+(?:also\s+)?with\s+', flat[len(head):], re.I):
            tail = flat[len(head) + match.end():len(head) + match.end() + 300]
            school = aff.search(tail)
            prefix = tail[:school.start()] if school else ''
            unit_prefix = re.sub(r'^(?i:the\s+)?(?i:Department|Dept\.?|School)\s+(?i:of\s+)?', '', prefix)
            if (school and FOOTNOTE_UNIT.match(re.sub(r'^(?i:the)\s+', '', tail))
                    and not INSTITUTION.search(unit_prefix)
                    and not re.search(r'[.;:]\s|@|https?://|\b(?:formerly|previously|until|before|intern|visiting|'
                                      r'supported|funded|collaborat\w*|cooperat\w*|partnership|sponsor\w*)\b', prefix, re.I)):
                return 'footnote', [flat[len(head) + match.start():len(head) + match.end() + school.end()]]
    return None, []


def _tie_in(block, flat, head, names, aff, allow_single):
    for first, last in names:
        rx = re.compile(r'(?<![A-Za-z])' + re.escape(first[0]) + (re.escape(first[1:]) if len(first) > 1 else r'\.?') +
                        r'[\w.\-]*(?:\s+[A-Z][\w.\-]*){0,2}(?:\s+\([A-Za-z.\- ]{1,20}\))?\s+' + loose(last) + r'(?:(?=[a-d](?:,[a-d])*[,\u2217*\u2020\s])|(?![a-z]))', re.I)
        for m in rx.finditer(block):
            tail = block[m.end():m.end() + 14]
            # Whitespace separates a name's marker from the following labels;
            # only commas join multiple affiliation numbers on that name.
            mk = re.match(r'\s?([∗*†‡§¶♯]+\s+[0-9]+(?:\s*,\s*[0-9]+)*[∗*†‡§¶♯]*|[0-9∗*†‡§¶♯]+(?:\s*,\s*[0-9∗*†‡§¶♯]+)*)', tail)
            if mk and not mk.group(1).strip(' ,'):
                mk = None   # only whitespace after the name: no marker
            if mk:
                for sym in [x for x in re.split(r'[,\s]+', mk.group(1)) if x]:
                    for line in re.finditer(r'(?:^|\s)' + re.escape(sym) + r'\s?([^0-9∗*†‡§¶♯]{5,160})', block[m.end() + len(mk.group(0)):]):
                        a_ = aff.search(line.group(1))
                        earlier = re.search(r'\b(?:University|College)\b', line.group(1)[:a_.start()] if a_ else '', re.I)
                        if a_ and not earlier and (allow_single or not re.search(r'(?i)equal|contribut|work (?:was )?done|intern', line.group(1)[:a_.start()])):
                            return 'marker', [block[m.start():m.end() + len(mk.group(0))], line.group(0).strip()]
                    # (R8, 2026-10-29) a symbol marker's footnote at the foot of page 1, as mathematics papers place the
                    # affiliations ('Jacob Fox∗' ... '∗ Stanford University, Stanford, CA.'): the first footnote line after
                    # the author block that starts with the symbol and a capital letter, naming the school in its first 120
                    # characters
                    if sym in '∗*†‡§¶♯':
                        fn = re.search(r'(?:^|\s)' + re.escape(sym) + r'\s?([A-Z][^∗*†‡§¶♯]{4,160})', flat[len(head):])
                        a_ = aff.search(fn.group(1)[:120]) if fn else None
                        if a_ and not re.search(r'(?i)equal|contribut|correspond|work (?:was )?done|intern', fn.group(1)[:a_.start()]):
                            return 'footnote', [block[m.start():m.end() + len(mk.group(0))], fn.group(0).strip()]
                    elif sym.isdigit():   # 2026-11-12: the same for a numbered footnote beyond the head cut, when it opens with a unit or institution
                        for fn in re.finditer(r'(?:^|\s)' + re.escape(sym) + r'\s*([A-Z][^0-9∗*†‡§¶♯]{4,160})', flat[len(head):]):
                            a_ = aff.search(fn.group(1)[:120])
                            if a_ and FOOTNOTE_UNIT.match(fn.group(1)) and not re.search(r'(?i)equal|contribut|correspond|work (?:was )?done|intern', fn.group(1)[:a_.start()]):
                                return 'footnote', [block[m.start():m.end() + len(mk.group(0))], fn.group(0).strip()]
                    if sym.isdigit():   # R-PAP-53 (2026-11-19, D-0023; ZJU OnePose++): a grid author block prints the numbered affiliation BEFORE the names that carry its marker
                        # ('Xingyi He1* 1 Zhejiang University Jiaming Sun2* Hujun Bao1 ...'): the line opens with the marker and the school, and stands ahead of the PI's name
                        for pre in re.finditer(r'(?:^|\s)' + re.escape(sym) + r'\s{0,3}([A-Z][^0-9∗*†‡§¶♯]{4,160})', block[:m.start()]):
                            a_ = aff.search(pre.group(1)[:80])
                            if a_ and a_.start() <= 40 and not re.search(r'(?i)equal|contribut|correspond|work (?:was )?done|intern', pre.group(1)[:a_.start()]):
                                return 'marker', [block[m.start():m.end() + len(mk.group(0))], pre.group(0).strip()]
                    # a collective footnote with the marker ('1 The authors are associated with the ... Department, Stanford University')
                    for cf in re.finditer(r'(?:^|\s)' + re.escape(sym) + r'\s?(?:The |All )?authors? (?:are|is) (?:with|associated with|affiliated with|at|from)\b([^{}]{0,220})', flat[len(head):], re.I):
                        if aff.search(cf.group(1)):
                            return 'footnote', [block[m.start():m.end() + len(mk.group(0))], cf.group(0).strip()]
            near = block[m.end():m.end() + 160]
            a = aff.search(near)
            if mk and any(sym.isdigit() for sym in re.split(r'[,\s]+', mk.group(1))):
                # A numbered affiliation must resolve through its own marker.
                # In a header such as "PI2 coauthor@school.edu ... 1 School
                # 2 Company", the nearby contact belongs to another author.
                # Preserve a school stated immediately after the numbered name
                # ("PI1 Department ... University"), without treating email or
                # a bare institutional domain as an inline affiliation.
                inline = block[m.end() + len(mk.group(0)):m.end() + len(mk.group(0)) + 160].lstrip()
                own = aff.search(inline)
                unit = re.match(r'(?:Department|Dept\.?|School|Institute|Laborator\w*|Center|Centre|University|College|Group|Lab)\b', inline, re.I)
                if (own and (own.start() <= 1 or unit) and own.start() < 120
                        and not re.search(r'\d|\b(?:University|College)\b', inline[:own.start()], re.I)
                        and not re.search(r'@|https?://|\.edu\b', inline[:own.end()], re.I)):
                    return 'marker', [block[m.start():m.end() + len(mk.group(0))], inline[:own.end()]]
                a = None
            if a and mk:   # the PI's own marker opens a footnote naming another institution: the school after the name is a co-author's
                for sym in [x for x in re.split(r'[,\s]+', mk.group(1)) if x and x in '∗*†‡§¶♯']:   # (UW 2026-11-23: 'Sayamindu Dasgupta∗ Benjamin Mako Hill University of Washington', ∗ = UNC)
                    fn = re.search(r'(?:^|\s)' + re.escape(sym) + r'\s?([A-Z][^∗*†‡§¶♯]{4,160})', flat[len(head):])
                    if fn and INSTITUTION.search(fn.group(1)[:120]) and not aff.search(fn.group(1)[:120]):
                        a = None
                        break
            if a and not allow_single and (a.start() > 40 or re.search(r'[.;:]\s', near[:a.start()])):
                a = None   # after 'Abstract' the affiliation must follow the name closely, in the same sentence
            if a and not re.search(r'(?<![A-Za-z])[A-Z][a-z]+\s+[A-Z][a-z]+\s*[0-9∗*†‡]', near[:a.start()]):  # no other author's name in between
                return 'near', [block[m.start():m.end() + a.end()]]
            insts = {i.group(0).lower() for i in INSTITUTION.finditer(block)}
            # An explicit author marker must resolve to its own affiliation;
            # another author's school cannot supply the single-school fallback.
            if not mk and allow_single and aff.search(block) and len(insts) <= 1:
                a2 = aff.search(block)
                return 'single', [block[m.start():m.end()], block[max(0, a2.start() - 60):a2.end() + 20]]
            if not mk:   # a footnote naming all the authors' unit, for a byline with no markers
                for cf in COLLECTIVE_FOOTNOTE.finditer(flat):
                    if aff.search(flat[cf.end():cf.end() + 220].split('{')[0]):
                        return 'footnote', [block[m.start():m.end()], flat[cf.start():cf.end() + 200].split('{')[0].strip()]
    return None, []


def local_pdfs(school):
    """{doi or catalog id: absolute path} of every downloaded PDF in the school's full-text catalog (read in rowid chunks:
    collectors write it over NFS)."""
    root = P.store(school); out = {}
    cat = sqlite3.connect(f'file:{root / "catalog.sqlite"}?mode=ro', uri=True, timeout=60)
    hi = cat.execute('select max(rowid) from works').fetchone()[0] or 0
    for lo in range(0, hi + 1, 2000):
        for i, d, fp in cat.execute("select id, doi, file_path from works where rowid >= ? and rowid < ? and status = 'downloaded' and file_path like '%.pdf'", (lo, lo + 2000)):
            out[i] = (str(root / fp), i)
            d = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', d or '', flags=re.I).lower()
            if d:
                out.setdefault(d, (str(root / fp), i))
        time.sleep(0.02)
    return out


def dblp_pages(pis):
    """{pi: (DOIs, normalized titles)} of each PI's DBLP person page in the DBLP dump extract
    (hierarchy/dblp-dump-persons.json.gz), for the PI's DBLP ids in pis.json."""
    import html as html_
    from pi_hierarchy import norm_title
    f = P.data('dblp-dump-persons.json.gz')
    if not f.exists():
        return {}
    DP = read(f)['persons']; out = {}
    for p in pis:
        dois, titles = set(), set()
        for q in p.get('dblp') or []:
            for r in (DP.get(q) or {}).get('pubs') or []:
                dois |= {d.lower() for d in r.get('dois') or []}
                t = norm_title(html_.unescape(r.get('title') or '').rstrip('.'))
                if t:
                    titles.add(t)
        out[p['pi']] = (dois, titles)
    return out


def unaffiliated_pi_authorship(w, mine):
    """The authorship of one of the school's PIs (author id in `mine`) that lists no institution and no raw affiliation string, or None.
    Every PI authorship on the byline is considered, not just the first (2026-11-13, Princeton: Odysseus W7160129578 lists Danqi Chen with an
    institution first, so Chi Jin's affiliation-less authorship was never page-1 read)."""
    return next((x for x in w.get('authorships') or [] if (x.get('author') or {}).get('id') in mine
                 and not x.get('institutions') and not x.get('raw_affiliation_strings')), None)


CROSS_KINDS = {'company', 'nonprofit', 'government', 'facility', 'other', 'archive'}   # pihier.papers.CROSS_KINDS (R-PAP-29)


def cross_affiliated_pi_authorship(w, mine, inst_url):
    """(R-PAP-29, 2026-11-18) The authorship of one of the school's PIs (author id in `mine`) credited only to companies, agencies or other non-university
    institutions while another author of the byline is credited to the school: the byline the cross-affiliation route would admit. Its page 1 is read so the
    route can be refused when page 1 credits the PI elsewhere (Tambe's AAAI-23 paper: Google Research India; the co-author is Harvard's)."""
    school_co = any(inst_url in (i.get('lineage') or [i.get('id')]) or i.get('id') == inst_url
                    for x in w.get('authorships') or [] for i in x.get('institutions') or [])
    if not school_co:
        return None
    return next((x for x in w.get('authorships') or [] if (x.get('author') or {}).get('id') in mine and x.get('institutions')
                 and {i.get('type') for i in x['institutions']} <= CROSS_KINDS), None)


def sweep_pi_authorship(w, mine, inst_url):
    """(authorship, kind) of a sweep record that needs page 1, else (None, None). kind 'cross' (R-PAP-29): the PI is credited only to
    non-university institutions; kind 'unaffiliated' (2026-12-24, Cambridge stage 7): the sweep's copy lists no institution for the PI.
    The build reads the sweep copy of a work that is in the sweep and ignores the pi-works copy (pihier.identity), so a fresher pi-works
    body that does name the school never helps. And `candidates` skips such a work because its pi-works body is affiliated.
    Liò's arXiv preprints with Cambridge students stayed out of his lab for this reason."""
    a = cross_affiliated_pi_authorship(w, mine, inst_url)
    if a is not None:
        return a, 'cross'
    a = unaffiliated_pi_authorship(w, mine)
    return (a, 'unaffiliated') if a is not None else (None, None)


def candidates(school):
    """Works of the school's PIs whose PI authorship lists no institution (needs page 1): (work, arXiv id or None, name forms,
    local catalog PDF or None). Two kinds: (a) a work of one of the PI's anchored or reviewed OpenAlex author ids; (b) (R8,
    2026-10-29, owner: accuracy sample) a work on the PI's own DBLP person page (DOI or title) whose authorship at the PI's
    name, under any author id, lists no institution (Jacob Fox's JCTB 2025 paper: OpenAlex gives Fox no affiliation)."""
    c = db(school); pis = read(P.data('pis.json', school))
    mine = {a for p in pis for a in (p.get('oaAuthorIds') or [])[:6] + (p.get('reviewedOpenAlex') or [])}
    from pi_hierarchy import toks, given, Name, norm_title
    names_of, forms_of = {}, {}
    for p in pis:
        forms = sorted({(given(t[0]), t[-1]) for n in p['names'] for t in [toks(n)] if len(t) >= 2} | {(t[1], t[-1]) for n in p['names'] for t in [toks(n)] if len(t) >= 3 and len(t[0]) == 1})
        forms_of[p['pi']] = forms
        for a in (p.get('oaAuthorIds') or [])[:6] + (p.get('reviewedOpenAlex') or []):
            names_of[a] = forms
    by_doi, by_title = {}, {}
    for pi, (dois, titles) in dblp_pages(pis).items():
        for d in dois:
            by_doi.setdefault(d, []).append(pi)
        for t in titles:
            by_title.setdefault(t, []).append(pi)
    nm = {p['pi']: Name(p['names']) for p in pis}
    inst_url = 'https://openalex.org/' + INST[school]
    done = {r[0] for r in c.execute('select work from pages')}
    local = local_pdfs(school)
    out = []
    for (b,) in c.execute('select body from works'):
        w = json.loads(zlib.decompress(b))
        if w['id'] in done:
            continue
        a = unaffiliated_pi_authorship(w, mine); cross = False
        forms = names_of.get((a.get('author') or {}).get('id')) if a else None
        if a is None:
            a = None  # (b) the PI's DBLP page names the work and the PI's own authorship lists no institution
            d = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', w.get('doi') or '', flags=re.I).lower()
            for pi in dict.fromkeys(by_doi.get(d, []) + by_title.get(norm_title(w.get('title')), [])):
                a = next((x for x in w.get('authorships') or [] if not x.get('institutions') and not x.get('raw_affiliation_strings')
                          and nm[pi].match(x.get('raw_author_name') or (x.get('author') or {}).get('display_name') or '')), None)
                if a is not None:
                    forms = forms_of[pi]; break
            if a is None:
                a = cross_affiliated_pi_authorship(w, mine, inst_url); cross = a is not None
                forms = names_of.get((a.get('author') or {}).get('id')) if a else None
            if a is None:
                continue
        ax = arxiv_id(w)
        loc = None if ax else (local.get(re.sub(r'^https?://(?:dx\.)?doi\.org/', '', w.get('doi') or '', flags=re.I).lower())
                               or local.get(f"{school}_oa_{w['id'].rsplit('/', 1)[-1]}"))
        if not ax and not loc and cross:
            # (R-PAP-29, 2026-11-18) a cross-affiliated byline's page 1 from an open proceedings PDF named by OpenAlex (AAAI: Tambe's SAHELI paper)
            import dblp_recover as DR
            for lo in [w.get('primary_location') or {}] + list(w.get('locations') or []):
                u = lo.get('pdf_url') or ''
                if u and any(h in u for h in DR.OPEN_HOSTS):
                    loc = 'url:' + u; break
        if ax or loc:
            out.append((w['id'], ax, forms, loc))
    # (R-PAP-29, 2026-11-18) cross-affiliated bylines of the sweep (works pi-works does not hold: Tambe's SAHELI paper), and (2026-12-24) unaffiliated PI
    # authorships of the sweep (arXiv or local copy only): the sweep's records carry no locations,
    # so the arXiv id or open PDF comes from OpenAlex's singleton DOI lookup (free)
    seen = {r[0] for r in out}
    sweep = P.data('openalex-sweep.sqlite', school)
    if sweep.exists():
        import dblp_recover as DR
        sc = sqlite3.connect(f'file:{sweep}?mode=ro', uri=True)
        for (b,) in sc.execute('select body from pages'):
            for w in json.loads(zlib.decompress(b)):
                if w['id'] in done or w['id'] in seen:
                    continue
                a, kind = sweep_pi_authorship(w, mine, inst_url)
                if a is None:
                    continue
                forms = names_of.get((a.get('author') or {}).get('id'))
                ax = arxiv_id(w); loc = None
                doi = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', w.get('doi') or '', flags=re.I).lower()
                if kind == 'unaffiliated':
                    # no API lookup for this kind: page 1 only from the arXiv id or a local catalog copy
                    loc = None if ax else (local.get(doi) or local.get(f"{school}_oa_{w['id'].rsplit('/', 1)[-1]}"))
                elif not ax and doi:
                    try:
                        r = requests.get(f'https://api.openalex.org/works/doi:{doi}', params={'select': 'id,locations,primary_location,ids'}, headers={'User-Agent': UA}, timeout=60)
                        full = r.json() if r.status_code == 200 else {}
                    except (requests.RequestException, ValueError):
                        full = {}
                    ax = arxiv_id(dict(w, **{k: v for k, v in full.items() if k != 'id'}))
                    for lo in [] if ax else [full.get('primary_location') or {}] + list(full.get('locations') or []):
                        u = lo.get('pdf_url') or ''
                        if u and any(h in u for h in DR.OPEN_HOSTS):
                            loc = 'url:' + u; break
                if ax or loc:
                    out.append((w['id'], ax, forms, loc)); seen.add(w['id'])
    return out


def page1(school, wid, ax, aff, names, loc=None):
    if isinstance(loc, str) and loc.startswith('url:'):   # an open proceedings PDF (robots.txt, host throttle: dblp_recover.polite_get)
        import dblp_recover as DR
        url = loc[4:]; r = DR.polite_get(url)
        if r is None or r.status_code != 200 or r.content[:4] != b'%PDF':
            return (wid, None, url, 'fetch_error' if r is None else f'http_{r.status_code}', None, None, None, None)
        with tempfile.NamedTemporaryFile(suffix='.pdf', dir=os.environ.get('TMPDIR', '/tmp')) as f:
            f.write(r.content); f.flush()
            txt = subprocess.run(['pdftotext', '-l', '1', f.name, '-'], capture_output=True, text=True, timeout=120).stdout
        flat = re.sub(r'\s+', ' ', txt); how, quotes = tie(flat, names, aff)
        return (wid, None, url, 'ok' if how else ('ok_untied' if aff.search(flat) else 'ok_absent'), hashlib.sha256(r.content).hexdigest(),
                zlib.compress(txt.encode()), int(bool(how)), json.dumps(dict(how=how, quotes=quotes)) if how else None)
    if loc:  # the full-text catalog's own copy
        path, cid = loc
        try:
            data = open(path, 'rb').read()
        except OSError:
            return (wid, None, 'local:' + cid, 'local_missing', None, None, None, None)
        txt = subprocess.run(['pdftotext', '-l', '1', path, '-'], capture_output=True, text=True, timeout=120).stdout
        flat = re.sub(r'\s+', ' ', txt); how, quotes = tie(flat, names, aff)
        return (wid, None, 'local:' + cid, 'ok' if how else ('ok_untied' if aff.search(flat) else 'ok_absent'), hashlib.sha256(data).hexdigest(),
                zlib.compress(txt.encode()), int(bool(how)), json.dumps(dict(how=how, quotes=quotes)) if how else None)
    url = f'https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/{ax.split(".")[0]}/{ax}v1.pdf'
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=120)
    except requests.RequestException:
        return (wid, ax, url, 'fetch_error', None, None, None, None)
    if r.status_code != 200 or not r.content.startswith(b'%PDF'):
        return (wid, ax, url, f'http_{r.status_code}', None, None, None, None)
    with tempfile.NamedTemporaryFile(suffix='.pdf', dir=os.environ.get('TMPDIR', '/tmp')) as f:
        f.write(r.content); f.flush()
        txt = subprocess.run(['pdftotext', '-l', '1', f.name, '-'], capture_output=True, text=True, timeout=120).stdout
    flat = re.sub(r'\s+', ' ', txt); how, quotes = tie(flat, names, aff)
    return (wid, ax, url, 'ok' if how else ('ok_untied' if aff.search(flat) else 'ok_absent'), hashlib.sha256(r.content).hexdigest(),
            zlib.compress(txt.encode()), int(bool(how)), json.dumps(dict(how=how, quotes=quotes)) if how else None)


def pdf(school, workers=4):
    aff = re.compile(AFF[school], re.I); c = db(school); todo = candidates(school)
    print(json.dumps(dict(school=school, pdf_candidates=len(todo))), flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for k, row in enumerate(ex.map(lambda t: page1(school, t[0], t[1], aff, t[2], t[3]), todo)):
            c.execute('insert or replace into pages values (?,?,?,?,?,?,?,?,?)', row + (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),))
            if k % 50 == 0:
                c.commit()
    c.commit()
    n = c.execute('select count(*), sum(school_named) from pages where status="ok"').fetchone()
    print(json.dumps(dict(school=school, pages=n[0], school_named=n[1])))


def retie_work(w, flat, aff, by_sur, nm, forms_of, toks, stored=None):
    """Page-1 ties of every PI on the work's byline, one per (work, PI) (2026-11-12): {pi: {how, quotes}} for the PIs whose own name the
    page ties to the school. `stored` (the row's current quote, when it already tied one PI) seeds the result."""
    out = {}
    for a in w.get('authorships') or []:
        raw = a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or ''
        t = toks(raw)
        for pi in (by_sur.get(t[-1], set()) if len(t) >= 2 else set()):
            if pi in out or not nm[pi].match(raw):
                continue
            how, quotes = tie(flat, forms_of[pi], aff)
            if how:
                out[pi] = dict(how=how, quotes=quotes)
    return out


def retie(school):
    """Re-read the stored page-1 texts with the current tie() rule for every PI whose name is on the work's byline (no download: the text
    is in the pages table), R8, 2026-10-29. Recompute each work's current PI ties, including retraction of obsolete positives.
    The first PI's tie is the row's quote and the other PIs' ties are its `also` list, which pihier.names.tie_for_pi applies per PI.
    Original PDF hashes, page text, locators and fetch dates remain unchanged."""
    from pi_hierarchy import toks, given, Name
    c = db(school); aff = re.compile(AFF[school], re.I); pis = read(P.data('pis.json', school))
    forms_of, nm, by_sur = {}, {}, {}
    for p in pis:
        forms_of[p['pi']] = sorted({(given(t[0]), t[-1]) for n in p['names'] for t in [toks(n)] if len(t) >= 2} | {(t[1], t[-1]) for n in p['names'] for t in [toks(n)] if len(t) >= 3 and len(t[0]) == 1})
        nm[p['pi']] = Name(p['names'])
        for f, l in nm[p['pi']].forms:
            by_sur.setdefault(l, set()).add(p['pi'])
    page_rows = c.execute("select work, page1, status, quote from pages where status='ok_untied' or school_named=1").fetchall()
    metadata, missing = {}, set()
    for wid, _txt, _status, _quote in page_rows:
        body = c.execute('select body from works where id=?', (wid,)).fetchone()
        if body:
            metadata[wid] = json.loads(zlib.decompress(body[0]))
        else:
            missing.add(wid)
    if missing:
        # pdf() also reads institutional-sweep candidates that have no row in
        # the supplemental author-work table. Re-read that same local source.
        from cs_related_candidates import works as school_works
        for work in school_works(school):
            if work['id'] in missing:
                metadata[work['id']] = work
                missing.remove(work['id'])
                if not missing:
                    break
    k = k2 = retracted = refreshed = 0
    for wid, txt, status, quote in page_rows:
        if wid not in metadata or not txt:
            continue
        w = metadata[wid]; flat = re.sub(r'\s+', ' ', zlib.decompress(txt).decode('utf-8', 'replace'))
        ties = retie_work(w, flat, aff, by_sur, nm, forms_of, toks)
        if not ties:
            if status == 'ok':
                new_status = 'ok_untied' if aff.search(flat) else 'ok_absent'
                c.execute('update pages set status=?, school_named=0, quote=NULL where work=?', (new_status, wid))
                retracted += 1
            continue
        values = list(ties.values())
        q = dict(values[0], **({'also': values[1:]} if len(values) > 1 else {}))
        encoded = json.dumps(q)
        if status == 'ok_untied':
            k += 1
        elif encoded != quote:
            refreshed += 1
            try:
                before = json.loads(quote or '{}')
            except ValueError:
                before = {}
            if len(values) > 1 + len(before.get('also') or []):
                k2 += 1
        if status != 'ok' or encoded != quote:
            c.execute("update pages set status='ok', school_named=1, quote=? where work=?", (encoded, wid))
    c.commit()
    print(json.dumps(dict(school=school, retied=k, other_pi_ties_added=k2, retracted=retracted, refreshed=refreshed,
                          missing_work_metadata=len(missing))))


if __name__ == '__main__':
    cmd, school = sys.argv[1], sys.argv[2]
    {'works': lambda: works(school), 'retie': lambda: retie(school)}.get(cmd, lambda: pdf(school, int(sys.argv[4]) if len(sys.argv) > 4 else 4))()
