"""CS-related faculty for a protocol school (protocol stage 2; owner rule 2026-10-22/28: computing-related faculty in any
department, computing being the object or the method of their research; administrative advisers are not PIs).

candidates  (a) every person a department with coverage "affiliated" lists with a professor rank (census rank ladder),
                whose computing work is to be decided (Michigan ECE)
            (b) every DBLP person whose dump record names the school (tools/dblp_affiliated.py: affiliation note or a URL
                on a school domain) with >= MIN_DBLP records 2016-2026 and who is not in the census
            (c) once the OpenAlex sweep is complete: tools/cs_related_candidates.py's rule on the school's sweep
                (>= 8 school works, >= 5 DBLP-indexed and >= 20% so, ...), read from
                hierarchy/<key>/cs-related-candidates-openalex.json (run it with --no-venues --stats --out that name);
                an author id whose names match a census person or an (a)/(b) candidate is not a new candidate
            -> hierarchy/<key>/cs-related-candidates.json
units       one Wayback capture per year 2016-2026 of every faculty listing URL the charter's [[affiliated_units]] name
            (`listings`), into captures/<key>.sqlite (live only where the host's charter `use` is live)
review      faculty evidence: a 2016-2026 unit capture whose text has the candidate's name followed (within 300
            characters, before the next person's name) by a professor title; the quote runs from the name through the
            title. For (a) the department listing itself is the evidence.
            computing evidence: the person's DBLP record (for (a) the one tools/dblp_ids_school.py decides; for (b) the
            record that names the school) with its 2016-2026 record count (every DBLP record is a computing venue or a CS
            preprint); >= MIN_DBLP records is computing as object or method. Learned 2026-10-29: a DBLP record without
            the school in its notes is not evidence of no computing output (Hun-Seok Kim, Nadakuditi), so (a) is decided
            negatively only when no DBLP person of the name has a 2016-2026 record.
            computing-share test (owner decision 2026-10-30, Michigan; once hierarchy/<key>/oa-author-stats.json.gz
            exists): it decides computing for pending (a) people, OpenAlex-rule (c) candidates, people without >=
            MIN_DBLP DBLP records, and the acceptances the charter's [cs_related].share_test_settles names. Any other
            DBLP-decided acceptance stands; its share result is recorded, with share_flag when the test fails. The person's
            OpenAlex author ids at the school are (1) ids carrying the person's ORCID (census, from DBLP), and (2) ids
            whose raw name has the person's family name and first spelled-out given name (nicknames allowed; 'Hyungjin
            Myra Kim' is not Hun-Seok Kim), unless the id carries another ORCID or all its works end more than one year
            before the person's first listing (a namesake: 'Joyce Wang', infectious diseases 2017-2023, is not Joyce
            Yan-Ran Wang, listed from 2026). Over these ids' school works (papers only, 2016-2026): computing when >=
            SHARE_MIN_CS are DBLP-indexed and they are >= SHARE_MIN of the works (the candidate rule's thresholds);
            not computing when the test fails on >= SHARE_MIN_N works. With fewer works the test cannot fail: the
            DBLP decision stands (>= MIN_DBLP records of the decided DBLP person: accepted), and a person with no
            decided DBLP record (pending) is too_few_school_works (new and recent faculty: nothing to place in a lab
            yet; revisit at the next sweep). When the person has no ORCID and the name-matched ids carry several, the
            ids of the ORCID with the most school works are kept (with ids that carry none).
            decision  accepted                 faculty evidence (ladder professor title) and computing evidence
                      faculty_not_computing    faculty evidence, < MIN_DBLP DBLP records naming the school
                      not_faculty_listed       reviewed source-specific exclusion (for example, an owner-decided
                                               non-faculty record in the school charter)
                      pending_source_coverage  no faculty evidence in the collected pages; absence cannot be decided
                                               until the unit directories and pagination are reviewed for completeness
                      research_or_other_rank   listed, but with a research / adjunct / emeritus / clinical title only
                      pending_openalex         (a) only: DBLP has namesakes and none names the school; decided with the
                                               OpenAlex sweep (an open coverage item until then)
                      too_few_school_works     faculty evidence, fewer than SHARE_MIN_N school works and the share
                                               test does not pass (revisit at the next sweep; not open)
                      census_alias             the DBLP person is a census person under another name form
                                               ('Satinder Singh' / 'Satinder Singh Baveja'); recorded for stage 5
            -> hierarchy/<key>/cs-related-review.json {school, rule, reviewed, provisional, decisions: [...]}
            -> census/<key>-additions.json: accepted people of other units (census format; is_pi with pi_basis
               ladder_faculty from the unit listing; added = cs_related_review_<date>)
hand        reviewed/cs-related-hand.json: faculty evidence from a person's own profile page (a unit directory that is a script shell proves nothing):
            [{name, unit, url, sha256, observed, quote, ladder}]. `cs_related_school.py profile <key> "<Name>" <unit> <url>` fetches the page (the live page where
            robots allows, else the latest Wayback capture), requires the name followed by a professor title, and appends the entry; `review` reads the file as
            faculty evidence only when the sha256 is a stored capture whose text holds the quote verbatim. Computing uses the normal share test or the
            existing minimum output of an evidenced, decided DBLP person; undecided namesake counts cannot supply that output.
non-ladder PIs: a source-checked non-ladder appointment can use an explicit
            pi-basis-evidence.json own_group, advises_phd or advises_students record marked stage2_review=true,
            with unit, role, observed and the original non-ladder appointment_rank. Its group/advising
            quote is checked against stored source bytes. Appointment evidence, computing scope,
            and candidate identity remain separate requirements. The appointment hand-review must
            carry the same appointment_rank and unit; the original rank is retained.
candidate dispositions: a hand review may carry candidate_review with source, complete ids,
            decision, why, identity_note and source-bound identity_evidence. Only negative
            rank/status decisions or excluded_scope (R-HIER-05, with separate scope_evidence)
            are supported. Exact source IDs keep homonyms separate; these reviews never admit a PI.
historical appointments: a hand review may carry historical_appointment={start,end}
            with explicit year or month bounds stated in its quote and matching a source-bound
            census override period. The biography observation date is preserved but
            supplies no current listing year. Research/teaching ranks still require the
            separate PI-basis review. Native builders use the reviewed period.
dated officer listings: a hand review may carry dated_listing with the PDF's date
            and literal date quote, physical page, active PROFESSORS/READERS heading,
            full entry name, appointment year and column-definition quote. The saved
            PDF bytes and exact URL are checked. It supplies that calendar year only;
            retrieval is retained separately and no appointment interval is inferred.
usage: cs_related_school.py candidates|units|units-check|review|profile <key> [<Name> <unit> <url>]
units-check exits 0 when units-done.json covers every unit URL of the charter (a unit added since the last `units` run, or no run, exits 1)
"""
import sqlite3
import collections, datetime, gzip, hashlib, json, re, subprocess, sys, zlib
from pathlib import Path

import atlas_paths as P  # noqa: E402
import census_overrides as CO  # noqa: E402
import school_config as S  # noqa: E402
import school_web as W  # noqa: E402
import excluded_audit as EA
import source_identity_groups as SIG  # noqa: E402
from pi_hierarchy import Name, toks, nosuffix, nick_ok  # noqa: E402
from pihier.names import EAST_ASIAN_FAMILY, full_pair, given_conflict, gwords, middle_conflict  # noqa: E402
from dblp_ids_school import identity_binds  # noqa: E402
from census_build import ORDER as CENSUS_RANK_ORDER, slug as census_slug  # noqa: E402

NONLADDER_PI_RANKS = frozenset(CENSUS_RANK_ORDER) - {'ladder', 'other'}

MIN_DBLP = 5
SHARE_MIN_CS, SHARE_MIN, SHARE_MIN_N = 5, 0.20, 8
TODAY = datetime.date.today().isoformat()
ENGLISH_MONTHS = {name: month for month, name in enumerate((
    'january', 'february', 'march', 'april', 'may', 'june',
    'july', 'august', 'september', 'october', 'november', 'december'), 1)}
ENGLISH_MONTHS.update({name[:3]: month for name, month in list(ENGLISH_MONTHS.items())})
ENGLISH_MONTHS['sept'] = 9
KPROF_T = re.compile(r'(?<![가-힣])(?:(?:명예|겸임|겸직|초빙|방문|연구|대우|강의전담|산학협력(?:중점)?)\s*(?:\([^)]*\)\s*)?)?(?:조교수|부교수|정교수|석좌교수|교수)')
K_NOT_LADDER = re.compile(r'^(?:명예|겸임|겸직|초빙|방문|연구|대우|강의전담|산학협력)')
FUTURE_APPOINTMENT = re.compile(r'\b(?:will\s+join|(?:joining|coming|starting|beginning)\s+(?:in\s+)?(?:(?:spring|summer|fall|autumn|winter)(?:\s+semester)?|(?:early\s+|late\s+)?20\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|january|february|march|april|may|june|july|august|september|october|november|december))\b|(?:부임|임용|임명|합류)\s*예정', re.I)
HANGUL_LETTER = re.compile(r'[\uac00-\ud7af]')
PROF_T = re.compile(r'\b(?:(?:Assistant|Associate|Full|Collegiate|University|Distinguished|Arthur F\. Thurnau)\s+)?Professor\b(?:\s+of\s+[A-Z][\w&,\- ]{2,80})?', re.I)
NOT_LADDER = re.compile(r'emerit|adjunct|status[- ]only|teaching[- ]stream|cross[- ]appointed|visiting|research\s+(?:assistant\s+|associate\s+)?professor|clinical|courtesy|professor\s+of\s+(?:the\s+)?practice|lecturer|post[ -]*doc', re.I)
ROLE_START = re.compile(
    r'^\s*\(?\s*(?:(?:coming|joining|starting|beginning|from|effective)\s+(?:in\s+)?)?'
    r'(?:(?P<iso>20\d{2}-\d{1,2}-\d{1,2})|(?P<us>\d{1,2}/\d{1,2}/(?:20)?\d{2})|'
    r'(?P<word>spring|summer|fall|autumn|winter|' + '|'.join(sorted(ENGLISH_MONTHS, key=len, reverse=True)) +
    r')\.?\s+(?:term\s+)?(?:(?P<day>\d{1,2}),?\s+)?(?P<word_year>(?:20)?\d{2})|'
    r'(?P<year>20\d{2}))\s*\)?(?:\s|$)', re.I)
ROLE_SUFFIX = re.compile(
    r'[\s,]*(?:\(?Emerit\w+\)?|Adjunct|Affiliate\b|\(?Status[- ]only\)?|'
    r'of\s+(?:the\s+)?Practice\b|\(cross-appointed\)|Teaching[- ]Stream|CLTA|'
    r'/\s*Post[ -]*Doctoral(?:\s*/\s*Presidential\s+Fellow)?)', re.I)
ROLE_UNIT_TAIL = re.compile(
    r'(?:\s*[,–—-]?\s*(?:EECS|ECE|Electrical|Engineering|Computer|Science|Sciences|'
    r'and|of|the|&|Robotics|Mechanical|Mathematics|Statistics|Information|Department))+'
    r'(?=\s|[,–—/(\-]|Coming\b|Joining\b|Starting\b|Beginning\b|$)', re.I)


def role_start_state(note, observed):
    """Past, future or unresolved start, using only the date precision printed.

    A season is kept at year precision: a term name never invents a start day.
    Same-year seasons therefore require a separate observed appointment source.
    """
    match = ROLE_START.match(note)
    if not match:
        return None
    obs = re.match(r'(20\d{2})(?:-?(\d{2})-?(\d{2}))?', str(observed))
    if not obs:
        return 'unresolved'
    try:
        observation = datetime.date(int(obs[1]), int(obs[2] or 1), int(obs[3] or 1))
        if match['iso'] or match['us']:
            if match['iso']:
                year, month, day = map(int, match['iso'].split('-'))
            else:
                month, day, year = map(int, match['us'].split('/'))
                year += 2000 if year < 100 else 0
            start = datetime.date(year, month, day)
            if not obs[2] and year == int(obs[1]):
                return 'unresolved'
            return 'future' if start > observation else 'past'
        year = int(match['year'] or match['word_year'])
        year += 2000 if year < 100 else 0
        if year != observation.year:
            return 'future' if year > observation.year else 'past'
        month = ENGLISH_MONTHS.get((match['word'] or '').lower())
        if month and match['day']:
            start = datetime.date(year, month, int(match['day']))
            return ('future' if start > observation else 'past') if obs[2] else 'unresolved'
        if month and obs[2] and month != observation.month:
            return 'future' if month > observation.month else 'past'
        return 'unresolved'
    except ValueError:
        return 'unresolved'


def read(p, default=None):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else default


def source_name_match(forms, raw):
    """A source's full given names cannot be contradicted by a shorter alias.

    Stage 2 compares people, rather than initial-only paper bylines. Preserve
    literal opaque names, nicknames and joined given-name spellings, but an
    alias such as M. Kim cannot make Minjun Kim the faculty member Min H. Kim.
    """
    if raw in forms:
        return True
    def full_words(value):
        words = gwords(value)
        if len(words) >= 3 and len(words[0]) == 1 and len(words[1]) > 1:
            words = [words[1], words[0], *words[2:]]   # L. Jay Guo also writes Jay L. Guo
        return words if len(words) >= 2 and len(words[0]) > 1 else []

    full = [full_words(name) for name in forms if full_words(name)]
    words = full_words(raw)
    if not words:
        return False
    def middle_full_conflict(left, right):
        return len(left) == len(right) and any(len(a) > 1 and len(b) > 1 and not nick_ok(a, b)
                                              for a, b in zip(left[1:-1], right[1:-1]))

    for other in full:
        if (len(words) >= 2 and len(other) >= 2 and words[-1] == other[-1]
                and ''.join(words[:-1]) == ''.join(other[:-1])):
            return True
        if other[-1] in EAST_ASIAN_FAMILY and len(words) != len(other):
            continue   # Chang Lee cannot supply the rank of Chang Hee Lee
        if middle_full_conflict(words, other):
            continue   # Hee and Hun are conflicting full names even though both start with H
        witnesses = [known for known in full if len(known) == len(other) and known[-1] == other[-1]
                     and nick_ok(known[0], other[0])
                     and all(nick_ok(a, b) if len(a) > 1 and len(b) > 1 else a[0] == b[0]
                             for a, b in zip(known[1:-1], other[1:-1]))]
        specificity = max((sum(len(w) > 1 for w in known[1:-1]) for known in witnesses), default=0)
        if specificity and all(middle_full_conflict(words, known) for known in witnesses
                               if sum(len(w) > 1 for w in known[1:-1]) == specificity):
            continue   # an initial-only alias cannot undo the full source name's contradiction
        name, observed = ' '.join(other), ' '.join(words)
        if (Name([name]).match(observed) and not given_conflict([name], observed, strict=True)
                and not middle_conflict([name], observed)):
            return True
    return False


def candidate_names(candidate, reviewed=None):
    """Keep provider aliases as observations, not authority for another full given name."""
    name = candidate['name']
    compatible = [a for a in candidate.get('aliases') or [] if source_name_match([name], a)]
    return list(dict.fromkeys([name, *compatible, *((reviewed or {}).get(name, {}).get('aliases') or [])]))


def clean_dblp(n):
    return re.sub(r'\s+\d{4}$', '', n)


def census_rows(doc):
    """The census rows of a census-faculty.json: {'faculty': [...]} (the stage-2 tools' layout) or a bare list (a composed first-native school such as ZJU).
    A missing file is an empty census, not a crash."""
    if isinstance(doc, dict):
        doc = doc.get('faculty')
    return [x for x in (doc or []) if isinstance(x, dict) and x.get('name')]


def source_exclusions(key):
    """Return exact DBLP PIDs excluded by reviewed, hash-checked student/alumni evidence."""
    doc = read(P.data('cs-related-source-exclusions.json', key), {}) or {}
    if not doc:
        return set()
    assert doc.get('school') == key
    from bs4 import BeautifulSoup
    out = set()
    for row in doc.get('records', []):
        assert row['source'] == 'dblp_affiliation' and row['decision'] == f'exclude_nonfaculty_{key}'
        pid = row['source_id']
        assert pid.startswith('https://dblp.org/pid/') and pid not in out
        ev = row['evidence']
        path = (P.ROOT / ev['raw_path']).resolve()
        assert path.is_relative_to(P.ROOT.resolve())
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == ev['raw_sha256']
        if ev['format'] == 'html':
            soup = BeautifulSoup(raw, 'html.parser')
            body = ' '.join(soup.stripped_strings)
        elif ev['format'] == 'pdf':
            mode = ev.get('pdf_text_mode', 'layout')
            assert mode in ('layout', 'raw')
            body = subprocess.run(['pdftotext', f'-{mode}', str(path), '-'], capture_output=True, text=True, check=True).stdout
        else:
            raise ValueError(f"unsupported source format: {ev['format']}")
        body = ' '.join(body.split())
        assert ev['quotes'] and all(q in body for q in ev['quotes'])
        if key == 'michigan':
            # A common name on an official profile does not bind it to one of
            # several DBLP PIDs. Require the official page to link a homepage
            # that the exact cached DBLP person record also carries.
            homepage = row['source_id_basis']['homepage']
            person = next(p for p in read(P.data('dblp-affiliated.json', key), {})['persons'] if p['pid'] == pid)
            assert row['name'] == clean_dblp(person['names'][0])
            norm = lambda url: url.rstrip('/')
            assert ev['format'] == 'html' and norm(homepage) in {norm(u) for u in person['urls']}
            assert norm(homepage) in {norm(a.get('href')) for a in soup.find_all('a', href=True)}
            for extra in row.get('supporting_evidence') or []:
                source_path = (P.ROOT / extra['raw_path']).resolve()
                assert source_path.is_relative_to(P.ROOT.resolve())
                source_raw = source_path.read_bytes()
                assert hashlib.sha256(source_raw).hexdigest() == extra['raw_sha256']
                if extra['format'] == 'pdf':
                    source_text = subprocess.run(['pdftotext', '-layout', str(source_path), '-'],
                                                 capture_output=True, text=True, check=True).stdout
                elif extra['format'] == 'html':
                    source_text = ' '.join(BeautifulSoup(source_raw, 'html.parser').stripped_strings)
                else:
                    raise ValueError(f"unsupported source format: {extra['format']}")
                assert extra['quotes'] and all(q in source_text for q in extra['quotes'])
        out.add(pid)
    return out


def source_excluded_openalex_ids(key, verified_pids):
    """Only explicitly reviewed author IDs bound to an excluded PID by one ORCID.

    Removing a DBLP student record must not revive that exact identity through
    OpenAlex. A shared name alone cannot suppress an OpenAlex candidate, and a
    mixed-ORCID author record cannot be excluded as one person's identity.
    """
    records = (read(P.data('cs-related-source-exclusions.json', key), {}) or {}).get('records') or []
    rows = [r for r in records if r.get('openalex_identities')]
    if not rows:
        return set()
    persons = {p['pid']: p for p in read(P.data('dblp-affiliated.json', key), {})['persons']}
    with gzip.open(P.data('oa-author-stats.json.gz', key), 'rt') as f:
        authors = json.load(f)['authors']
    out = set()
    for row in rows:
        assert row['source_id'] in verified_pids, 'OpenAlex exclusion needs a source-verified DBLP exclusion'
        person = persons[row['source_id']]
        names = Name([row['name']] + [clean_dblp(n) for n in person['names']])
        for binding in row['openalex_identities']:
            author, orcid = binding['author'], binding['orcid']
            assert re.fullmatch(r'https://openalex.org/A\d+', author), 'invalid reviewed OpenAlex author id'
            assert orcid in person.get('orcid', []), 'OpenAlex exclusion ORCID does not match its DBLP PID'
            stats = authors[author]
            assert set(stats.get('orcids') or {}) == {orcid}, 'OpenAlex exclusion needs one matching ORCID, never a mixed identity'
            assert any(names.match(n) for n in stats['raw']), 'OpenAlex exclusion name conflicts with the DBLP person'
            out.add(author)
    return out


def candidates(key):
    census = census_rows(read(P.data('census-faculty.json', key)))
    cov = {d['code']: d.get('coverage') for d in S.listing_units(S.get(key))}
    out = []
    for x in census:  # (a) ladder in an affiliated department, never ladder in a full-coverage one
        dep_rank = {((s_.get('kind') or '').split(':')[-1], s_.get('rank')) for s_ in x.get('sources') or []}
        if any(cov.get(d) == 'affiliated' and r == 'ladder' for d, r in dep_rank) and not any(cov.get(d) == 'full' and r == 'ladder' for d, r in dep_rank):
            out.append(dict(name=x['name'], aliases=x.get('aliases') or [], source='affiliated_department', departments=x.get('departments') or []))
    names = [[x['name']] + list(x.get('aliases') or []) for x in census]
    pi_names = [[x['name']] + list(x.get('aliases') or []) for x in census if x.get('is_pi')]
    census_by_name = {x['name']: x for x in census}
    identity_cfg = S.get(key).get('identity') or {}
    reviewed_ids = CO.section(key)
    # Literal source-name aliases are census facts, not provider ownership.
    # Keep records matched only by those aliases for source-specific review.
    reviewed_without_aliases = {name: {k: v for k, v in row.items() if k != 'aliases'}
                                for name, row in reviewed_ids.items()}
    excluded_pids = source_exclusions(key)
    seen_exclusions = set()
    for p in read(P.data('dblp-affiliated.json', key), {}).get('persons', []):
        if p['pid'] in excluded_pids:
            seen_exclusions.add(p['pid'])
            continue
        if p.get('n_window', 0) < MIN_DBLP or p.get('disambiguation'):
            continue
        nm = clean_dblp(p['names'][0])
        forms = candidate_names(dict(name=nm, aliases=p['names'][1:]))
        known = census_alias(census_by_name, forms, dblp=p['pid'], identity_cfg=identity_cfg, reviewed=reviewed_ids)
        literal_alias_only = known and not census_alias(census_by_name, forms, dblp=p['pid'],
                                                        identity_cfg=identity_cfg, reviewed=reviewed_without_aliases)
        if known and not literal_alias_only:
            continue
        out.append(dict(name=nm, aliases=[clean_dblp(n) for n in p['names'][1:]], source='dblp_affiliation', dblp=p['pid'], dblp_window=p['n_window'],
                        affiliations=[a['text'] for a in p['affiliations']], matched_by=p['matched_by']))
    assert seen_exclusions == excluded_pids, 'reviewed DBLP exclusion PID missing from affiliated source inventory'
    excluded_openalex = source_excluded_openalex_ids(key, excluded_pids)
    have = names + [[c['name']] + list(c.get('aliases') or []) for c in out]
    for r in read(P.data('cs-related-candidates-openalex.json', key), []):  # (c)
        if r['author'] in excluded_openalex:
            continue
        source_names = candidate_names(dict(name=r['name'], aliases=r['names']))
        known = census_alias(census_by_name, source_names, openalex=[r['author']],
                             identity_cfg=identity_cfg, reviewed=reviewed_ids)
        literal_alias_only = known and not census_alias(census_by_name, source_names, openalex=[r['author']],
                                                        identity_cfg=identity_cfg, reviewed=reviewed_without_aliases)
        if known and not literal_alias_only:
            continue
        if not literal_alias_only and identity_cfg.get('name_only') != 'propose' and any(source_name_match(forms, n) for forms in have for n in source_names):
            continue
        nm = r['name'] if ',' not in r['name'] else ' '.join(reversed([x.strip() for x in r['name'].split(',', 1)]))
        out.append(dict(name=nm, aliases=[n for n in r['names'] if n != r['name']], source='openalex_rule', openalex=[r['author']], oa_works=r['works'],
                        oa_dblp_works=r['dblp_works'], oa_cs_share=r['cs_share'], oa_years=r['years']))
        have.append(candidate_names(dict(name=nm, aliases=r['names'])))
    # (d) discovery rosters ([cs_related].discovery_units = {CODE = listing format}): a list that names people without proving their rank (KAIST GSDS: most hold their
    # primary appointment in another unit). Each name is a candidate, proven only by a ladder title on a unit page or profile at `review`; nobody is excluded for the missing title.
    import listing_formats as LF
    disc = S.field(S.get(key), 'cs_related.discovery_units', {}) or {}
    if disc:
        cdb = W.con(key)
        for u_ in S.get(key).get('affiliated_units') or []:
            fmt = disc.get(u_['code'])
            if not fmt:
                continue
            for lst in u_.get('listings') or []:
                url_ = lst if lst.startswith('http') else 'https://' + lst
                html = W.live_html(cdb, url_) or ''
                source_row = cdb.execute('SELECT sha256 FROM live WHERE url=? AND status=200', (url_,)).fetchone()
                for e_ in LF.FORMATS[fmt][0](html):
                    nm = e_['name_listed']
                    if any(source_name_match(forms, nm) for forms in names) or any(c['source'] not in ('dblp_affiliation', 'openalex_rule')
                            and source_name_match([c['name']] + list(c.get('aliases') or []), nm) for c in out):
                        continue
                    out.append(dict(name=nm, aliases=[], source='unit_roster_discovery', unit=u_['code'], source_url=url_,
                                    source_sha256=source_row[0] if source_row else None, homepage=e_.get('homepage')))
    # Preserve bibliographic discovery IDs when adding supporting role evidence.
    # A sparse faculty profile is a fallback candidate only after both routes.
    for e in read(P.data('cs-related-hand.json', key), []):
        if not e.get('ladder') or not e.get('name') or e.get('candidate_review'):
            continue
        nm = e['name']
        if any(source_name_match(forms, nm) for forms in pi_names) or any(c['source'] not in ('dblp_affiliation', 'openalex_rule')
                and source_name_match([c['name']] + list(c.get('aliases') or []), nm) for c in out):
            continue
        official = dict(name=nm, aliases=[], source='official_profile_ladder', unit=e.get('unit'),
                        source_url=e.get('url'), source_sha256=e.get('sha256'))
        if EA.source_selector(official):
            out.append(official)
    out.extend(SIG.candidate(group) for group in SIG.load(key))
    P.data_w('cs-related-candidates.json', key).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(dict(candidates=len(out), **collections.Counter(c['source'] for c in out))))


def oa_stats(key):
    p = P.data('oa-author-stats.json.gz', key)
    if not p.exists():
        return None
    st = json.load(gzip.open(p, 'rt'))['authors']
    by = collections.defaultdict(set)
    for aid, x in st.items():
        for r in x['raw']:
            t = nosuffix(toks(r))
            if t:
                by[t[-1]].add(aid)
        for o in x.get('orcids') or {}:
            by['orcid:' + o].add(aid)
    return st, by


def strict_name(form, raw):
    """Same family name and the same first spelled-out given name (nicknames allowed); initials never decide."""
    return source_name_match([form], raw) and any(len(t) > 1 for t in gwords(form)[:-1]) and any(len(t) > 1 for t in gwords(raw)[:-1])


def share_test(S_, names, orcids, first_year, author_ids=()):
    """The computing-share test (module docstring): -> dict(result, ids, n, cs, share, excluded, evidence)."""
    st, by = S_
    ids, excl = {}, []
    for a in author_ids:
        if a in st:
            ids[a] = 'candidate author id'
    for o in orcids:
        for a in by.get('orcid:' + o, ()):
            ids[a] = f'ORCID {o}'
    for fam in {nosuffix(toks(n))[-1] for n in names if len(toks(n)) >= 2}:
        for a in by.get(fam, ()):
            if a in ids:
                continue
            x = st[a]
            if not any(strict_name(f, r) for f in names for r in x['raw']):
                continue
            other = set(x.get('orcids') or {}) - set(orcids)
            if orcids and other:
                excl.append(dict(author=a, why=f'carries another ORCID ({sorted(other)[0]})', n=x['n'])); continue
            if first_year and x['years'] and max(x['years']) < first_year - 1:
                excl.append(dict(author=a, why=f'works end {max(x["years"])}, before the first listing ({first_year})', n=x['n'], raw=list(x['raw'])[:2])); continue
            ids[a] = 'full name: ' + next(r for r in x['raw'] if any(strict_name(f, r) for f in names))
    groups = collections.Counter()
    for a in ids:
        for o in st[a].get('orcids') or {}:
            groups[o] += st[a]['n']
    if not orcids and len(groups) > 1:  # namesakes: keep the ORCID with the most school works (and ids without one)
        keep = groups.most_common(1)[0][0]
        for a in [a for a in ids if (st[a].get('orcids') or {}) and keep not in st[a]['orcids']]:
            excl.append(dict(author=a, why=f'namesake: ORCID {sorted(st[a]["orcids"])[0]}, not the busiest ORCID {keep}', n=st[a]['n'])); del ids[a]
    orcs = collections.Counter(o for a in ids for o in st[a].get('orcids') or {})
    n = sum(st[a]['n'] for a in ids); cs = sum(st[a]['cs'] for a in ids)
    share = cs / n if n else 0.0
    res = 'computing' if cs >= SHARE_MIN_CS and share >= SHARE_MIN else ('not_computing' if n >= SHARE_MIN_N else 'too_few_school_works')
    ev = [dict(author=a, basis=ids[a], works=st[a]['n'], dblp_indexed=st[a]['cs'], years=[st[a]['years'][0], st[a]['years'][-1]] if st[a]['years'] else [],
               names=list(st[a]['raw'])[:3], orcids=sorted(st[a].get('orcids') or {}), venues=list(st[a]['venues'])[:3],
               dblp_examples=st[a].get('dblp_examples', [])[:2], other_examples=st[a].get('other_examples', [])[:2]) for a in sorted(ids, key=lambda a: -st[a]['n'])]
    return dict(result=res, ids=sorted(ids), school_works=n, dblp_indexed=cs, share=round(share, 3), thresholds=dict(dblp_indexed=SHARE_MIN_CS, share=SHARE_MIN, min_works_for_negative=SHARE_MIN_N),
                namesake_orcids=len(orcs) > 1, excluded=excl[:5], authors=ev[:6], source='hierarchy/<key>/oa-author-stats.json.gz (OpenAlex sweep 2026-10-29, papers only)')  # route-ok: a label


PRIORITY_YEARS = ('2026', '2020')   # the current year and 2020 of every unit come first: a faculty list of either year evidences most people (owner decision 2026-11-25)


def unit_fetch_order(plan, first_years=PRIORITY_YEARS):
    """plan: [(unit code, listing url, cdx row)] -> the same triples, the rows of `first_years` first (every unit), then the rest, each group in plan order.
    Only the order changes: every unit and year is still fetched, so recall and `units-done.json` are as before."""
    return [t for t in plan if t[2]['timestamp'][:4] in first_years] + [t for t in plan if t[2]['timestamp'][:4] not in first_years]


def shell_capture(text):
    """A unit capture that proves nothing: under 500 characters, or naming fewer than 3 professors. A faculty directory names its
    professors; a capture that does not is a script shell or a nav page. Chinese directories title them 教授 (副教授 included):
    WHU 2026-11-25, every unit's real directory (CYBER ~199 names, 7 教授) was counted a shell because only 'Professor' was counted.
    KAIST's Korean directories title them 교수 (조교수, 부교수 included; KAIST 2026-11-25). CJK text is dense, so 500 characters already hold a page of names."""
    tx = text or ''
    return len(tx) < 500 or tx.count('Professor') + tx.count('教授') + tx.count('교수') < 3


def unit_host_use(key, url):
    """Apply the source host's charter policy to live and archived unit pages."""
    from urllib.parse import urlsplit
    original = re.sub(r'^https?://web\.archive\.org/web/\d+[a-z_]*/', '', url or '')
    return S.host_use(key, urlsplit(original if '://' in original else 'https://' + original).hostname or '')


def latest_in_years(rows, years):
    """The newest CDX row whose year is in `years` ([census] unit_latest_years, e.g. [2024, 2025, 2026]) or None: the Wayback stand-in for a live listing page when the host takes no live
    requests (the D-0147 'live page' slot of a wayback-only host, owner round 4 2026-12-17). Rows with equal timestamps keep the first."""
    if not years:
        return None
    ok = [r for r in rows if int(r['timestamp'][:4]) in set(years)]
    return max(ok, key=lambda r: r['timestamp']) if ok else None


def units(key):
    cfg = S.get(key); c = W.con(key)
    n = collections.Counter(); per_unit = {}
    plan = []
    for u in cfg.get('affiliated_units') or []:
        for url in u.get('listings') or []:
            policy = unit_host_use(key, url)
            if policy == 'none':
                n['barred_listing'] += 1
                continue
            if policy == 'live':   # the current listing of a live host is a dated capture of its year: no Wayback needed
                lurl = url if url.startswith('http') else 'https://' + url
                res = W.live(c, lurl)
                n['live'] += 1
                if res and res[0] == 200:  # a paged directory live: follow its pages / A-Z letters too (robots and the per-host delay apply in W.live)
                    import listing_formats as LF
                    lh = W.live_html(c, lurl) or ''
                    for _, lu in (LF.page_links(lh, lurl) or LF.letter_links(lh, lurl)).items() if LF.is_paged(lh) else []:
                        if unit_host_use(key, lu) == 'live' and W.live(c, lu):
                            n['live_pages'] += 1
            if PAGER_CHILD.search(url):  # a pager child (/page/N/, ?page=N) is followed from its first page's capture by unit_pages_of, never queried on its own
                continue
            sampled = (cfg.get('census') or {}).get('unit_wayback_years')   # owner-sampled years (Northeastern D-0066); None = every year
            cdx_ = W.cdx_rows(c, re.sub(r'^https?://', '', url), collapse='timestamp:4')
            latest_ = latest_in_years(cdx_, (cfg.get('census') or {}).get('unit_latest_years'))
            for r in cdx_:
                if unit_host_use(key, r['original']) == 'none':
                    n['barred_archive_target'] += 1
                    continue
                if sampled and int(r['timestamp'][:4]) not in sampled and r is not latest_:
                    continue
                plan.append((u['code'], url, r))
    for code, url, r in unit_fetch_order(plan):
        cap, st, sha, b = W.capture(c, r['timestamp'], r['original'], url, code)
        n[f'wayback_{st}'] += 1
        print(json.dumps(dict(unit=code, ts=r['timestamp'], status=st, blocks=len(b), shell=len(b) < 5)), flush=True)
        if st == 200:
            n['paged_pages'] += unit_pages_of(c, cap, r, code, url, key=key)
    for u in cfg.get('affiliated_units') or []:
        captures = [(ts, tx) for ts, tx, page, cap in c.execute(
            "select wayback_timestamp, text, page_url, capture_url from captures where department=? and http_status=200", (u['code'],))
                    if unit_host_use(key, page) != 'none' and unit_host_use(key, cap) != 'none']
        shells = sorted({ts[:4] for ts, tx in captures
                         if shell_capture(tx)})
        n['unit_years_without_blocks'] += len(shells)
        per_unit[u['code']] = dict(listings=list(u.get('listings') or []), captures=len(captures), shell_years=shells)
        if shells:  # R5 (Georgia Tech friction 18): a capture with almost no text is a script shell and proves nothing, say so
            print(json.dumps(dict(unit=u['code'], shell_years=shells, warning='captures of these years hold < 500 characters or name fewer than 3 professors (script shells or nav pages): they prove nothing')), flush=True)
    P.data_w('units-done.json', key).write_text(json.dumps(dict(school=key, built_at=datetime.datetime.now().isoformat(timespec='seconds'), units=per_unit), indent=1))
    print(json.dumps(dict(n)))


def units_current(key):
    """True when units-done.json exists and names every listing URL of every charter unit (R6: the review must not read a half-run or stale unit capture set)."""
    done = read(P.data('units-done.json', key), None)
    if not done:
        return False
    want = {u['code']: sorted(u.get('listings') or []) for u in S.get(key).get('affiliated_units') or []}
    return all(code in done['units'] and sorted(done['units'][code]['listings']) == ls for code, ls in want.items())


_PAGE_CDX = {}   # (store, page url) -> the page's captures, 2016-2026, one per day: one CDX query per page URL for the whole run


def page_cdx_all_years(c, want):
    """One CDX query per page URL across 2016-2026 (collapse=timestamp:8, the first capture of each day) instead of one uncollapsed query per page URL per year. unit_pages_of
    picks, among the rows of the listing capture's calendar year, the day nearest the listing capture; the first capture of a day is the one the per-year query listed first,
    so the choice is the same (tests/test_unit_pages_of_all_years.py). Measured on KAIST: 64 of its first 80 Wayback operations were per-year pager queries."""
    key = (id(c), want)
    if key not in _PAGE_CDX:
        _PAGE_CDX[key] = W.cdx_rows(c, want, frm='2016', to='2026', collapse='timestamp:8')
    return _PAGE_CDX[key]


def unit_pages_of(c, cap, r, code, url, *, key=None):
    """The other pages of a paged unit directory (`?page=N`, A-Z letter pages; Georgia Tech friction 10/18): each page's capture nearest in time within
    the same calendar year, stored under the unit's code so unit_pages() reads it like the first page. -> pages captured."""
    import listing_formats as LF
    if key is not None and any(unit_host_use(key, u) == 'none' for u in (url, r['original'])):
        return 0
    h = W.raw_html(c, cap)
    if not LF.is_paged(h):
        return 0
    links = LF.page_links(h, r['original']) or LF.letter_links(h, r['original'])
    got, ts0 = 0, r['timestamp']
    for _, u in links.items():
        if key is not None and unit_host_use(key, u) == 'none':
            continue
        want = re.sub(r'^https?://', '', u)
        rows = [x for x in page_cdx_all_years(c, want) if x['timestamp'].startswith(ts0[:4])
                and (key is None or unit_host_use(key, x['original']) != 'none')]
        if not rows:
            continue
        x = min(rows, key=lambda z: abs(int(z['timestamp'][:8]) - int(ts0[:8])))
        W.capture(c, x['timestamp'], x['original'], url, code)
        got += 1
    return got


PAGER_CHILD = re.compile(r'/page/\d+/?$|[?&]page=\d+(?:&|$)')


def wp_json_people_text(raw):
    """The verification text of a WordPress REST people list (ECE): each record's rendered title ('Yang, Yibin<br> Assistant
    Professor') as one line, markup removed, whitespace collapsed; '' when the body is not that JSON."""
    import html as _h
    try:
        recs = json.loads(raw)
        def mark(r):  # the record's own category classes: an emeritus or cross-appointed person is not a home-unit ladder member
            cl = r.get('class_list') or []
            return (' Emeritus' if 'category-emeritus' in cl else '') + (' (cross-appointed)' if 'category-cross-appointed' in cl else '')
        return ' '.join(' '.join(_h.unescape(re.sub(r'<[^>]+>', ' ', (r.get('title') or {}).get('rendered', ''))).split()) + mark(r) + ' Profile' for r in recs)
    except (ValueError, AttributeError, TypeError):
        return ''


def LF_ntu_text(html):
    import listing_formats as LF
    return LF.ntu_unit_text(html)


class DirectoryEntryText(str):
    """Literal card text with the spans of source-owned name headings."""

    def __new__(cls, value, owner_spans):
        result = super().__new__(cls, value)
        result.owner_spans = owner_spans
        return result


def directory_entry_text(html, url, flat):
    """Keep known directory cards apart without changing their source text.

    The separator only terminates a person's evidence window. Every retained
    card text must also occur literally in the original page's extraction.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    cards = soup.select('.directory-list .item.person, article.profile-card, .profile-teaser, ul.faculty-list > li, ul.people-list > li, .faculty-row, .eecs_person_wrapper, .faculty-card')
    if not cards:
        return None
    rows, owner_spans, offset = [], [], 0
    for card in cards:
        text = W.flat(W.extract.blocks(str(card).encode(), 'text/html', url))
        if text and text in flat:
            if {'faculty-row', 'eecs_person_wrapper', 'faculty-card'}.intersection(card.get('class') or []):
                heading = card.select_one('.faculty-name') or card.select_one('h2, h3, h4')
                if heading:
                    owner = W.flat(W.extract.blocks(str(heading).encode(), 'text/html', url))
                    if owner and owner in text:
                        start = text.index(owner)
                        owner_spans.append((offset, offset + len(text), offset + start, offset + start + len(owner)))
            rows.append(text + ' Profile')
            offset += len(rows[-1]) + 1
    return DirectoryEntryText(' '.join(rows), owner_spans) if rows else None


# ---- TU Delft unit pages (charter opt-in [cs_related] unit_page_format = "tudelft"; 2026-12-17) -------------------------------------------------
# Delft prints the rank as a section HEADING ('Associate Professors') before the names, or on the line after the name ('Assistant Professor'), puts titles and
# baptismal initials in front of each name ('Dr. ing. J. (Jens) Kober', 'Prof. dr. R. (Robert) Babuska', 'Dr. ir. J.C.F. de Winter', 'Prof. dr. Giaccardi, E.') and
# the generic 'name ... Professor within 60 characters' matcher reads none of that. delft_rows_text() reads the page's own LINES (the stored capture text) into one
# row per person that carries a rank: '<name as used> <rank> Profile'. Every part of a row is a verbatim line of the page (`parts`); the rows are kept in `delft_rows`.
DELFT_PREFIX = re.compile(r'^(?:(?:prof|dr|ir|ing|drs|mr|dipl|msc|ph\.?d)(?:\.\s*|\s+))+', re.I)
DELFT_SUFFIX = re.compile(r'[,\s]+(?:msc|phd|ph\.d|ma|bsc|mba)\.?$', re.I)
DELFT_PARTICLES = {'van', 'von', 'de', 'der', 'den', 'het', 't', "'t", 'ter', 'ten', 'te', 'in', 'op', 'la', 'le', 'du', 'da', 'di', 'dos', 'das', 'del', 'el', 'al'}
DELFT_RANK_HEAD = re.compile(r'^(?:(?:full|associate|assistant|part[- ]?time|visiting|adjunct|extraordinary|honorary|endowed)(?:\s+and\s+|\s+))*(?:professors|hoogleraren)(?:\s+(?:emeriti|emeritus))?$', re.I)
DELFT_SUBRANK = re.compile(r'^(full|associate|assistant|visiting and part[- ]?time|part[- ]?time|visiting)$', re.I)
DELFT_NONFAC_HEAD = re.compile(r'^(?:post-?docs?(?:\s+and\s+researchers)?|researchers?(?:\s+and\s+post-?docs?)?|phd(?:\s+(?:candidates?|students?))?|support(?:\s+staff)?|technical(?:\s+support)?(?:\s+staff)?|'
                               r'secretar\w+|(?:academic\s+)?guests?|master\s+students|visiting\s+scientists|alumni|former\s+.*|management(?:\s+team)?|office|'
                               r'executive\s+secretary|teachers?|technicians?|students?|guest\s+(?:professors?|lecturers?))$', re.I)
DELFT_FACULTY_HEAD = re.compile(r'^(?:faculty|faculty\s+staff|academic\s+staff|staff|(?:senior\s+)?scientific\s+staff|the\s+scientists)$', re.I)   # members without a printed rank: the heading ends the previous rank block
DELFT_LECTURER_HEAD = re.compile(r'^lecturers$', re.I)   # singular 'Assistant Professor' / 'Lecturer' is a person's printed rank, never a heading
DELFT_EMERITUS_HEAD = re.compile(r'^emerit\w+$', re.I)
DELFT_PRINTED_RANK = re.compile(r'^(?:position:\s*)?(?:(?:part[- ]?time|parttime|visiting|adjunct|associate|assistant|asistant|full|affiliated|honorary|emeritus|extraordinary)\s+)*professor\b(?!\s+(?:emerit))', re.I)
DELFT_PRINTED_EMERITUS = re.compile(r'^(?:position:\s*)?(?:professor\s+emerit\w*|emerit\w+\s+professor)\b', re.I)
DELFT_PRINTED_NONFAC = re.compile(r'^(?:position:\s*)?(?:phd|ph\.d|post-?doc|researcher|guest|secretar|technician|lab\b|management|department manager|senior researcher|scientific|teacher|student|engineer|programmer|advisor|adviser|coordinator|assistant\s+lab)', re.I)
DELFT_PRINTED_LECTURER = re.compile(r'^(?:position:\s*)?(?:senior\s+|assistant\s+)?lecturer\b', re.I)
DELFT_ROLE_LINE = re.compile(r'\b(?:manager|secretary|secretaries|officer|coordinator|technician|director|advis[eo]r|controller|administrator|head|leader|assistant|analyst|developer|engineer|librarian|policy|communication)\b', re.I)
DELFT_BAD_WORDS = re.compile(r'\b(?:section|group|head|department|professor|faculty|research|chair|lab|laboratory|institute|centre|center|education|master|bachelor|staff|team|support|contact|room|position|expertise|and|of|the|for|in|'
                             r'interaction|vehicles?|systems?|robotics?|control|learning|engineering|design|energy|sciences?|mathematics|dynamics|intelligent|autonomous|technology|technical|policy|governance|'
                             r'management|analysis|simulation|networks?|data|computer|quantum|power|materials?|structures?|mechanics|transport|science|society|innovation|human|robot|software|hardware|news|agenda|vacancies|mission|vision|about)\b', re.I)


def _delft_parse_name(line):
    """(kind, expanded name, initials, family) of a printed Delft name line, or None when the line is not a person's name.
    kind 'full': the name as used is printed (expanded 'Jens Kober' from 'Dr. ing. J. (Jens) Kober', or 'Eleonora Papadimitriou');
    kind 'initials': only baptismal initials are printed ('Dr. ir. J.C.F. de Winter', 'Dr. Ghodrat, S.')."""
    s = ' '.join(line.split())
    if not s or len(s) > 90 or re.search(r'[\d@:;/|]', s):
        return None
    titled = bool(DELFT_PREFIX.match(s))
    s = DELFT_PREFIX.sub('', s).strip()
    s = DELFT_SUFFIX.sub('', s).strip()
    s = re.sub(r'^(?:prof|dr|ir|ing|msc)\.\s*', '', s, flags=re.I).strip()
    if not s or len(s.split()) > 7:
        return None
    m = re.fullmatch(r"((?:[A-Z][A-Za-z]?\.)+)\s+([A-Za-z][^()]*?)\s*\(([A-Z][\w'’. -]*?)\)", s)   # 'B. De Schutter (Bart)': initials, family, the name as used in brackets (DCSC 2016 list)
    if m and _delft_family_ok(m.group(2).strip()):
        return 'full', f'{m.group(3).strip()} {m.group(2).strip()}', re.sub(r'[^A-Za-z]', '', m.group(1)).lower(), m.group(2).strip()
    m = re.fullmatch(r"((?:[A-Z][A-Za-z]?\.?)+)\s*\(([A-Z][\w'’. -]*?)\)\s+(\S.*)", s)   # 'J. (Jens) Kober', 'T.J. (Timo) Heimovaara', 'H.S. (Harjot Singh) Saluja'
    if m and re.search(r'[A-Z]\.|^[A-Z]{1,6}$', m.group(1)):
        given, fam = m.group(2).strip(), m.group(3).strip()
        if not _delft_family_ok(fam):
            return None
        return 'full', f'{given} {fam}', re.sub(r'[^A-Za-z]', '', m.group(1)).lower(), fam
    m = re.fullmatch(r"(\S.*?),\s*((?:[A-Z]\.\s*)+)([a-z' ]*)", s)   # 'Giaccardi, E.', 'Grondelle, E.D. van'
    if m:
        fam = (m.group(3).strip() + ' ' + m.group(1).strip()).strip()
        if not _delft_family_ok(fam):
            return None
        return 'initials', f"{re.sub(r'[^A-Za-z]', '', m.group(2))} {fam}", re.sub(r'[^A-Za-z]', '', m.group(2)).lower(), fam
    m = re.fullmatch(r"((?:[A-Z]\.){1,6})\s*(\S.*)", s)   # 'J.C.F. de Winter', 'L.Y.J. Wong'
    if m:
        fam = m.group(2).strip()
        if not _delft_family_ok(fam):
            return None
        return 'initials', f"{m.group(1)} {fam}", re.sub(r'[^A-Za-z]', '', m.group(1)).lower(), fam
    words = s.split()
    if len(words) >= 2 and all((w[:1].isupper() or w.lower() in DELFT_PARTICLES) and not re.search(r'[,.]', w.rstrip('.')) for w in words) \
            and not DELFT_BAD_WORDS.search(s) and not any(len(w) == 1 for w in words):
        return ('full' if titled else 'plain'), s, '', ' '.join(words[1:])   # 'plain': no title or initials printed (a plain 'Given Family' line)
    return None


def _delft_family_ok(fam):
    words = fam.split()
    return bool(words) and len(words) <= 5 and bool(re.search(r'[a-z]', fam)) and all(w[:1].isupper() or w.lower() in DELFT_PARTICLES for w in words) and not DELFT_BAD_WORDS.search(fam)


class DelftRows(str):
    """Verification text of a Delft unit page (one 'name rank Profile' row per ranked person) with its rows: [(start, end, row dict)]."""

    def __new__(cls, value, rows):
        result = super().__new__(cls, value)
        result.delft_rows = rows
        return result


def delft_rows_text(text):
    """The page's own people rows (see the block comment above), or None when no ranked person is read. `text` is the stored capture text."""
    lines = [re.sub(r'(?<=\S)\s*Open or Close$', '', ' '.join(x.split())) for x in (text or '').split('\n')]   # the DCSC 2016 site prints '<name>Open or Close' (a folding list entry)
    lines = [x for x in lines if x]
    state, head, rows, seen, used = 'none', None, [], set(), set()   # state: 'rank' (a rank heading), 'lecturer', 'none', 'nonfac'; used: lines read as a person's printed rank
    for i, ln in enumerate(lines):
        low = ln.lower().rstrip(':')
        if i in used:
            continue
        if len(ln) < 40 and (DELFT_PRINTED_RANK.match(ln) or DELFT_PRINTED_EMERITUS.match(ln) or DELFT_PRINTED_LECTURER.match(ln)) and not _delft_parse_name(ln):
            # a rank line that is no person's descriptor opens a block ('Professor' / '(Head of Group)' / 'Prof.dr. P. Bauer': the ESE staff pages print the rank BEFORE the name)
            state, head = ('lecturer', 'Lecturer') if DELFT_PRINTED_LECTURER.match(ln) else ('rank', 'Professor Emeritus' if DELFT_PRINTED_EMERITUS.match(ln) else re.sub(r'^position:\s*', '', ln, flags=re.I).strip())
            continue
        if len(ln) < 60 and DELFT_RANK_HEAD.fullmatch(low):
            state, head = 'rank', ('Professor Emeritus' if re.search(r'emerit', low) else re.sub(r'professors$', 'Professor', ln.strip().rstrip(':'), flags=re.I).replace('Professors', 'Professor'))
            continue
        if state == 'rank' and DELFT_SUBRANK.fullmatch(low):
            sub = low.title().replace('Part-Time', 'Part-time')
            head = f'{sub} Professor'
            continue
        if len(ln) < 60 and DELFT_NONFAC_HEAD.fullmatch(low):
            state, head = 'nonfac', None
            continue
        if len(ln) < 60 and DELFT_FACULTY_HEAD.fullmatch(low):
            state, head = 'none', None
            continue
        if len(ln) < 60 and DELFT_LECTURER_HEAD.fullmatch(low):
            state, head = 'lecturer', 'Lecturer'
            continue
        if len(ln) < 40 and DELFT_EMERITUS_HEAD.fullmatch(low):
            state, head = 'rank', 'Professor Emeritus'
            continue
        parsed = _delft_parse_name(ln)
        if not parsed:
            continue
        kind, expanded, initials, fam = parsed
        rank, parts = None, [ln]
        for j in range(i + 1, min(i + 3, len(lines))):
            nxt = lines[j]
            if _delft_parse_name(nxt) and not DELFT_PRINTED_RANK.match(nxt):
                break
            nl = nxt.lower().rstrip(':')
            if len(nxt) < 60 and (DELFT_RANK_HEAD.fullmatch(nl) or DELFT_NONFAC_HEAD.fullmatch(nl) or DELFT_FACULTY_HEAD.fullmatch(nl) or DELFT_LECTURER_HEAD.fullmatch(nl) or DELFT_EMERITUS_HEAD.fullmatch(nl)):
                break   # the next line is a section heading, not this person's descriptor
            if DELFT_PRINTED_EMERITUS.match(nxt):
                rank, parts = 'Professor Emeritus', [ln, nxt[:80]]
                used.add(j)
                break
            if DELFT_PRINTED_RANK.match(nxt):
                rank, parts = DELFT_PRINTED_RANK.match(nxt).group(0).replace('Position:', '').replace('position:', '').strip(), [ln, nxt[:80]]
                used.add(j)
                break
            if DELFT_PRINTED_LECTURER.match(nxt):
                rank, parts = 'Lecturer', [ln, nxt[:80]]
                used.add(j)
                break
            if DELFT_PRINTED_NONFAC.match(nxt):
                rank = ''
                break
        if rank is None:   # the DCSC 2016 personal card / people list: '<name> ... Category: <rank plural>' within the next lines (a card with only a title prefix has no Category rank and is no evidence)
            for j in range(i + 1, min(i + 9, len(lines))):
                if _delft_parse_name(lines[j]) and not DELFT_PRINTED_RANK.match(lines[j]):
                    break
                if lines[j].lower() == 'category:' and j + 1 < len(lines):
                    cat = lines[j + 1].strip()
                    if DELFT_RANK_HEAD.fullmatch(cat.lower()):
                        rank = ('Professor Emeritus' if re.search(r'emerit', cat, re.I) else re.sub(r'professors$', 'Professor', cat, flags=re.I)).replace('Professors', 'Professor')
                        parts = [ln, 'Category:', cat]
                    elif cat.lower() == 'department head' and re.match(r'prof\b', ln, re.I):
                        rank, parts = 'Professor', [ln, 'Category:', cat]
                    elif DELFT_NONFAC_HEAD.fullmatch(cat.lower()):
                        rank = ''
                    break
        if rank is None:
            if state in ('rank', 'lecturer') and head and not (kind == 'plain' and i + 1 < len(lines) and len(lines[i + 1].split()) <= 6 and DELFT_ROLE_LINE.search(lines[i + 1])
                                                              and not DELFT_PRINTED_RANK.match(lines[i + 1]) and not _delft_parse_name(lines[i + 1])):
                rank, parts = head, [ln]
            elif state == 'none' and re.match(r'(?:prof)\b', ln, re.I):
                rank = 'Professor Emeritus' if re.search(r'emerit', ' '.join(lines[i + 1:i + 3]), re.I) else 'Professor'
        if not rank:
            continue
        key = (expanded.casefold(), rank.casefold())
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(printed=ln, name=expanded, kind=kind, initials=initials, family=fam, rank=rank, parts=parts))
    if not rows:
        return None
    out, spans, pos = [], [], 0
    for r in rows:
        t = f"{r['name']} {r['rank']} Profile"
        spans.append((pos, pos + len(t), r))
        out.append(t)
        pos += len(t) + 1
    return DelftRows(' '.join(out), spans)


def delft_row_of(flat, start):
    """The row dict of a DelftRows text covering offset `start` (None for any other text)."""
    return next((r for a, b, r in getattr(flat, 'delft_rows', ()) if a <= start < b), None)


def _name_compact(parts):
    return ''.join(toks(' '.join(parts))) if parts else ''


def delft_row_evidence(pages, names, pool=(), teaching_title=''):
    """Evidence from Delft unit rows that the literal matcher cannot read: a hyphen or space variant of the family name ('Alonso Mora' / 'Alonso-Mora') and initials-only rows.
    Initials rows count only when census_build.initials_cover_given(candidate given names, printed initials) holds, the family name (with particles) is equal AND no OTHER
    person of the school's candidates and census covers the same initials and family (`pool`: [[name forms of one person]]); the evidence says `initials_match: true`."""
    from census_build import initials_cover_given
    teaching = re.compile(teaching_title, re.I) if teaching_title else None
    forms = []
    for n in names:
        t = toks(n)
        if len(t) >= 2:
            forms.append(t)
    if not forms:
        return []
    own = {_name_compact([t[0]] + t[1:]) for t in forms} | {_name_compact([t[0]] + t[-1:]) for t in forms}

    def covers(given, row):   # does `given` (candidate given tokens) cover the row's printed initials + family
        return initials_cover_given(given, list(row['initials']))

    def splits(t):   # every (given, family) split of a token list
        return [(t[:k], t[k:]) for k in range(1, len(t))]

    def row_family(r):
        return _name_compact(toks(r['family']))

    ev = []
    for unit, url, sha, obs, flat in pages:
        for a, b, r in getattr(flat, 'delft_rows', ()):
            hit = None
            rk = _name_compact(toks(r['name']))
            if r['kind'] in ('full', 'plain'):
                for t in forms:
                    if rk in {_name_compact([t[0]] + t[1:]), _name_compact([t[0]] + t[-1:])} or rk == _name_compact(t):
                        hit = 'name'
                        break
            else:
                rf = row_family(r)
                for t in forms:
                    for given, fam in splits(t):
                        if _name_compact(fam) == rf and covers(given, r):
                            hit = 'initials'
                if hit == 'initials':
                    for person in pool:
                        pf = [toks(x) for x in person]
                        if any(_name_compact([x[0]] + x[1:]) in own or _name_compact([x[0]] + x[-1:]) in own for x in pf if len(x) >= 2):
                            continue   # this is the same person (another name form of the candidate)
                        if any(_name_compact(fam) == rf and covers(given, r) for x in pf for given, fam in splits(x) if len(x) >= 2):
                            hit = 'ambiguous'
                            break
            if hit not in ('name', 'initials'):
                continue
            q = f"{r['name']} {r['rank']}"
            e = dict(unit=unit, url=url, sha256=sha, observed=obs, quote=q, quote_parts=r['parts'],
                     ladder=bool(PROF_T.search(r['rank'])) and not NOT_LADDER.search(r['rank']) and not (teaching and teaching.search(r['rank'])))
            if hit == 'initials':
                e['initials_match'] = True
            ev.append(e)
    return ev



def unit_pages(key):
    """(unit code, url, sha256, observed, flat text) of every stored 2016-2026 unit capture and live page."""
    cfg = S.get(key); c = W.con(key)
    delft_format = S.field(cfg, 'cs_related.unit_page_format') == 'tudelft'
    codes = {}
    for u in cfg.get('affiliated_units') or []:
        for url in u.get('listings') or []:
            if unit_host_use(key, url) == 'none':
                continue
            codes[re.sub(r'^(?:https?://)?(?:www\.)?', '', url).split('?')[0].rstrip('/').lower()] = u['code']  # a listing may be an API URL with a query (Toronto ECE wp-json)

    def code_of(k):  # a live page of the listing itself, one of its ?page=N pages or one of its A-Z letter pages
        base = k.split('?')[0].rstrip('/')
        if base in codes:
            return codes[base]
        return next((c_ for lk, c_ in codes.items() if base.startswith(lk + '/') and re.fullmatch(r'[a-z]', base[len(lk) + 1:])), None)
    out = []
    has_raw = any(r[1] == 'raw_zlib' for r in c.execute('pragma table_info(captures)'))   # a fixture store may hold only the text
    for cap, page, dept, ts, st, sha, txt, rawz in c.execute('select capture_url, page_url, department, wayback_timestamp, http_status, sha256, text, ' + ('raw_zlib' if has_raw else 'NULL') + ' from captures'):
        if unit_host_use(key, page) == 'none' or unit_host_use(key, cap) == 'none':
            continue
        k = re.sub(r'^https?://(www\.)?', '', page or '').rstrip('/').lower()
        if st == 200 and txt and (k in codes or dept in codes.values()):
            y = int(str(ts)[:4])
            if 2016 <= y <= 2026:
                flat_ = ' '.join(txt.split())
                if rawz:
                    flat_ = directory_entry_text(W.body(rawz).decode('utf-8', 'replace'), cap, flat_) or flat_
                if rawz and k.startswith('ntu.edu.sg/'):   # NTU unit pages: the page's own name + title rows (listing_formats.ntu_*), not the 300-characters heuristic
                    nt = LF_ntu_text(W.body(rawz).decode('utf-8', 'replace'))
                    flat_ = nt or flat_
                if delft_format and k.startswith(('tudelft.nl/', 'dcsc.tudelft.nl')):   # [cs_related] unit_page_format = "tudelft": the page's own name + rank rows (delft_rows_text)
                    flat_ = delft_rows_text(txt) or flat_
                out.append((codes.get(k, dept), cap, sha, str(ts), flat_))
    for url, at, st, sha, raw in c.execute('select url, fetched_at, status, sha256, raw_zlib from live'):
        if unit_host_use(key, url) != 'live':
            continue
        k = re.sub(r'^https?://(www\.)?', '', url).rstrip('/').lower()
        if st == 200 and code_of(k):
            import zlib
            if '/wp-json/' in url:
                out.append((code_of(k), url, sha, at[:10].replace('-', ''), wp_json_people_text(zlib.decompress(raw))))
                continue
            nt = LF_ntu_text(zlib.decompress(raw).decode('utf-8', 'replace')) if k.startswith('ntu.edu.sg/') else None
            html = zlib.decompress(raw)
            b = W.extract.blocks(html, 'text/html', url)
            flat_ = W.flat(b)
            out.append((code_of(k), url, sha, at[:10].replace('-', ''), nt or directory_entry_text(html.decode('utf-8', 'replace'), url, flat_) or flat_))
    try:   # a JavaScript-built listing (tools/js_render_capture.py, JS-RENDER.md): the newest ok rendered DOM of a charter listing URL is a unit page like a live one
        import zlib
        newest = {}
        for url, at, st, dsha, dz in c.execute("select url, fetched_at, status, dom_sha256, dom_zlib from js_render where status in ('ok', 'not_settled') order by fetched_at"):
            newest[url] = (at, dsha, dz)
        for url, (at, dsha, dz) in newest.items():
            if unit_host_use(key, url) != 'live':
                continue
            k = re.sub(r'^https?://(www\.)?', '', url).rstrip('/').lower()
            if code_of(k):
                out = [o for o in out if not (o[1] == url and o[2] != dsha)]   # the live shell of the same URL says nothing
                out.append((code_of(k), url, dsha, at[:10].replace('-', ''), W.flat(W.extract.blocks(zlib.decompress(dz), 'text/html', url))))
    except sqlite3.OperationalError:   # the store has no js_render table
        pass
    return out


ROLE_LEAD = re.compile(r'\s*(?:(?:Interim|Associate|Acting|Vice)\s+)?(?:Chair|Director|Head)\s+of\s+(?:the\s+)?(?:Department|School|Division|Program|Center|Institute)\s+of\s+(?:[A-Z][\w&\'’-]*,?\s+(?:and\s+|&\s+)?)+?(?=(?:Associate\s+|Assistant\s+|Distinguished\s+|Senior\s+)?Professor\b)')
CUT = re.compile(r'Send Email|\bProfile\b|\S+@\S+|Ph\.?\s?D\.?\s+(?:Student|Candidate)|Graduate Student|\(\d{3}\)|\d{3}[-.]\d{3}[-.]\d{4}', re.I)


# words that open a role or unit phrase after a rank, never a person's given name (the next-person rule in faculty_evidence)
ROLE_WORDS = {'graduate', 'undergraduate', 'program', 'director', 'co-director', 'associate', 'assistant', 'chair', 'vice', 'head', 'dean',
              'adjunct', 'affiliate', 'primary', 'joint', 'core', 'emeritus', 'emerita', 'endowed', 'faculty', 'research', 'teaching',
              'department', 'school', 'division', 'college', 'institute', 'center', 'centre', 'computer', 'electrical',
              'information', 'human', 'biomedical', 'industrial', 'mechanical', 'civil', 'applied', 'principal', 'senior', 'founding',
              'office', 'laboratory', 'building', 'location', 'room', 'email', 'phone', 'extension', 'website'}
CONTACT_LEAD = re.compile(r"\s*(?P<phone>\(\d{3}\)\s*\d{3}[-.]\d{4}\s*)?(?P<email>[\w.+-]+@[\w.-]+\.[a-z]{2,}\s*)?(?:[A-Z]{2,5}\s+[A-Z]?\d{1,4}[A-Z]?\s+)?")
NONFACULTY_ROLE = re.compile(r'\b(?:(?:Senior|Principal)\s+)?(?:Research\s+Scientist|Research\s+(?:Associate|Assistant)(?!\s+Professor\b)|Research\s+Fellow|Postdoc(?:toral)?\b|Staff\b|(?:Research\s+|Software\s+)?Engineer\b)', re.I)


def not_ladder_titles(key):
    """The charter's teaching titles plus its `census.rank_words.not_ladder` (titles a school gives non-ladder people that are a real
    rank elsewhere: UW 'Affiliate Assistant Professor' is unpaid outside faculty, Georgia Tech's is a ladder cross-listing; 2026-11-22)."""
    cfg = S.get(key)
    return '|'.join(x for x in (S.field(cfg, 'census.rank_words.teaching'), S.field(cfg, 'census.rank_words.not_ladder')) if x)


TITLE_FIRST_HOSTS = {'btm.kaist.ac.kr'}   # sites whose directory prints the title BEFORE the name ('기술경영학부 | 부교수 권석범(Kwon, Seokbeom)'); host-scoped, no other school's page is read this way
TITLE_FIRST = re.compile(r'\|\s*(?P<t>[가-힣]*교수)\s+(?P<ko>[가-힣]{2,5})\s*\((?P<la>[A-Za-z][A-Za-z ,.\'-]{2,50}?)\)')
TITLE_FIRST_LADDER = {'교수', '부교수', '조교수', '정교수', '석좌교수'}   # 겸임, 명예, 연구, 초빙, 대우 and every other prefixed 교수 are not ladder


def _latin_key(s):
    return ''.join(sorted(re.sub(r'[^a-z ]', '', s.lower().replace('-', '').replace(',', ' ')).split()))


def title_first_evidence(unit, url, sha, obs, flat, names):
    """[(evidence dict)] for a title-before-name directory (btm.kaist.ac.kr): the person's Hangul spelling equals the entry's, or the Latin name in the
    parentheses ('Kwon, Seokbeom') has the same name tokens as one of `names`. The Latin name is returned as `latin_alias` (the page's own rendering)."""
    keys = {_latin_key(n) for n in names if not HANGUL_LETTER.search(n)}
    hangul = {n.replace(' ', '') for n in names if HANGUL_LETTER.search(n)}
    out = []
    for m in TITLE_FIRST.finditer(flat):
        if m.group('ko') in hangul or _latin_key(m.group('la')) in keys:
            out.append(dict(unit=unit, url=url, sha256=sha, observed=obs, quote=' '.join(m.group(0).split()),
                            ladder=m.group('t') in TITLE_FIRST_LADDER, latin_alias=m.group('la').strip()))
    return out


def faculty_evidence(pages, names, teaching_title='', single_person=False):
    """Every (unit, url, sha, observed, quote, ladder) where a page names the person and a professor title follows the
    name directly: the title must start within 60 characters of the name, nothing between them may be a non-ladder
    title, and the segment is cut at the entry's own furniture ('Send Email', 'Profile', an email or phone, 'Ph.D.
    Student'), so the next person's title is never read as this one's (learned 2026-10-29: 'Lauro Ojeda Assistant Research
    Scientist ... Chinedum Okwudire Associate Professor'). A form must end at a name boundary ('Matthew Johnson' is not
    'Matthew Johnson-Roberson')."""
    teaching = re.compile(teaching_title, re.I) if teaching_title else None
    forms = set()
    for n in names:
        t = n.replace(',', '').split()
        if len(t) >= 2:
            forms |= {n, f'{t[-1]}, {" ".join(t[:-1])}', f'{t[0]} {t[-1]}', f'{t[-1]}, {t[0]}'}
    # forms with middle names or initials the page spells and the candidate's name does not ('Karen Feigh' / 'Karen M Feigh', 'Toktay, Beril' /
    # 'Toktay, L. Beril'): regexes, tried after the literal forms (Georgia Tech friction 20)
    kforms = sorted({f for n in names if HANGUL_LETTER.search(n) for f in (n, n.replace(' ', ''))}, key=len, reverse=True)   # a Hangul spelling is matched literally (same string, never a romanization)
    rxs = []
    for n in names:
        t = n.replace(',', '').split()
        given = [x for x in t[:-1] if len(x.strip('.')) >= 3]
        if len(t) >= 2 and given:
            f1, la = re.escape(given[0]), re.escape(t[-1])
            rxs += [rf"{f1}\s+(?:[A-Z][\w.'’-]*\s+){{1,2}}{la}", rf"{la},\s+(?:[A-Z]\.?\s+){{1,2}}{f1}"]
    ev = []
    for unit, url, sha, obs, flat in pages:
        if re.sub(r'^https?://', '', url).split('/')[0].lower() in TITLE_FIRST_HOSTS:
            tf = title_first_evidence(unit, url, sha, obs, flat, names)
            if tf:
                ev.append(tf[0])
                continue
        for f in sorted(forms, key=len, reverse=True) + kforms + rxs:
            hit = None
            korean = f in kforms
            for m in re.finditer(f if f in rxs else re.escape(f), flat):
                owner = next((span for span in getattr(flat, 'owner_spans', ()) if span[0] <= m.start() < span[1]), None)
                if owner and not (owner[2] <= m.start() and m.end() <= owner[3]):
                    continue   # a chair named after this person is not that card's owner
                nxt = flat[m.end():m.end() + 1]
                if korean and ((nxt and HANGUL_LETTER.match(nxt)) or (m.start() and HANGUL_LETTER.match(flat[m.start() - 1]))):
                    continue   # inside a longer Hangul name
                if nxt and (nxt.isalnum() or nxt in "-'") and not korean and not (owner and m.end() == owner[3]):
                    continue
                if not korean and not source_name_match(names, m.group()):
                    continue   # an inserted middle name cannot silently replace a different full given name
                seg = flat[m.end():m.end() + 260]
                if not korean and ',' in m.group():
                    # A shortened family-first form may stop before another
                    # spelled-out given name: Kim, Hyun [Sik] Position Professor.
                    extra = []
                    leading = re.match(r'(?:\s+[A-Z][\w.\'’-]*)+', seg)
                    for word in leading.group().split() if leading else []:
                        if word.casefold().strip('.') in ROLE_WORDS | {'position', 'positions', 'professor', 'prof', 'dr', 'phd', 'ph', 'd', 'md'}:
                            break
                        extra.append(word)
                    if extra and not source_name_match(names, m.group() + ' ' + ' '.join(extra)):
                        continue
                # a directory card that puts the contact block between the name and the unit/title ('Morgansen, Kristi (206) 616-5950
                # morgansn@uw.edu AER 234 Aeronautics & Astronautics Professor', UW facultyfinder 2026-11-22): skip the block, then read as usual
                lead = CONTACT_LEAD.match(seg)
                off = lead.end() if lead and (lead.group('phone') or lead.group('email')) else 0
                seg = seg[off:off + 220]
                lead_role = ROLE_LEAD.match(seg)   # 'Chair of the Department of Biological and Environmental Engineering Professor, ...' (Cornell CEE page, C. Lindsay Anderson)
                if lead_role:
                    seg = seg[lead_role.end():]
                    off += lead_role.end()
                cut = CUT.search(seg)
                seg = seg[:cut.start()] if cut else seg
                pt = KPROF_T.search(seg) if korean else PROF_T.search(seg)
                if not korean and pt and NONFACULTY_ROLE.search(seg[:pt.start()]):
                    continue   # this person's nonfaculty role cannot borrow a later person's professor rank
                korean_title = korean
                if not korean and re.match(r'\s*\)', seg):
                    # Bilingual cards put the Latin name in parentheses and
                    # state the actual rank in Korean: 예종철(Jong Chul Ye) 직위 : 교수.
                    kt = KPROF_T.search(seg)
                    if (kt and (not pt or kt.start() < pt.start())
                            and re.fullmatch(r'\s*\)\s*(?:(?:직위|직급|Position)\s*[:：]?\s*)?', seg[:kt.start()], re.I)):
                        pt, korean_title = kt, True
                if not pt or pt.start() > 60:
                    continue
                # The optional 'of <unit>' regex may extend across a secondary
                # appointment or another name. Start qualifier parsing at the
                # primary rank, then cross only recognized unit words.
                primary_end = pt.end() if korean_title else pt.start() + re.search(r'Professor', seg[pt.start():], re.I).end()
                tail_start = primary_end
                unit_tail = ROLE_UNIT_TAIL.match(seg[tail_start:])
                if unit_tail:
                    tail_start += unit_tail.end()
                suffix = re.match(r'\s*\([^)]*\)', seg[tail_start:])
                future_tail = suffix.group() if suffix else ''
                # A separate title line may read 'Coming Fall 2026'. Only the
                # title's own immediately adjacent unit words may precede it.
                bare_plan = re.match(r'\s*(?:Coming|Joining|Starting|Beginning)\b[^.;]*', seg[tail_start:], re.I)
                if bare_plan:
                    future_tail = bare_plan.group()
                start_state = role_start_state(future_tail, obs)
                if FUTURE_APPOINTMENT.search(seg[:pt.start()]) or (
                        start_state is None and FUTURE_APPOINTMENT.search(future_tail)):
                    continue   # a planned appointment is not an observed faculty appointment
                if start_state in {'future', 'unresolved'}:
                    continue   # '(Fall 2027)' on a 2026 source is not a 2026 appointment
                if korean_title:   # a directly adjacent Korean title, including a bilingual card
                    rank_suffix = suffix.group() if suffix and re.search(r'명예|겸임|겸직|초빙|방문|연구|대우|강의전담|산학협력', suffix.group()) else ''
                    q = flat[m.start():m.end() + off + pt.end() + len(rank_suffix)]
                    ev.append(dict(unit=unit, url=url, sha256=sha, observed=obs, quote=q,
                                   ladder=not bool(K_NOT_LADDER.search(pt.group()) or rank_suffix)))
                    hit = True
                    break
                # A flat directory can concatenate several people before the next
                # professor title. "Imre Leader Dr Kaisey Mandel ... Professor"
                # describes Mandel, not Leader; a named Dr/Prof before the rank
                # starts a new entry even when the title is within 60 characters.
                if re.search(r'\b(?:Dr|Prof)\.?\s+[A-Z][\w’\'-]+', seg[:pt.start()]):
                    continue
                # A prefixed title belongs to the next person, e.g.
                # "Dr Chao Li Professor Benedikt Loewe". Unlike "Professor of
                # Mathematics", the title is immediately followed by a name.
                after_title = seg[pt.end():]
                # `single_person`: the person's own profile page (`profile`), where no next entry exists and a heading follows
                # the rank ('Gina-Anne Levow (she/her) Professor Contact Information', UW 2026-11-22)
                # A role phrase after the rank is not a name ('John Gennari, PhD Professor Graduate Program Director', UW BIME 2026-11-22)
                nm = re.match(r'\s+([A-Z][\w’\'-]+)\s+[A-Z][\w’\'-]+', after_title)
                if not single_person and pt.group(0).lower() == 'professor' and nm and nm.group(1).lower() not in ROLE_WORDS:
                    continue
                # the rank is read up to the title's own 'Professor': the 'of <unit>' tail can run on into a second
                # appointment ('Associate Professor of Information, School of Information and Research Associate
                # Professor, ICPSR', learned 2026-10-30, Libby Hemphill)
                core = seg[:pt.start() + re.search(r'Professor', seg[pt.start():], re.I).end()]
                _m = ROLE_SUFFIX.match(seg[len(core):])
                core += _m.group(0) if _m else ''  # 'Professor Emeritus' is emeritus, not ladder (Toronto 2026-11-10)
                quote_end = max(pt.end(), len(core))
                post_unit_suffix = ROLE_SUFFIX.match(seg[tail_start:])
                if post_unit_suffix and not post_unit_suffix.group().lstrip(' ,').startswith('(') and re.match(
                        r'\s+(?:(?:Assistant|Associate|Full)\s+)?Professor\b',
                        seg[tail_start + post_unit_suffix.end():], re.I):
                    # A new prefixed title after a unit belongs to a secondary
                    # appointment, e.g. 'Professor ECE Adjunct Professor'.
                    post_unit_suffix = None
                if post_unit_suffix:
                    quote_end = max(quote_end, tail_start + post_unit_suffix.end())
                if start_state:
                    quote_end = max(quote_end, tail_start + len(future_tail))
                q = flat[m.start():m.end() + off + quote_end]
                hit = dict(unit=unit, url=url, sha256=sha, observed=obs, quote=q,
                           ladder=not NOT_LADDER.search(core + (post_unit_suffix.group() if post_unit_suffix else ''))
                           and not (teaching and teaching.search(core)))
                break
            if hit is True:
                break
            if hit:
                row = delft_row_of(flat, m.start())
                if row:   # a Delft unit row: the verbatim page lines it was built from
                    hit['quote_parts'] = row['parts']
                ev.append(hit)
                break
    return ev


def census_alias(census, names, dblp=None, openalex=None, oa_map=None, identity_cfg=None, reviewed=None):
    """The census person a candidate already is: the same DBLP person id (a direct URL binding of a Han-name roster person,
    tools/dblp_url_binding_school.py), a Name match, or the candidate's tokens are the start of a census
    name ('Satinder Singh' is 'Satinder Singh Baveja')."""
    pids = {d for d in ([dblp] if isinstance(dblp, str) else dblp or []) if d}
    aids = set([openalex] if isinstance(openalex, str) else openalex or [])
    for a in ([openalex] if isinstance(openalex, str) else openalex or []):   # a reviewed OpenAlex binding of a Han census person (D-0010 extension, Q-0354)
        if (oa_map or {}).get(a) in census:
            return oa_map[a]
    for x in census.values():
        owned = (reviewed or {}).get(x['name']) or {}
        reviewed_pids = (owned.get('dblp') or []) if (owned.get('dblp_identity_review') or {}).get('decision') == 'owned_person_identifier' else []
        known_pids = set(x.get('dblp') or []) | set(reviewed_pids)
        known_aids = set(owned.get('openalex') or []) if (owned.get('openalex_identity_review') or {}).get('decision') == 'owned_person_identifier' else set()
        if pids and pids & known_pids:
            return x['name']
        if aids and aids <= known_aids:
            return x['name']
        if pids and known_pids:
            continue   # distinct person IDs need a source review, even when their display names agree
        if aids and known_aids:
            continue
        forms = [x['name']] + list(x.get('aliases') or []) + list(owned.get('aliases') or [])
        if (pids or openalex) and not identity_binds(identity_cfg or {}, x['name'], forms[1:], 'school_affiliation'):
            continue
        for n in names:
            t = toks(n)
            if source_name_match(forms, n) or any(len(t) >= 2 and full_pair(n) and toks(m)[:len(t)] == t for m in forms):
                return x['name']
    return None


def historical_appointment(key, entry):
    """Bind historical role evidence to the explicit period native builders read.

    Observing a biography today does not make its former appointment a current
    listing. Research/teaching roles still need separately checked PI-basis evidence. Both bounds must be stated by this source and independently present
    in the reviewed census override; no interval is inferred from roster years.
    """
    bounds = entry.get('historical_appointment')
    if bounds is None:
        return None
    start, end = (bounds.get(k) for k in ('start', 'end')) if isinstance(bounds, dict) else (None, None)
    if not all(isinstance(v, str) and re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', v) for v in (start, end)):
        raise SystemExit(f"{entry['name']}: historical appointment needs explicit start/end years, months or days")
    precision = {4: 'year', 7: 'month', 10: 'day'}[len(start)]
    end_precision = {4: 'year', 7: 'month', 10: 'day'}[len(end)]
    for label, value in (('start', start), ('end', end)):
        endpoint_precision = {4: 'year', 7: 'month', 10: 'day'}[len(value)]
        try:
            datetime.date.fromisoformat(value + {'year': '-01-01', 'month': '-01', 'day': ''}[endpoint_precision])
        except ValueError as exc:
            raise SystemExit(f"{entry['name']}: historical appointment has an invalid {label} date") from exc
    if not (start <= end and int(start[:4]) <= 2026 and int(end[:4]) >= 2016):
        raise SystemExit(f"{entry['name']}: historical appointment must overlap 2016–2026 in chronological order")
    observed_source = entry.get('observed') or ''
    observed = re.sub(r'[^0-9]', '', observed_source)
    observed_year = observed_source[:4]
    if not re.fullmatch(r'\d{4}', observed_year) or int(end[:4]) > int(observed_year):
        raise SystemExit(f"{entry['name']}: historical appointment cannot end after its source observation")
    if end_precision == 'month' and (len(observed) < 6 or end.replace('-', '') > observed[:6]):
        raise SystemExit(f"{entry['name']}: historical appointment cannot end after its source observation")
    if end_precision == 'day' and (len(observed) < 8 or end.replace('-', '') > observed[:8]):
        raise SystemExit(f"{entry['name']}: historical appointment cannot end after its source observation")
    if not entry.get('ladder', True) and entry.get('appointment_rank') not in NONLADDER_PI_RANKS:
        raise SystemExit(f"{entry['name']}: historical non-ladder appointment needs its original non-ladder rank")
    for label, value in (('start', start), ('end', end)):
        endpoint_precision = {4: 'year', 7: 'month', 10: 'day'}[len(value)]
        literal = bounds.get(f'{label}_quote', value)
        # Transcribe explicit numeric or English month/year source dates.
        # Matching only the year would authorize an invented month boundary.
        normalized = literal
        numeric_month = re.fullmatch(r'(\d{1,2})/(\d{4})', literal) if isinstance(literal, str) else None
        if numeric_month:
            normalized = f'{numeric_month[2]}-{int(numeric_month[1]):02d}'
        if isinstance(literal, str) and re.fullmatch(r'\d{4}/\d{2}', literal):
            normalized = literal.replace('/', '-')
        year_dot_month = re.fullmatch(r'(\d{4})\.(\d{1,2})', literal) if isinstance(literal, str) else None
        if year_dot_month:
            normalized = f'{year_dot_month[1]}-{int(year_dot_month[2]):02d}'
        named_month = re.fullmatch(r'([A-Za-z]+)\.?\s+(\d{4})', literal) if isinstance(literal, str) else None
        if named_month and named_month[1].lower() in ENGLISH_MONTHS:
            normalized = f'{named_month[2]}-{ENGLISH_MONTHS[named_month[1].lower()]:02d}'
        named_day = re.fullmatch(r'([A-Za-z]+)\.?\s+(\d{1,2}),\s+(\d{4})', literal) if isinstance(literal, str) else None
        if named_day and named_day[1].lower() in ENGLISH_MONTHS:
            normalized = f'{named_day[3]}-{ENGLISH_MONTHS[named_day[1].lower()]:02d}-{int(named_day[2]):02d}'
        day_first = re.fullmatch(r'(\d{1,2})\s+([A-Za-z]+)\.?\s+(\d{4})', literal) if isinstance(literal, str) else None
        if day_first and day_first[2].lower() in ENGLISH_MONTHS:
            normalized = f'{day_first[3]}-{ENGLISH_MONTHS[day_first[2].lower()]:02d}-{int(day_first[1]):02d}'
        short_range = re.fullmatch(r'(\d{4})\s*[-–—]\s*(\d{2})', literal) if isinstance(literal, str) else None
        # An abbreviated end year needs its entire range, including this
        # appointment's start. Never expand an isolated number or a century.
        if short_range and label == 'end' and endpoint_precision == 'year' and short_range[1] == start:
            expanded = start[:2] + short_range[2]
            if expanded >= start:
                normalized = expanded
        boundary = r'\w' if named_month or named_day or short_range else r'\d'
        # Day-first dates may follow a joined DOM country label, but a year
        # must never match an alphabetic or numeric suffix.
        right_boundary = r'(?!\w)' if day_first else r'(?!' + boundary + ')'
        if named_day and named_day[1].lower() in ENGLISH_MONTHS:
            # Adjacent HTML <time> elements can flatten as, for example,
            # "March 2, 2018January 7, 2025". Recognize the first complete
            # date without accepting arbitrary suffixes such as "2018ish".
            months = '|'.join(re.escape(month) for month in ENGLISH_MONTHS)
            right_boundary = ('(?:' + right_boundary + r'|(?=(?i:' + months
                              + r')\.?\s+\d{1,2},\s+\d{4}(?!\d)))')
        if (not isinstance(literal, str) or normalized != value
                or not re.search(r'(?<!' + boundary + ')' + re.escape(literal) + right_boundary, entry['quote'])):
            raise SystemExit(f"{entry['name']}: historical appointment bounds are absent from its source quote")
    periods = (CO.section(key).get(entry['name']) or {}).get('periods') or []
    if not any(p.get('start') == start and p.get('end') == end and p.get('datePrecision') == precision
               and p.get('endPrecision', precision) == end_precision
               and any(all(ev.get(k) == entry[k] for k in ('url', 'sha256', 'quote')) for ev in p.get('evidence') or [])
               for p in periods):
        raise SystemExit(f"{entry['name']}: historical appointment lacks the matching source-bound reviewed census period")
    return dict(start=start, end=end)


def json_strings(value):
    """Yield literal decoded string values without joining unrelated fields."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from json_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from json_strings(child)


def json_pointer(value, pointer):
    """Resolve an RFC 6901 pointer, rejecting invalid escapes and array indices."""
    if not isinstance(pointer, str) or (pointer and not pointer.startswith('/')):
        raise ValueError('invalid JSON pointer')
    if not pointer:
        return value
    for token in pointer[1:].split('/'):
        if re.search(r'~(?![01])', token):
            raise ValueError('invalid JSON pointer escape')
        token = token.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch(r'0|[1-9][0-9]*', token):
                raise ValueError('invalid JSON array index')
            value = value[int(token)]
        elif isinstance(value, dict):
            value = value[token]
        else:
            raise ValueError('JSON pointer traverses a scalar')
    return value


def dated_listing(entry, pdf):
    """A reviewed officer-table row proves its document's year, not retrieval year.

    The date, appointment-column meaning, active rank heading and full name must
    be literal evidence in the same saved PDF. Mixed-rank pages stay for review.
    This supplies one listing year; it creates no appointment interval.
    """
    proof = entry.get('dated_listing')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry['name']}: dated listing {reason}")

    if not isinstance(proof, dict) or entry.get('historical_appointment'):
        fail('needs its own dated observation, not an appointment interval')
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', proof['date']):
            raise ValueError('not an ISO calendar date')
        date = datetime.date.fromisoformat(proof['date'])
        retrieved = datetime.datetime.strptime(re.sub(r'\D', '', entry['observed'])[:8], '%Y%m%d').date()
    except (KeyError, TypeError, ValueError):
        fail('needs valid document and retrieval dates')
    if not 2016 <= date.year <= 2026 or date > retrieved:
        fail('date must be in the window and no later than retrieval')
    flat = ' '.join((pdf or '').split())
    quote = proof.get('date_quote') or ''
    date_words = f'{date.day} {date.strftime("%B")} {date.year}'
    if not quote or quote not in flat or not re.search(r'(?<!\d)' + re.escape(date_words) + r'(?!\d)', quote):
        fail('date is not stated in the saved PDF')
    meaning = ('The mention of a date before a name means that the person named entered in that year '
               'into the office or appointment specified.')
    if proof.get('appointment_column_quote') != meaning or meaning not in flat:
        fail('appointment-column meaning is not source-bound')
    pages = (pdf or '').split('\f')
    page = proof.get('page')
    if type(page) is not int or not 1 <= page <= len(pages):
        fail('needs a valid physical PDF page number')
    text = pages[page - 1]
    headings = {m.group(1).upper() for m in re.finditer(
        r'^\s*((?:(?:EMERITUS|HONORARY)\s+)?(?:PROFESSORS|READERS)|UNIVERSITY (?:SENIOR )?LECTURERS)'
        r'(?:\s*\(continued\))?\s*$', text, re.M | re.I)}
    heading = proof.get('heading')
    if heading not in ('PROFESSORS', 'READERS') or headings != {heading}:
        fail('rank heading is absent, inactive or mixed on the entry page')
    row = ' '.join(entry['quote'].split())
    name = proof.get('entry_name') or ''
    # The register prints knighthood titles inside the literal name column.
    # Remove only that leading title for identity comparison; the source quote
    # and appointment-year binding below still require the entire literal name.
    person_name = re.sub(r'^(?:Sir|Dame)\s+', '', name)
    year = str(proof.get('appointment_year') or '')
    if not row or row not in ' '.join(text.split()):
        fail('entry quote is not on its stated page')
    if (len(toks(person_name)) < 2 or len(toks(person_name)[0]) < 2 or len(toks(person_name)[-1]) < 2
            or name not in row or not Name([entry['name']]).match(person_name)
            or middle_conflict([entry['name']], person_name)):
        fail('full entry name does not bind this candidate')
    if (not re.fullmatch(r'\d{4}', year) or int(year) >= date.year
            or not re.search(r'(?<!\d)' + year + r'\s+' + re.escape(name) + r'(?!\w)', row)):
        fail('needs a source-stated appointment year before the observation year')
    if not entry.get('ladder', True) or NOT_LADDER.search(row):
        fail('does not establish an active ladder appointment')
    return dict(proof)


def faculty_observed(entry):
    """Date of the faculty assertion, distinct from retrieval of an old document."""
    dated = (entry.get('dated_listing') or entry.get('dated_roster') or entry.get('dated_role_observation')
             or entry.get('structured_role_observation') or entry.get('teaching_role_observation'))
    return dated['date'].replace('-', '') if dated else entry.get('observed') or ''


def dated_source_fields(entry):
    field = next((name for name in ('dated_listing', 'dated_roster', 'dated_role_observation',
                                   'structured_role_observation', 'teaching_role_observation') if entry.get(name)), None)
    return {field: entry[field], 'retrieved_at': entry['observed']} if field else {}


def dated_roster(entry, rows):
    """Bind one reviewed appointment to its original campus/unit/person/title row."""
    from appointment_rosters import regular_professor
    proof = entry['dated_roster']
    if (not isinstance(proof, dict) or proof.get('format') != 'illinois_graybook'
            or entry.get('historical_appointment') or entry.get('dated_listing')):
        raise SystemExit(f"{entry['name']}: dated roster needs a single supported observation")
    required = ('page', 'entry_name', 'title', 'unit', 'college', 'date', 'date_quote', 'employee_class')
    if any(k not in proof for k in required) or type(proof['page']) is not int:
        raise SystemExit(f"{entry['name']}: dated roster lacks a complete row binding")
    matches = [r for r in rows if all(r[k] == proof[p] for k, p in (
        ('page', 'page'), ('name', 'entry_name'), ('title', 'title'), ('unit', 'unit'),
        ('college', 'college'), ('document_date', 'date'), ('date_quote', 'date_quote'),
        ('employee_class', 'employee_class'))) and r['quote'] == ' '.join(entry['quote'].split())]
    if len(matches) != 1:
        raise SystemExit(f"{entry['name']}: dated roster does not bind exactly one original appointment")
    row = matches[0]
    full_name = ' '.join(reversed(row['name'].split(', ', 1))) if ', ' in row['name'] else row['name']
    if not Name([entry['name']]).match(full_name) or middle_conflict([entry['name']], full_name):
        raise SystemExit(f"{entry['name']}: dated roster name conflicts with the candidate")
    retrieved = re.sub(r'\D', '', entry.get('observed') or '')[:8]
    try:
        datetime.datetime.strptime(retrieved, '%Y%m%d')
    except ValueError:
        raise SystemExit(f"{entry['name']}: dated roster needs a valid retrieval date")
    if (not 2016 <= row['year'] <= 2026
            or row['document_date'].replace('-', '') > retrieved):
        raise SystemExit(f"{entry['name']}: dated roster outside the observation window")
    if entry.get('ladder', True) and not regular_professor(row['title']):
        raise SystemExit(f"{entry['name']}: dated roster does not establish a regular professor")
    return dict(proof)


def nih_post_source(key, entry):
    """Replay a public NIH query's original response and request receipt offline.

    POST responses are immutable artifacts, never invented GET cache entries.
    Their canonical request fingerprint is explicitly not a wire-body hash.
    This verifies source provenance and contact-PI context, not employment.
    """
    proof = entry['post_source_binding']
    endpoint = 'https://api.reporter.nih.gov/v2/projects/search'

    def fail(reason):
        raise SystemExit('NIH POST source: ' + reason)

    def read_original(filename, digest, maximum):
        if (not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)
                or filename != digest + '.json'):
            fail('invalid immutable artifact reference')
        path = P.store(key) / 'metadata/nih-reporter-post' / filename
        if not path.is_file() or path.stat().st_size > maximum:
            fail('missing or oversized original')
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            fail('original bytes changed')
        try:
            return json.loads(raw)
        except (ValueError, UnicodeError):
            fail('original is not JSON')

    if (entry.get('url') != endpoint or entry.get('method') != 'POST' or entry.get('status') != 200
            or proof.get('request_url') != endpoint or proof.get('method') != 'POST'
            or proof.get('status') != 200 or proof.get('response_sha256') != entry.get('sha256')):
        fail('method, endpoint or response binding disagrees')
    receipt = read_original(proof.get('receipt_file'), proof.get('receipt_sha256'), 5 << 20)
    body = read_original(proof.get('response_file'), proof.get('response_sha256'), 24 << 20)
    index = proof.get('receipt_query_index')
    queries = receipt.get('queries')
    if type(index) is not int or not isinstance(queries, list) or not 0 <= index < len(queries):
        fail('missing exact request receipt')
    row = queries[index]
    request = proof.get('request_json')
    fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if (row.get('url') != endpoint or row.get('method') != 'POST' or row.get('status') != 200
            or row.get('sha256') != entry['sha256'] or row.get('request_json') != request
            or entry.get('request_json') != request
            or proof.get('request_fingerprint_sha256') != fingerprint
            or entry.get('request_fingerprint_sha256') != fingerprint
            or row.get('fetched_at') != proof.get('captured')):
        fail('request, response or semantic request fingerprint disagrees')
    datetime.datetime.fromisoformat(proof['captured'])
    pointer = entry.get('json_pointer', '')
    selected = re.fullmatch(r'/results/(\d+)/principal_investigators/(\d+)/full_name', pointer)
    if not selected:
        fail('requires the exact contact-PI field')
    try:
        project = body['results'][int(selected[1])]
        investigator = project['principal_investigators'][int(selected[2])]
    except (KeyError, IndexError, TypeError):
        fail('selected project or investigator missing')
    if investigator.get('is_contact_pi') is not True:
        fail('selected researcher is not the contact PI')
    criteria = (request or {}).get('criteria') or {}
    split = criteria.get('project_num_split') or {}
    by_id = project.get('appl_id') in (criteria.get('appl_ids') or [])
    by_number = (all(split.get(k) for k in ('activity_code', 'ic_code', 'serial_num'))
                 and ''.join(str(split[k]) for k in ('activity_code', 'ic_code', 'serial_num')) in project.get('project_num', ''))
    if not (by_id or by_number):
        fail('returned project does not match the recorded request criteria')
    for field, path in (entry.get('source_summary_json_pointers') or {}).items():
        if json_pointer(body, path) != (entry.get('source_summary') or {}).get(field):
            fail('structured source summary disagrees with original')
    return body


def pdf_superscript_text(body):
    """Keep PDF glyph text, separating glyph spans explicitly marked superscript.

    A footnote after a year is a separate raised span, not a fifth year digit.
    Ordinary same-baseline digit suffixes remain joined and fail date bounds.
    """
    import pymupdf
    with pymupdf.open(stream=body, filetype='pdf') as doc:
        pages = []
        for page in doc:
            lines = []
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    spans = line['spans']
                    lines.append(''.join((' ' if span['flags'] & 1 else '') + span['text']
                                         + (' ' if span['flags'] & 1 else '') for span in spans))
            pages.append('\n'.join(lines))
        return '\f'.join(pages)


def hand_evidence(key, c=None, *, entries=None, label='cs-related-hand.json'):
    """{normalised name: [evidence]} from reviewed/cs-related-hand.json, each entry verified: its sha256 is a stored capture (or live page) whose text holds the quote."""
    ents = read(P.data('cs-related-hand.json', key), []) if entries is None else entries
    if not ents:
        return {}
    c = c or W.con(key)
    out = {}
    json_by_sha = {}
    pdf_by_sha = {}
    superscript_by_sha = {}
    superscript_shas = {e['sha256'] for e in ents if e.get('pdf_text_mode') == 'superscript-separated'}
    rosters_by_sha = {}
    roster_shas = {e['sha256'] for e in ents if e.get('dated_roster') is not None}
    texts_by_sha = {}  # a catalog PDF can support many reviewed names; extract it once per raw hash
    for e in ents:
        if not all(e.get(k) for k in ('name', 'unit', 'url', 'sha256', 'quote')):
            raise SystemExit(f"{label}: entry without name/unit/url/sha256/quote: {e.get('name')}")
        if 'pdf_text_mode' in e and e['pdf_text_mode'] != 'superscript-separated':
            raise SystemExit(f"{label}: unsupported PDF text mode for {e['name']}")
        if e.get('post_source_binding'):
            json_by_sha[e['sha256']] = nih_post_source(key, e)
        if e['sha256'] not in texts_by_sha:
            texts = [r[0] for r in c.execute('select text from captures where sha256=?', (e['sha256'],))]
            for url, raw in c.execute('select url, raw_zlib from live where sha256=?', (e['sha256'],)):
                import zlib
                body = zlib.decompress(raw)
                if body.lstrip().startswith((b'{', b'[')):
                    if hashlib.sha256(body).hexdigest() != e['sha256']:
                        raise SystemExit(f"{label}: JSON source hash mismatch for {e['name']}")
                    try:
                        json_by_sha[e['sha256']] = json.loads(body)
                    except (ValueError, UnicodeError) as exc:
                        raise SystemExit(f"{label}: invalid saved JSON for {e['name']}") from exc
                elif body.startswith(b'%PDF-'):
                    # Catalog faculty lists are PDF. The raw bytes and hash are in the same live receipt;
                    # checking binary as HTML silently loses every literal professor-rank quote.
                    import subprocess
                    try:
                        pdf = subprocess.run(['pdftotext', '-raw', '-', '-'], input=body, capture_output=True, timeout=120)
                    except (FileNotFoundError, subprocess.TimeoutExpired):
                        pdf = None
                    if pdf is not None and pdf.returncode == 0:
                        text = pdf.stdout.decode('utf-8', 'replace')
                        texts.append(text)
                        if hashlib.sha256(body).hexdigest() == e['sha256']:
                            pdf_by_sha.setdefault(e['sha256'], {})[url] = text
                            if e['sha256'] in superscript_shas:
                                superscript_by_sha.setdefault(e['sha256'], {})[url] = pdf_superscript_text(body)
                            if e['sha256'] in roster_shas:
                                from appointment_rosters import illinois_graybook
                                layout = subprocess.run(['pdftotext', '-layout', '-', '-'], input=body,
                                                        capture_output=True, check=True, timeout=120)
                                rosters_by_sha.setdefault(e['sha256'], {})[url] = illinois_graybook(
                                    layout.stdout.decode('utf-8', 'replace'))
                else:
                    texts.append(W.flat(W.extract.blocks(body, 'text/html', url)))
            try:   # a JavaScript-rendered page (tools/js_render_capture.py): the stored rendered DOM, matched by its dom_sha256
                import zlib
                for url, dz in c.execute('select url, dom_zlib from js_render where dom_sha256=?', (e['sha256'],)):
                    texts.append(W.flat(W.extract.blocks(zlib.decompress(dz), 'text/html', url)))
            except Exception:   # the store has no js_render table
                pass
            texts_by_sha[e['sha256']] = texts
        texts = texts_by_sha[e['sha256']]
        if e.get('pdf_text_mode') == 'superscript-separated':
            text = (superscript_by_sha.get(e['sha256']) or {}).get(e['url'])
            if text is None:
                raise SystemExit(f"{label}: PDF text mode needs hash-verified PDF bytes at its exact source URL for {e['name']}")
            texts = [text]
        elif 'html_attribute' in e:
            from bs4 import BeautifulSoup
            attr = e['html_attribute']
            if (not isinstance(attr, dict) or attr.get('attribute') not in ('title', 'aria-label')
                    or not isinstance(attr.get('selector'), str) or not attr['selector'].strip()):
                raise SystemExit(f"{label}: invalid named HTML attribute for {e['name']}")
            raw = c.execute('select status, raw_zlib from live where url=? and sha256=?', (e['url'], e['sha256'])).fetchone()
            if raw is None:
                raw = c.execute('select http_status, raw_zlib from captures where capture_url=? and sha256=?', (e['url'], e['sha256'])).fetchone()
            if not raw or raw[0] != 200 or not raw[1] or hashlib.sha256(zlib.decompress(raw[1])).hexdigest() != e['sha256']:
                raise SystemExit(f"{label}: HTML attribute needs the exact successful original URL and byte hash for {e['name']}")
            soup = BeautifulSoup(W.body(raw[1]), 'html.parser')
            try:
                nodes = soup.select(attr['selector'])
            except Exception as exc:
                raise SystemExit(f"{label}: invalid HTML selector for {e['name']}") from exc
            if len(nodes) != 1 or not isinstance(nodes[0].get(attr['attribute']), str):
                raise SystemExit(f"{label}: HTML attribute must select exactly one original element for {e['name']}")
            texts = [nodes[0][attr['attribute']]]
        elif e['sha256'] in json_by_sha:
            # For JSON, validate original byte-bound values, never a derived capture's narration.
            node = json_by_sha[e['sha256']]
            if 'json_pointer' in e:
                try:
                    node = json_pointer(node, e['json_pointer'])
                except (KeyError, IndexError, ValueError) as exc:
                    raise SystemExit(f"{label}: invalid JSON pointer for {e['name']}") from exc
            texts = list(json_strings(node))
        elif 'json_pointer' in e:
            raise SystemExit(f"{label}: JSON pointer needs saved JSON bytes for {e['name']}")
        if not any(' '.join(t.split()).find(' '.join(e['quote'].split())) >= 0 for t in texts if t):
            raise SystemExit(f"{label}: the quote of {e['name']} is not in the stored page {e['sha256'][:12]} (re-run `profile`)")
        owned_project = independent_project_basis(key, e, c) if e.get('owned_cv_project_pi') is not None else None
        historical = historical_appointment(key, e)
        from role_observations import validate as role_observation
        role_point = role_observation(e, original_texts=texts)
        structured_point = None
        if e.get('structured_role_observation') is not None:
            from structured_role_observations import validate as structured_role_observation
            row = c.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                            (e['url'], e['sha256'])).fetchone()
            if not row or row[0] != 200 or not row[1]:
                raise SystemExit(f"{e['name']}: structured role date needs its exact successful original URL/hash")
            if row[2] != e.get('observed'):
                raise SystemExit(f"{e['name']}: structured role date retrieval must match its exact original receipt")
            raw = zlib.decompress(row[1])
            if hashlib.sha256(raw).hexdigest() != e['sha256']:
                raise SystemExit(f"{e['name']}: structured role date original hash mismatch")
            try:
                document = json.loads(raw)
            except (ValueError, UnicodeError) as exc:
                raise SystemExit(f"{e['name']}: structured role date needs original JSON") from exc
            structured_point = structured_role_observation(e, key, document=document, connection=c)
        leadership = None
        if e.get('research_group_leadership') is not None:
            from research_group_leadership import validate as research_group_leadership
            leadership = research_group_leadership(key, e, c)
        project_leadership = None
        if e.get('academic_project_leadership') is not None:
            from academic_project_leadership import validate as academic_project_leadership
            project_leadership = academic_project_leadership(key, e, c)
        academic_responsibility = None
        if e.get('academic_research_responsibility') is not None:
            from academic_research_responsibility import validate as academic_research_responsibility
            academic_responsibility = academic_research_responsibility(key, e, c)
        doctoral_mentorship = None
        if e.get('doctoral_research_mentorship') is not None:
            from korea_doctoral_mentoring import validate as doctoral_research_mentorship
            doctoral_mentorship = doctoral_research_mentorship(key, e, c)
        teaching_point = None
        if e.get('teaching_role_observation') is not None:
            from teaching_role_observations import validate as teaching_role_observation
            row = c.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                            (e['url'], e['sha256'])).fetchone()
            if not row or not row[1]:
                raise SystemExit(f"{e['name']}: teaching responsibility needs its exact live original receipt")
            teaching_point = teaching_role_observation(e, key, raw_html=zlib.decompress(row[1]),
                receipt=dict(url=e['url'], sha256=e['sha256'], status=row[0], fetched_at=row[2]))
        dated = None
        if e.get('dated_listing') is not None:
            raw = (pdf_by_sha.get(e['sha256']) or {}).get(e['url'])
            if raw is None:
                raise SystemExit(f"{e['name']}: dated listing needs hash-verified PDF bytes at its exact source URL")
            dated = dated_listing(e, raw)
        roster = None
        if e.get('dated_roster') is not None:
            if key != 'uiuc':
                raise SystemExit(f"{e['name']}: Illinois appointment roster does not establish faculty at {key}")
            rows = (rosters_by_sha.get(e['sha256']) or {}).get(e['url'])
            if rows is None:
                raise SystemExit(f"{e['name']}: dated roster needs hash-verified PDF bytes at its exact source URL")
            roster = dated_roster(e, rows)
        from qualified_professorships import validate as qualified_professorship
        qualified = qualified_professorship(key, e, c)
        out.setdefault(' '.join(toks(e['name'])), []).append(dict(unit=e['unit'], url=e['url'], sha256=e['sha256'], observed=e.get('observed') or '', quote=e['quote'],
                                                                   ladder=bool(e.get('ladder', True)), hand=True,
                                                                   **({'json_pointer': e['json_pointer']} if 'json_pointer' in e else {}),
                                                                   **({'html_attribute': e['html_attribute']} if 'html_attribute' in e else {}),
                                                                   **({'pdf_text_mode': e['pdf_text_mode']} if 'pdf_text_mode' in e else {}),
                                                                   **({'appointment_rank': e['appointment_rank']} if e.get('appointment_rank') else {}),
                                                                   **({'dated_listing': dated} if dated else {}),
                                                                   **({'dated_roster': roster} if roster else {}),
                                                                   **({'historical_appointment': historical} if historical else {}),
                                                                   **({'dated_role_observation': role_point} if role_point else {}),
                                                                   **({'structured_role_observation': structured_point} if structured_point else {}),
                                                                   **(owned_project or {}),
                                                                   **({'source_role_observation_point': e['source_role_observation_point']} if owned_project else {}),
                                                                   **({'research_group_leadership': leadership} if leadership else {}),
                                                                   **({'source_role_observation_point': e['source_role_observation_point']}
                                                                      if (leadership or {}).get('format') in {
                                                                          'korea_2022_department_handbook_named_lab_adviser_v1',
                                                                          'named_owned_historical_doctoral_group_with_academic_qualification_v1'} else {}),
                                                                   **({'academic_project_leadership': project_leadership} if project_leadership else {}),
                                                                   **({k: e[k] for k in ('physical_page', 'pdf_x_bounds_points', 'pdf_y_bounds_points')}
                                                                      if project_leadership else {}),
                                                                   **({'academic_research_responsibility': academic_responsibility,
                                                                       'source_role_observation_point': e['source_role_observation_point']}
                                                                      if academic_responsibility else {}),
                                                                   **({'doctoral_research_mentorship': doctoral_mentorship,
                                                                       'source_role_observation_point': e['source_role_observation_point']}
                                                                      if doctoral_mentorship else {}),
                                                                   **({'teaching_role_observation': teaching_point} if teaching_point else {}),
                                                                   **({'qualified_academic_professorship': qualified} if qualified else {})))
    return out


OWNED_CV_PROJECT = 'named_owned_cv_numeric_historical_project_pi_v1'
OWNED_CV_PROJECT_HTML_SHA = '84f2288052a95f0bd0bea8ba717b87ad4661bb78b9c4c1df6b6640da5d4fefef'
OWNED_CV_PROJECT_XML_SHA = '5be30d9b07205b1bc4f4759407c9b393c7b7e3d0ed001b58715654ec3e656d5d'
OWNED_CV_PROJECT_PUBLIC_SHA = '9be587f9f71105caf9584bfd73ab79c21ff73af682ac185902e3d7dc802bc508'
OWNED_CV_PROJECT_EMP_SHA = '59e75685120b1b6027775fb54dd8b1dd5842cce70764d27f526dfa81471f7c6d'


def owned_cv_project_basis(key, entry, connection=None):
    """One owned numeric CV record; grant overlap never becomes a faculty period."""
    from bs4 import BeautifulSoup

    def fail(reason):
        raise SystemExit('owned CV project PI: ' + reason)

    proof = entry.get('owned_cv_project_pi')
    fields = {'format', 'selected_person_record', 'original_WWW', 'same_account_PUBLIC',
              'same_account_EMP', 'qualification_record_quote', 'project_record_quote',
              'source_endpoint_assertions', 'responsibility_point', 'common_scoped_years'}
    if (not isinstance(proof, dict) or set(proof) != fields or proof.get('format') != OWNED_CV_PROJECT
            or key != 'cas' or entry.get('unit') != 'ISCAS'
            or entry.get('name') != 'Ernst Moritz Hahn'
            or entry.get('appointment_rank') != 'research' or entry.get('ladder') is not False
            or entry.get('url') != 'https://emhahn.de/'
            or entry.get('sha256') != OWNED_CV_PROJECT_HTML_SHA
            or entry.get('observed') != '2026-12-15T01:08:19'
            or entry.get('role') != 'PI of the project'
            or any(k in entry for k in ('historical_appointment', 'dated_listing', 'dated_roster',
                'structured_role_observation', 'start', 'end', 'periods', 'valid_from', 'valid_to',
                'employment_start', 'employment_end', 'start_date', 'end_date', 'faculty_period',
                'faculty_periods', 'appointment_start', 'appointment_end', 'qualified_academic_professorship'))
            or entry.get('years_listed') not in (None, []) or entry.get('source_year') is not None
            or entry.get('pi') is not None and (entry['pi'] != entry['name']
                or entry.get('kind') != 'independent_project_pi' or entry.get('stage2_review') is not True)):
        fail('needs its exact qualified research source subject and one bounded responsibility point')
    units = [u for u in (S.get(key).get('departments') or []) if u.get('code') == 'ISCAS']
    if len(units) != 1 or not (units[0].get('name') or '').startswith('Institute of Software'):
        fail('needs the literal scoped ISCAS charter unit')
    if (proof['selected_person_record'] != 'https://dblp.org/pid/78/6159'
            or proof['responsibility_point'] != '2016-12'
            or proof['common_scoped_years'] != [2016]
            or proof['source_endpoint_assertions'] != dict(cv_role_end='2017-10',
                self_EMP_role_end='2017-02-28', grant_end='2016-12')):
        fail('must retain both differing role endpoints and the common 2016 responsibility')
    xml = proof['original_WWW']
    if (not isinstance(xml, dict) or set(xml) != {'path', 'sha256'}
            or xml.get('sha256') != OWNED_CV_PROJECT_XML_SHA or not isinstance(xml.get('path'), str)):
        fail('needs the exact private original WWW reference')
    try:
        path = Path(xml['path']).resolve(strict=True)
        if not path.is_relative_to(P.SCRATCH.resolve()) or path.stat().st_size > 8192:
            fail('original WWW must remain a bounded immutable private source')
        raw = path.read_bytes()
    except OSError as exc:
        fail(f'original WWW cannot be read: {exc}')
    if (hashlib.sha256(raw).hexdigest() != OWNED_CV_PROJECT_XML_SHA
            or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper()):
        fail('original WWW hash differs or declares entities')
    # DBLP fragments contain HTML named-character entities in affiliation notes.
    # HTMLParser decodes these without loading a DTD or resolving external XML.
    www = BeautifulSoup(raw, 'html.parser')
    nodes = www.find_all('www', recursive=False)
    oid = '0000-0002-9348-7684'
    if (len(nodes) != 1 or nodes[0].get('key') != 'homepages/78/6159'
            or [a.get_text() for a in nodes[0].find_all('author')] != ['Ernst Moritz Hahn']
            or 'https://emhahn.de/' not in [u.get_text() for u in nodes[0].find_all('url')]
            or f'https://orcid.org/{oid}' not in [u.get_text() for u in nodes[0].find_all('url')]):
        fail('needs the selected WWW subject and literal same-owned CV/account links')
    connection = connection or W.con(key)

    def original(source, expected_url, expected_sha, expected_at):
        if (not isinstance(source, dict) or set(source) != {'url', 'sha256', 'observed'}
                or source != dict(url=expected_url, sha256=expected_sha, observed=expected_at)):
            fail('original endpoint/hash/retrieval locator differs')
        row = connection.execute('select status,raw_zlib,fetched_at from live where url=?and sha256=?',
                                 (source['url'], source['sha256'])).fetchone()
        if not row or row[0] != 200 or not row[1] or row[2] != source['observed']:
            fail('needs each exact successful original and receipt')
        try:
            raw = zlib.decompress(row[1])
        except zlib.error:
            fail('original source bytes are invalid')
        if hashlib.sha256(raw).hexdigest() != source['sha256']:
            fail('original source byte hash mismatch')
        return raw

    raw = original({k: entry[k] for k in ('url', 'sha256', 'observed')},
                   'https://emhahn.de/', OWNED_CV_PROJECT_HTML_SHA, '2026-12-15T01:08:19')
    dom = BeautifulSoup(raw, 'html.parser')
    flat = lambda node: ' '.join(node.get_text(' ', strip=True).split())
    record_text = lambda node: W.flat(W.extract.blocks(str(node).encode(), 'text/html', entry['url']))
    if dom.title is None or flat(dom.title) != entry['name'] or [flat(h) for h in dom.find_all('h1')] != [entry['name']]:
        fail('owned CV must have its exact individual title and heading')
    job_quote = proof['qualification_record_quote']
    expected_job = ('6/2013 - 10/2017: Research Associate Professor, State Key Laboratory of Computer Science, '
                    'Institute of Software, Chinese Academy of Sciences')
    jobs = [n for n in dom.find_all('li') if record_text(n) == job_quote and not n.find('li')]
    if (job_quote != expected_job or len(jobs) != 1
            or jobs[0].find_previous('h2') is None
            or flat(jobs[0].find_previous('h2')) != 'Professional Appointments'):
        fail('needs one bounded same-CV qualified ISCAS appointment record')
    title = 'Model Checking of Complex and Hybrid Stochastic Systems'
    titles = [n for n in dom.select('span.funding-title') if flat(n) == title]
    record = titles[0].find_parent('li') if len(titles) == 1 else None
    quote = ('12/2013 - 12/2016: PI of the project “' + title
             + '”, Grant No. 61350110518, 61450110461, 61550110506 of Research Fund for International Young Scientists')
    if (record is None or record.find('li') or record.find_previous('h2') is None
            or flat(record.find_previous('h2')) != 'Funding'
            or not record_text(record).startswith(quote) or proof['project_record_quote'] != quote
            or entry.get('quote') != quote or entry.get('project_identifier') != '61350110518'
            or entry.get('source_asserted_grant_period') != dict(start='2013-12', end='2016-12',
                datePrecision='month', start_quote='12/2013', end_quote='12/2016')
            or entry.get('appointment_overlap_supported_years') != [2016]
            or entry.get('source_role_observation_point') != '2016-12'
            or entry.get('dated_role_observation') != dict(kind='explicit_role_end',
                date='2016-12', precision='month', date_quote='12/2016')):
        fail('needs the exact single PI/project/grant record and its literal numeric endpoint')
    try:
        public = json.loads(original(proof['same_account_PUBLIC'], f'https://orcid.org/{oid}/public-record.json',
            OWNED_CV_PROJECT_PUBLIC_SHA, '2026-12-15T01:08:32'))
        names = public['names']
        if (public.get('displayName') != entry['name'] or names['visibility']['visibility'] != 'PUBLIC'
                or names['givenNames']['value'] != 'Ernst Moritz' or names['familyName']['value'] != 'Hahn'):
            fail('same PUBLIC account must retain the literal full subject name')
        employment = proof['same_account_EMP']
        if not isinstance(employment, dict) or set(employment) != {'url', 'sha256', 'observed', 'record_pointer'}:
            fail('needs the exact self-entered research-employment record locator')
        if employment['record_pointer'] != '/affiliationGroups/EMPLOYMENT/2/defaultAffiliation':
            fail('cannot borrow an adjacent foreign employment record')
        document = json.loads(original({k: employment[k] for k in ('url', 'sha256', 'observed')},
            f'https://orcid.org/{oid}/affiliationGroups.json', OWNED_CV_PROJECT_EMP_SHA, '2026-12-15T01:08:38'))
        job = document['affiliationGroups']['EMPLOYMENT'][2]['defaultAffiliation']
        values = {k: (job.get(k) or {}).get('value') for k in ('affiliationType', 'roleTitle', 'affiliationName', 'departmentName')}
        if (job.get('source') != oid or job.get('sourceName') != entry['name']
                or job['visibility']['visibility'] != 'PUBLIC'
                or values != dict(affiliationType='employment', roleTitle='Research Associate Professor',
                    affiliationName='Institute of Software Chinese Academy of Sciences', departmentName='Computer Science')
                or any(job['startDate'].get(k) != v for k, v in dict(year='2013', month='06', day='01').items())
                or any(job['endDate'].get(k) != v for k, v in dict(year='2017', month='02', day='28').items())):
            fail('must retain the same PUBLIC self-entered research rank and differing endpoint')
    except (ValueError, KeyError, IndexError, TypeError):
        fail('original same-account qualification records are absent or malformed')
    # Both explicit research records cover 2016, as does the closed grant.
    # Nothing here writes CO periods, a current role, home or roster calendar.
    bounds = [('2013-06', '2017-10'), ('2013-06', '2017-02'), ('2013-12', '2016-12')]
    low, high = max(x[0] for x in bounds), min(x[1] for x in bounds)
    common = list(range(max(2016, int(low[:4])), min(2026, int(high[:4])) + 1))
    if common != proof['common_scoped_years']:
        fail('the actual scoped research and PI records do not share the asserted study year')
    return {k: entry[k] for k in ('project_identifier', 'source_asserted_grant_period',
                                  'appointment_overlap_supported_years', 'owned_cv_project_pi')}


def independent_project_basis(key, entry, connection=None):
    """A person's explicit research-PI evidence, never a project-as-lab or faculty period."""
    if entry.get('owned_cv_project_pi') is not None:
        return owned_cv_project_basis(key, entry, connection)
    project = entry.get('project_identifier')
    period = entry.get('source_asserted_grant_period') or {}
    if (not isinstance(project, str) or not project.strip() or project not in entry.get('quote', '')
            or not re.search(r'\bI\s+(?:am|was|have been|served as)\s+(?:the\s+)?principal investigator\b', entry.get('quote', ''), re.I)
            or re.search(r'\bco[- ]principal investigator\b', entry.get('quote', ''), re.I)):
        raise SystemExit('independent_project_pi needs an explicit principal-investigator statement and named project identifier')
    if entry.get('historical_appointment'):
        raise SystemExit('independent_project_pi grant dates must remain separate from faculty appointment dates')
    start, end = period.get('start'), period.get('end')
    if (period.get('datePrecision') != 'month' or not all(isinstance(v, str) and re.fullmatch(r'\d{4}-\d{2}', v)
                                                       for v in (start, end)) or start > end):
        raise SystemExit('independent_project_pi needs its source-stated closed grant months')
    for label, value in [('start', start), ('end', end)]:
        literal = period.get(label + '_quote')
        match = re.fullmatch(r'([A-Za-z]+)\.?\s+(\d{4})', literal or '')
        normalized = (f'{match[2]}-{ENGLISH_MONTHS.get(match[1].lower(), 0):02d}' if match else literal)
        try:
            datetime.date.fromisoformat(value + '-01')
        except ValueError as exc:
            raise SystemExit('independent_project_pi has an invalid grant month') from exc
        if normalized != value or not isinstance(literal, str) or literal not in entry['quote']:
            raise SystemExit('independent_project_pi grant bounds must occur literally in the source quote')
    observed = re.sub(r'\D', '', entry['observed'])
    if len(observed) < 6 or end > observed[:4] + '-' + observed[4:6]:
        raise SystemExit('independent_project_pi historical grant cannot end after its source observation')
    years, role_proofs = set(), []
    for faculty in (CO.section(key).get(entry['pi']) or {}).get('periods') or []:
        first, last = faculty.get('start'), faculty.get('end')
        if not all(isinstance(v, str) and re.fullmatch(r'\d{4}(?:-\d{2})?', v) for v in (first, last)):
            continue
        low, high = max(start, first if len(first) == 7 else first + '-01'), min(end, last if len(last) == 7 else last + '-12')
        if low > high:
            continue
        evidence = [ev for ev in faculty.get('evidence') or [] if re.search(
            r'professor(?:ship)?|research(?:er| fellow| scientist)|faculty|研究员|教授', ev.get('quote', ''), re.I)]
        if not evidence:
            continue
        for ev in evidence:
            role_proofs.append(dict(ev, name=entry['pi'], unit=entry['unit'], observed=entry['observed'],
                                    ladder=False, appointment_rank=entry['appointment_rank'],
                                    historical_appointment=dict(start=first, end=last)))
        years.update(range(max(2016, int(low[:4])), min(2026, int(high[:4])) + 1))
    supplied = entry.get('appointment_overlap_supported_years')
    if (not years or not isinstance(supplied, list) or any(type(y) is not int for y in supplied)
            or sorted(set(supplied)) != sorted(years)):
        raise SystemExit('independent_project_pi needs explicit source-backed faculty/grant overlap years')
    hand_evidence(key, entries=role_proofs, label='independent project faculty-period evidence')
    return {k: entry[k] for k in ('project_identifier', 'source_asserted_grant_period', 'appointment_overlap_supported_years')}


def current_project_basis(key, entry):
    import current_project_pi
    return current_project_pi.validate(key, entry)


def reviewed_pi_basis(key):
    """Source-checked research responsibility; preserve the original appointment rank."""
    entries = [e for e in read(P.data('pi-basis-evidence.json', key), [])
               if e.get('kind') in ('own_group', 'advises_phd', 'advises_students', 'independent_project_pi', 'current_project_pi', 'academic_project_leadership',
                                    'advises_research_theses', 'academic_research_group_leadership', 'personal_research_funding_responsibility') and e.get('stage2_review') is True]
    student_proofs = []
    for e in entries:
        from fudan_named_masters_adviser_point import FORMAT as FUDAN_MASTERS
        from cuhksz_joint_lab_point import FORMAT as CUHKSZ_JOINT_LAB
        from duke_named_grant_pi_point import FORMAT as DUKE_GRANT
        from ucsb_research_directorship_point import FORMAT as UCSB_DIRECTOR
        from duke_gcb_director_end_point import FORMAT as DUKE_GCB_END
        from imperial_owned_research_point import GROUP as IMPERIAL_GROUP, FUNDING as IMPERIAL_FUNDING
        from imperial_clinical_programme_point import FORMAT as IMPERIAL_PROGRAMME
        from imperial_causal_programme_point import FORMAT as IMPERIAL_CAUSAL
        from imperial_doctoral_comentorship_point import FORMAT as IMPERIAL_MENTOR
        if e.get('kind') in ('advises_research_theses', 'academic_research_group_leadership', 'personal_research_funding_responsibility'):
            from academic_research_responsibility import THESIS, GROUP, FUNDING, HTML_FUNDING, NAMED_GROUP_HEADER
            expected_formats = {'advises_research_theses': {THESIS, FUDAN_MASTERS, IMPERIAL_MENTOR}, 'academic_research_group_leadership': {GROUP, NAMED_GROUP_HEADER, CUHKSZ_JOINT_LAB, UCSB_DIRECTOR, DUKE_GCB_END, IMPERIAL_PROGRAMME, IMPERIAL_CAUSAL, IMPERIAL_GROUP},
                                'personal_research_funding_responsibility': {FUNDING, HTML_FUNDING, DUKE_GRANT, IMPERIAL_FUNDING}}[e['kind']]
            if (e.get('academic_research_responsibility') or {}).get('format') not in expected_formats:
                raise SystemExit('qualified academic research responsibility needs its exact distinct source proof')
        if not e.get('pi') or not e.get('unit') or not e.get('role') or not e.get('observed') or not (e.get('appointment_rank') in NONLADDER_PI_RANKS
                        or e.get('appointment_rank') == 'other' and e.get('kind') == 'own_group'
                        and (e.get('qualified_academic_professorship') or e.get('research_group_leadership'))
                        or e.get('appointment_rank') == 'other' and e.get('kind') == 'academic_project_leadership'
                        and e.get('academic_project_leadership')
                        or e.get('appointment_rank') == 'other'
                        and e.get('kind') == 'academic_research_group_leadership'
                        and e.get('academic_research_responsibility')):
            raise SystemExit('pi-basis-evidence.json: a stage-2 own-group/advising review needs pi, unit, role, observed and an original non-ladder appointment_rank')
        if e['kind'] == 'independent_project_pi':
            independent_project_basis(key, e)
        elif e['kind'] == 'current_project_pi':
            current_project_basis(key, e)
        if e['kind'] == 'advises_students':
            supervisees = e.get('research_student_supervision')
            if not isinstance(supervisees, list) or not supervisees:
                raise SystemExit('advises_students requires named research-student supervision evidence')
            for student in supervisees:
                if (not isinstance(student, dict) or not isinstance(student.get('name'), str)
                        or len(student['name'].strip()) < 2
                        or student.get('role') not in ('student', 'undergraduate', 'masters', 'phd')
                        or student.get('relationship') != 'research_supervision'
                        or not student.get('observed')):
                    raise SystemExit('advises_students requires an explicit named student role and research relationship')
                name, quoted = ' '.join(toks(student['name'])), ' '.join(toks(student.get('quote', '')))
                context = student.get('research_context_quote')
                if (not name or ' ' + name + ' ' not in ' ' + quoted + ' '
                        or not isinstance(context, str)
                        or not re.search(r'\bresearch\b|\bthes(?:is|es)\b|\bdissertation\b|\bcapstone\b|研究|论文|論文', context, re.I)):
                    raise SystemExit('advises_students needs literal named research/thesis context, not course or reading supervision')
                proof = dict(student, name=e['pi'], unit=e['unit'], ladder=False, appointment_rank=e['appointment_rank'])
                student_proofs.append(proof)
                contextual = dict(proof, quote=context)
                contextual.pop('json_pointer', None)
                student_proofs.append(contextual)
    hand_evidence(key, entries=[dict(e, name=e['pi'], ladder=False) for e in entries], label='pi-basis-evidence.json')
    if student_proofs:
        hand_evidence(key, entries=student_proofs, label='pi-basis research-student evidence')
    out = collections.defaultdict(list)
    for e in entries:
        out[' '.join(toks(e['pi']))].append(e)
    return out


def _group_role_match(faculty, basis):
    if basis.get('owned_cv_project_pi') is not None:
        return (basis.get('kind') == 'independent_project_pi' and faculty['unit'] == basis['unit'] == 'ISCAS'
                and not faculty['ladder'] and faculty.get('appointment_rank') == basis['appointment_rank'] == 'research'
                and all(faculty.get(k) == basis.get(k) for k in ('owned_cv_project_pi', 'project_identifier',
                    'source_asserted_grant_period', 'appointment_overlap_supported_years', 'dated_role_observation',
                    'source_role_observation_point', 'url', 'sha256', 'quote', 'observed')))
    if basis.get('doctoral_research_mentorship') is not None:
        return (basis.get('kind') == 'advises_phd' and faculty['unit'] == basis['unit']
                and not faculty['ladder'] and faculty.get('appointment_rank') == basis['appointment_rank'] == 'teaching'
                and bool(faculty.get('doctoral_research_mentorship'))
                and all(faculty.get(k) == basis.get(k) for k in ('doctoral_research_mentorship',
                    'dated_role_observation', 'source_role_observation_point', 'url', 'sha256', 'quote', 'observed')))
    if basis.get('kind') in ('advises_research_theses', 'academic_research_group_leadership', 'personal_research_funding_responsibility'):
        return (faculty['unit'] == basis['unit'] and not faculty['ladder']
                and faculty.get('appointment_rank') == basis['appointment_rank']
                and bool(faculty.get('academic_research_responsibility'))
                and all(faculty.get(k) == basis.get(k) for k in ('academic_research_responsibility',
                    'source_role_observation_point', 'url', 'sha256', 'quote', 'observed')))
    return (faculty['unit'] == basis['unit'] and not faculty['ladder']
            and faculty.get('appointment_rank') == basis['appointment_rank']
            and (basis['appointment_rank'] != 'other'
                 or bool(faculty.get('qualified_academic_professorship'))
                 and faculty['qualified_academic_professorship'] == basis.get('qualified_academic_professorship')
                 or bool(faculty.get('research_group_leadership'))
                 and faculty['research_group_leadership'] == basis.get('research_group_leadership')
                 and (bool(faculty.get('structured_role_observation'))
                      and all(faculty.get(k) == basis.get(k) for k in (
                          'structured_role_observation', 'url', 'sha256', 'json_pointer', 'quote', 'observed'))
                      or (dict(named_owned_group_founding_with_archived_academic_role_v1='explicit_research_group_founding_record',
                               named_owned_historical_doctoral_group_with_academic_qualification_v1='explicit_research_supervision_record')
                          .get(faculty['research_group_leadership'].get('format'))
                          == (faculty.get('dated_role_observation') or {}).get('kind')
                          and faculty['research_group_leadership'].get('format') in {
                              'named_owned_group_founding_with_archived_academic_role_v1',
                              'named_owned_historical_doctoral_group_with_academic_qualification_v1'}
                          and all(faculty.get(k) == basis.get(k) for k in (
                              'dated_role_observation', 'source_role_observation_point', 'url', 'sha256', 'quote', 'observed')))
                      or (faculty['research_group_leadership'].get('format') == 'korea_2022_department_handbook_named_lab_adviser_v1'
                          and (faculty.get('dated_role_observation') or {}).get('kind') == 'institutional_snapshot'
                          and all(faculty.get(k) == basis.get(k) for k in (
                              'dated_role_observation', 'source_role_observation_point', 'url', 'sha256', 'quote', 'observed'))))
                 or basis.get('kind') == 'academic_project_leadership'
                 and bool(faculty.get('academic_project_leadership'))
                 and all(faculty.get(k) == basis.get(k) for k in ('academic_project_leadership',
                     'dated_role_observation', 'physical_page', 'pdf_x_bounds_points', 'pdf_y_bounds_points',
                     'url', 'sha256', 'quote', 'observed'))))


def candidate_identity(candidate):
    """A discovery identity, never a display-name key."""
    source = candidate.get('source')
    ids = [candidate.get('dblp')] if source == 'dblp_affiliation' else candidate.get('openalex') if source == 'openalex_rule' else None
    return (source, tuple(sorted(ids))) if ids and all(isinstance(i, str) and i for i in ids) else None


def candidate_review_identity(candidate):
    """Review scope may target a saved faculty card without creating a provider identity."""
    identity = candidate_identity(candidate)
    if identity:
        return identity
    if candidate.get('source') == 'official_profile_ladder' and not any(
            candidate.get(k) for k in ('dblp', 'openalex', 'author')):
        selector = EA.source_selector(candidate)
        if selector and selector.startswith('source-record:'):
            return candidate['source'], (selector,)
    return None


def reviewed_candidate_dispositions(key, candidates, groups):
    """Validate explicit negative reviews against one exact current candidate."""
    out = {}
    entries = [e for e in (read(P.data('cs-related-hand.json', key), []) or []) if e.get('candidate_review') is not None]
    if not entries:
        return out
    db = W.con(key)
    verified_sources, quote_entries = set(), []

    def fail(name, reason):
        raise SystemExit(f'{name}: candidate_review {reason}')

    def checked(entry, evidence):
        if not isinstance(evidence, dict) or not all(isinstance(evidence.get(k), str) and evidence[k].strip()
                                                   for k in ('url', 'sha256', 'quote', 'observed')):
            fail(entry['name'], 'needs complete saved source evidence')
        url, sha = evidence['url'], evidence['sha256']
        if (url, sha) not in verified_sources:
            raw = db.execute('select status,raw_zlib from live where url=? and sha256=?', (url, sha)).fetchone()
            if raw is None:
                raw = db.execute('select http_status,raw_zlib from captures where capture_url=? and sha256=?', (url, sha)).fetchone()
            if not raw or raw[0] != 200 or not raw[1] or hashlib.sha256(zlib.decompress(raw[1])).hexdigest() != sha:
                fail(entry['name'], 'source URL, successful capture and raw hash must agree')
            verified_sources.add((url, sha))
        ev = {k: evidence[k] for k in ('url', 'sha256', 'quote', 'observed')}
        quote_entries.append(dict(name=entry['name'], unit=entry['unit'], ladder=False, **ev))
        return ev

    for entry in entries:
        proof = entry.get('candidate_review')
        if proof is None:
            continue
        name = entry['name']
        if not isinstance(proof, dict) or proof.get('decision') not in ('excluded_scope', 'research_or_other_rank', 'not_faculty_listed', 'pending_identity_collision', 'pending_source_coverage'):
            fail(name, 'supports only explicit negative decisions or unresolved source/identity holds')
        ids, source = proof.get('ids'), proof.get('source')
        if (source not in ('dblp_affiliation', 'openalex_rule', 'official_profile_ladder') or not isinstance(ids, list) or not ids
                or not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids)):
            fail(name, 'needs a source and unique complete candidate IDs')
        selector = source, tuple(sorted(ids))
        matches = [c for c in candidates if candidate_review_identity(c) == selector and toks(c['name']) == toks(name)]
        if len(matches) != 1:
            fail(name, 'must bind exactly one current candidate by name, source and complete IDs')
        if source == 'official_profile_ladder' and (proof['decision'] != 'excluded_scope'
                or matches[0].get('source_url') != entry.get('url')
                or matches[0].get('source_sha256') != entry.get('sha256')):
            fail(name, 'source-only scope review must bind its exact original faculty card')
        if selector in out:
            fail(name, 'has duplicate or conflicting reviews for one source identity')
        if not all(isinstance(proof.get(k), str) and proof[k].strip() for k in ('why', 'identity_note')):
            fail(name, 'needs the decision and identity reasoning')
        if (not isinstance(entry.get('reviewed_by'), str) or not entry['reviewed_by'].strip()
                or not isinstance(entry.get('reviewed_on'), str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', entry['reviewed_on'])):
            fail(name, 'needs an explicit reviewer and review date')
        try:
            datetime.date.fromisoformat(entry['reviewed_on'])
        except ValueError:
            fail(name, 'needs a valid review calendar date')
        if proof['decision'] not in ('excluded_scope', 'pending_identity_collision', 'pending_source_coverage'):
            if entry.get('ladder') is not False:
                fail(name, 'cannot turn a ladder appointment into a negative rank/status decision')
            if any(g['unit'] == entry['unit'] for g in groups.get(' '.join(toks(name)), [])):
                fail(name, 'rank/status decision conflicts with independent PI-basis evidence')
        elif proof['decision'] == 'excluded_scope' and proof.get('rule') != 'R-HIER-05':
            fail(name, 'scope exclusion must name the existing R-HIER-05 rule')
        role = checked(entry, entry)
        identity = proof.get('identity_evidence')
        if not isinstance(identity, list) or not identity:
            fail(name, 'needs source-bound identity evidence')
        identity = [checked(entry, ev) for ev in identity]
        scope = checked(entry, entry.get('scope_evidence')) if proof['decision'] == 'excluded_scope' else None
        out[selector] = dict(entry=entry, proof=proof, role=role, identity=identity, scope=scope)
    for selector, review in out.items():
        peers = [r for k, r in out.items() if k != selector and toks(r['entry']['name']) == toks(review['entry']['name'])]
        own = {(e['url'], e['sha256'], e['quote']) for e in review['identity']}
        shared = {(e['url'], e['sha256'], e['quote']) for r in peers for e in r['identity']}
        if peers and not own - shared:
            fail(review['entry']['name'], 'homonyms need identity evidence specific to each source ID')
    hand_evidence(key, db, entries=quote_entries, label='candidate_review evidence')
    return out


def profile(key, name, unit, url):
    """Fetch one profile page and record faculty evidence for `name` in reviewed/cs-related-hand.json (see the module doc)."""
    c = W.con(key)
    cands = {' '.join(toks(x['name'])): x for x in read(P.data('cs-related-candidates.json', key), [])}
    names = [name] + list((cands.get(' '.join(toks(name))) or {}).get('aliases') or [])
    cen = P.data('census-faculty.json', key)
    if cen.exists():   # a census person's other spellings (a Hangul alias joined on the school's own profile id) are searched too
        doc_ = json.loads(cen.read_text())
        for x in (doc_['faculty'] if isinstance(doc_, dict) else doc_):
            if name == x['name'] or name in (x.get('aliases') or []):
                names += [n for n in [x['name']] + list(x.get('aliases') or []) if n not in names]
    pages = []
    full = url if url.startswith('http') else 'https://' + url
    host = re.sub(r'^https?://', '', full).split('/')[0]
    if S.host_use(key, host) == 'live':
        res = W.live(c, full)
        if res and res[0] == 200:
            pages.append((unit, full, res[1], datetime.date.today().isoformat().replace('-', ''), W.flat(res[2])))
    if not pages:
        rows = W.cdx_rows(c, re.sub(r'^https?://', '', full), collapse='timestamp:4')
        for r in sorted(rows, key=lambda x: x['timestamp'], reverse=True)[:3]:
            cap, st, sha, b = W.capture(c, r['timestamp'], r['original'], full, unit)
            if st == 200:
                pages.append((unit, cap, sha, r['timestamp'], W.flat(b)))
                break
    teaching = not_ladder_titles(key)
    ev = [e for e in faculty_evidence(pages, names, teaching, single_person=True) if e['ladder']]
    if not ev:
        print(json.dumps(dict(name=name, result='no professor title after the name', pages=len(pages))))
        return 1
    e = ev[0]
    ents = read(P.data('cs-related-hand.json', key), [])
    ents = [x for x in ents if not (x['name'] == name and x['url'] == e['url'])] + [dict(name=name, unit=unit, url=e['url'], sha256=e['sha256'], observed=e['observed'], quote=e['quote'], ladder=True)]
    out = P.data_w('cs-related-hand.json', key); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ents, indent=1, ensure_ascii=False))
    print(json.dumps(dict(name=name, result='recorded', quote=e['quote'], observed=e['observed'])))
    return 0


def units_by_recency(lad, centers):
    """The units whose listings prove a ladder appointment, the HOME last: centers (charter [census].center_units, e.g. the ML Center, a center is not an academic department) first, then the
    other units by the date of their latest evidence, so `departments[-1]` is the most recent academic unit (Georgia Tech owner decision 2026-11-04: the ML Center is `also`, never the home)."""
    latest = {}
    for e in lad:
        latest[e['unit']] = max(latest.get(e['unit'], ''), faculty_observed(e))
    cen = [u for u in latest if u in centers]
    return cen + sorted((u for u in latest if u not in centers), key=lambda u: latest[u])


def review(key):
    if not units_current(key):
        sys.exit(f'review refused: units-done.json is missing or older than the charter\'s [[affiliated_units]]; run `cs_related_school.py units {key}` first (Georgia Tech friction 19)')
    cands = read(P.data('cs-related-candidates.json', key), [])
    dblp = read(P.data('dblp-affiliated.json', key), {}).get('persons', [])
    census = {x['name']: x for x in read(P.data('census-faculty.json', key))['faculty']}
    pages = unit_pages(key)
    ids = read(P.data('dblp-ids.json', key), {})
    SH = oa_stats(key)
    SETTLE = list(S.field(S.get(key), 'cs_related.share_test_settles') or [])
    OBJ_METHOD = dict(S.field(S.get(key), 'cs_related.object_method_accepts') or {})   # {name = one-line reason}: hand judgment on the owner's object-or-method rule
    CENTERS = set(S.field(S.get(key), 'census.center_units') or [])
    NOT_FACULTY = S.field(S.get(key), 'cs_related.not_faculty') or {}   # {name = reason}: owner-decided non-faculty (research engineer, staff) whose listing quote a rule misread
    TEACHING = not_ladder_titles(key)
    searched = sorted({p[0] for p in pages})
    OA_MAP = {a if a.startswith('http') else 'https://openalex.org/' + a: n for n, d in (read(P.data('openalex-identity-review.json', key), {}) or {}).get('decisions', {}).items()
              if d.get('basis') == 'pinyin_unique_openalex' for a in d.get('openalex') or []}
    hand = hand_evidence(key)
    group_reviews = reviewed_pi_basis(key)
    source_aliases = CO.section(key)
    dispositions = reviewed_candidate_dispositions(key, cands, group_reviews)
    dec, adds, n = [], [], collections.Counter()
    seen = set()
    by_family_name = collections.defaultdict(list)
    scope_forms = {id(c): candidate_names(c, source_aliases) for c in cands}
    for c in cands:
        for form in scope_forms[id(c)]:
            words = gwords(form)
            by_family_name[words[-1] if words else form].append(c)
    delft_pool = [list(scope_forms[id(c_)]) for c_ in cands if c_.get('source') != SIG.KIND] + [
        [x['name'], *(x.get('aliases') or [])] for x in census.values()]   # every other person of the school (initials-only uniqueness guard)
    for c in cands:
        if c.get('source') == SIG.KIND:
            decision = SIG.exclusion(c)
            dec.append(decision)
            n[decision['decision']] += 1
            continue
        names = candidate_names(c, source_aliases)
        name_key = ' '.join(toks(c['name']))
        disposition = dispositions.get(candidate_review_identity(c))
        if disposition:
            e, proof = disposition['entry'], disposition['proof']
            if census_alias(census, names):
                raise SystemExit(f"{c['name']}: candidate_review targets an existing core census identity; reconcile the core PI first")
            review_ids = proof['ids']
            comp = (dict(dblp=review_ids, **({'dblp_window': c['dblp_window']} if 'dblp_window' in c else {}))
                    if c['source'] == 'dblp_affiliation' else dict(openalex=review_ids)
                    if c['source'] == 'openalex_rule' else dict(source_record_ids=review_ids))
            d = proof['decision']
            n[d] += 1
            dec.append(dict(name=c['name'], aliases=c.get('aliases') or [], source=c['source'], decision=d,
                            **({'source_record': c} if c['source'] == 'official_profile_ladder' else {}),
                            **({'source_id': review_ids[0]} if len(review_ids) == 1 else {'source_ids': review_ids}),
                            reason=proof['why'], cs_basis=comp,
                            faculty_evidence=[dict(unit=e['unit'], ladder=bool(e.get('ladder')),
                                                   **({'appointment_rank': e['appointment_rank']} if e.get('appointment_rank') else {}),
                                                   **disposition['role'])],
                            evidence=disposition['identity'],
                            **({'scope_evidence': disposition['scope'], 'scope_rule': proof['rule']} if disposition['scope'] else {}),
                            identity_note=proof['identity_note'], reviewed_by=e['reviewed_by'], reviewed_on=e['reviewed_on'],
                            years_listed=[], units_searched=searched))
            continue
        metadata = candidate_identity(c) is not None
        owned_review = source_aliases.get(c['name']) or {}
        owned_candidate = bool(c.get('dblp') and c['dblp'] in (owned_review.get('dblp') or [])
                               and (owned_review.get('dblp_identity_review') or {}).get('decision') == 'owned_person_identifier')
        owned_candidate |= bool(c.get('openalex') and set(c['openalex']) <= set(owned_review.get('openalex') or [])
                                and (owned_review.get('openalex_identity_review') or {}).get('decision') == 'owned_person_identifier')
        possible_sources = {}
        for form in names:
            words = gwords(form)
            possible_sources.update((id(other), other) for other in by_family_name[words[-1] if words else form])
        compatible_sources = [other for other in possible_sources.values()
                              if other is not c and any(source_name_match(names, form) for form in scope_forms[id(other)])]
        al = census_alias(census, names, c.get('dblp'), c.get('openalex'), OA_MAP,
                          identity_cfg=S.get(key).get('identity') or {}, reviewed=source_aliases) if metadata else None
        # a census row whose listing gave no rank ('other': UW's 2016-2024 Allen directory heads every card 'Faculty') and that is no PI does not
        # settle the person: the unit evidence decides, as for a person outside the census (UW 2026-11-22, Emanuel Todorov: AMATH archived listing)
        if al and not census[al].get('is_pi') and census[al].get('rank') == 'other':
            al = None
        if al and metadata and any(candidate_identity(other) not in (None, candidate_identity(c))
                                   for other in compatible_sources):
            # Literal bilingual/roster aliases establish census name forms,
            # not ownership of every same-name bibliographic record. Keep
            # ambiguous provider identities unless this exact record is owned.
            person = census[al]
            owned = source_aliases.get(al) or {}
            known_pids = set(person.get('dblp') or [])
            if (owned.get('dblp_identity_review') or {}).get('decision') == 'owned_person_identifier':
                known_pids.update(owned.get('dblp') or [])
            exact_owned = bool(c.get('dblp') and c['dblp'] in known_pids) or any(
                OA_MAP.get(author) == al for author in c.get('openalex') or [])
            exact_owned |= bool(c.get('openalex') and set(c['openalex']) <= set(owned.get('openalex') or [])
                                and (owned.get('openalex_identity_review') or {}).get('decision') == 'owned_person_identifier')
            if not exact_owned:
                al = None
        if al:
            n['census_alias'] += 1
            dec.append(dict(name=c['name'], aliases=names[1:], source=c['source'], decision='census_alias', census_name=al,
                            source_id=EA.source_selector(c),
                            reason=f'the census person {al} (source identity reconciled with the census)',
                            cs_basis=dict(dblp=[c['dblp']] if c.get('dblp') else [], openalex=c.get('openalex') or [])))
            continue
        # An affiliated-department candidate refers to its own literal census
        # roster record. Re-evaluate its computing scope below; a previous
        # admission does not turn that source observation into a new identity.
        roster = census.get(c['name']) or {}
        roster_departments = set(c.get('departments') or [])
        roster_self = (c['source'] == 'affiliated_department' and not metadata
                       and not any(c.get(field) for field in ('dblp', 'openalex', 'author', 'source_id'))
                       and bool(roster_departments)
                       and roster_departments <= set(roster.get('departments') or [])
                       and any(s.get('rank') == 'ladder'
                               and (s.get('kind') or '').split(':')[-1] in roster_departments
                               for s in roster.get('sources') or []))
        core_matches = [x['name'] for x in census.values() if x.get('is_pi')
                        and not (roster_self and x['name'] == c['name'])
                        and any(source_name_match([x['name']] + list(x.get('aliases') or []), name) for name in names)]
        competing_identity = any(
            candidate_identity(other) not in (None, candidate_identity(c))
            or (candidate_identity(other) is None
                and (other.get('source') != 'official_profile_ladder'
                     or not source_name_match(candidate_names(c), other['name'])))
            for other in compatible_sources)
        if (metadata and competing_identity and not owned_candidate) or core_matches:
            n['pending_identity_collision'] += 1
            dec.append(dict(name=c['name'], aliases=names[1:], source=c['source'], decision='pending_identity_collision',
                            source_id=EA.source_selector(c), source_record=c,
                            reason=('the display name matches existing census faculty but this discovery identity has no reviewed source or identifier binding: '
                                    + ', '.join(core_matches)) if core_matches else
                                   'distinct candidate source records have compatible faculty name spellings; resolve this source identity before PI admission',
                            cs_basis={}, faculty_evidence=[], years_listed=[], units_searched=searched))
            continue
        selector = EA.source_selector(c) or (c['source'], name_key)
        if selector in seen:
            n['duplicate_dblp_record'] += 1; continue
        seen.add(selector)
        nf = next((r for n_, r in NOT_FACULTY.items() if ' '.join(toks(n_)) == ' '.join(toks(c['name']))), None)
        if nf:
            n['not_faculty_listed'] += 1
            dec.append(dict(name=c['name'], aliases=c.get('aliases') or [], source=c['source'], decision='not_faculty_listed', reason=f'owner decision (charter [cs_related].not_faculty): {nf}', cs_basis={}, faculty_evidence=[], years_listed=[], units_searched=searched))
            continue
        N = Name(names)
        recs = [p for p in dblp if p['pid'] == c.get('dblp')] if c['source'] == 'dblp_affiliation' else []
        di = ids.get(c['name'])
        owned_profile_records = []
        owner_proof = owned_review.get('dblp_identity_review') or {}
        if (c['source'] == 'official_profile_ladder' and not (di or {}).get('pid')
                and owner_proof.get('decision') == 'owned_person_identifier'
                and owner_proof.get('official_profile_scope') is True
                and owner_proof.get('reviewed_by')
                and (owner_proof.get('primary_evidence') or owner_proof.get('evidence'))):
            owned_pids = set(owned_review.get('dblp') or [])
            owned_profile_records = [p for p in dblp if p['pid'] in owned_pids]
            if {p['pid'] for p in owned_profile_records} != owned_pids:
                owned_profile_records = []
            recs = owned_profile_records
        win = max([p.get('n_window', 0) for p in recs] or [0])
        comp = dict(dblp=[p['pid'] for p in recs], dblp_window=win, affiliation_notes=[a['text'] for p in recs for a in p['affiliations']][:4],
                    evidence=[dict(url=p['pid'], source=f'DBLP dump {P.DBLP_DUMP_FILE}', quote=next((a['text'] for a in p['affiliations']), None)) for p in recs][:2])
        undecided = None
        # A source-checked individual faculty card can establish the same ladder
        # appointment as a directory row. Its computing evidence must still be
        # a decided, evidenced person record, never a namesake candidate count.
        official_decided = bool(owned_profile_records) or (c['source'] == 'official_profile_ladder' and di and di.get('pid')
                            and di.get('basis') in {'homepage_url', 'school_affiliation', 'school_coauthors', 'unique_name', 'unique_exact_name'}
                            and all(di.get(k) for k in ('url', 'dump', 'sha256', 'quote')))
        if c['source'] == 'affiliated_department' or official_decided:  # the person's own decided DBLP record
            if owned_profile_records:
                # A source-only faculty card uses the same explicitly reviewed
                # person record as its provider-specific candidate. It cannot
                # borrow another same-name author's publication count.
                comp['dblp_basis'] = 'reviewed_source_owned_identifier'
            elif di and di.get('pid'):
                win = di.get('n_window', 0)
                comp = dict(dblp=[di['pid']], dblp_window=win, dblp_basis=di['basis'],
                            evidence=[dict(url=di['url'], source=f"DBLP dump {di['dump']}", sha256=di['sha256'], quote=di['quote'])])
            elif di and di.get('candidates_max_window', 0) == 0:
                win = 0; comp = dict(dblp=[], dblp_window=0, note=f"{di.get('candidates', 0)} DBLP persons of this name, none with a 2016-2026 record")
            else:
                undecided = ('pending_openalex', f"{(di or {}).get('candidates', '?')} DBLP persons of this name, none names the school: decide with "
                             'the OpenAlex sweep (DBLP-indexed share of the school works)')
        if c['source'] == 'affiliated_department':
            x = census[c['name']]
            src = next(s for s in x['sources'] if s.get('rank') == 'ladder')
            fac = [dict(unit=src['kind'].split(':')[-1], url=src['url'], sha256=src['sha256'], observed=src['observed'], quote=src['quote'], ladder=True)]
        else:
            # hand rows are keyed by the name the reviewer wrote, which may be an alias (Northeastern 2026-11-25: 'Miriam E. Leeser'
            # was dropped because only the canonical name was looked up)
            fac = faculty_evidence(pages, names, TEACHING)
            if any(hasattr(p[4], 'delft_rows') for p in pages):   # Delft unit rows the literal matcher cannot read (hyphen variants, initials-only rows)
                have = {(e['url'], e['quote']) for e in fac}
                fac += [e for e in delft_row_evidence(pages, names, delft_pool, TEACHING) if (e['url'], e['quote']) not in have]
            fac += [e for k in dict.fromkeys(' '.join(toks(n)) for n in names) for e in hand.get(k, [])]
        lad = [e for e in fac if e['ladder']]
        group_basis = next((e for name in names for e in group_reviews.get(' '.join(toks(name)), [])
                            if any(_group_role_match(f, e)
                                   for f in fac)), None)
        pi_fac = lad or ([f for f in fac if _group_role_match(f, group_basis)] if group_basis else [])
        if not lad and group_basis and group_basis['kind'] == 'current_project_pi':
            role_point = group_basis['faculty_role_evidence']
            pi_fac = [f for f in pi_fac if all(f.get(k) == role_point.get(k) for k in ('url', 'sha256', 'quote', 'observed'))]
        using_group = not lad and bool(pi_fac)
        basis_label = 'reviewed own-group/advising evidence' if using_group else 'professor rank'
        if using_group and group_basis['kind'] == 'academic_project_leadership':
            basis_label = 'reviewed joint academic-project leadership'
        if using_group and group_basis['kind'] == 'advises_research_theses':
            basis_label = 'reviewed qualified research-thesis advising'
            from fudan_named_masters_adviser_point import FORMAT as FUDAN_MASTERS
            if (group_basis.get('academic_research_responsibility') or {}).get('format') == FUDAN_MASTERS:
                basis_label = "reviewed explicit academic master's-adviser role"
        if using_group and group_basis['kind'] == 'academic_research_group_leadership':
            basis_label = 'reviewed qualified academic research-group leadership'
        if using_group and group_basis['kind'] == 'personal_research_funding_responsibility':
            basis_label = 'reviewed personal academic research-funding responsibility'
        if using_group:
            comp['pi_basis_review'] = {k: group_basis[k] for k in ('kind', 'url', 'sha256', 'quote', 'unit', 'appointment_rank')}
            if group_basis['kind'] == 'independent_project_pi':
                comp['pi_basis_review'].update(independent_project_basis(key, group_basis))
            elif group_basis['kind'] == 'current_project_pi':
                comp['pi_basis_review'].update(current_project_basis(key, group_basis))
            elif group_basis['kind'] == 'academic_project_leadership':
                comp['pi_basis_review']['academic_project_leadership'] = group_basis['academic_project_leadership']
            elif group_basis['kind'] in ('advises_research_theses', 'academic_research_group_leadership', 'personal_research_funding_responsibility'):
                comp['pi_basis_review']['academic_research_responsibility'] = group_basis['academic_research_responsibility']
            if group_basis.get('doctoral_research_mentorship') is not None:
                comp['pi_basis_review']['doctoral_research_mentorship'] = group_basis['doctoral_research_mentorship']
                comp['pi_basis_review']['source_role_observation_point'] = group_basis['source_role_observation_point']
        sh = None
        if SH and pi_fac:
            x = census.get(c['name']) or {}
            orcids = sorted(set(x.get('orcid') or []) | {o for p in recs for o in p.get('orcids') or []})
            if not orcids and (comp.get('dblp') or []):
                orcids = sorted({o for p in dblp if p['pid'] in comp['dblp'] for o in p.get('orcids') or []})
            fy = min([int(((e.get('historical_appointment') or {}).get('start') or faculty_observed(e))[:4]) for e in fac]
                     + ([min(x['years_listed'])] if x.get('years_listed') else []))
            sh = share_test(SH, names, orcids, fy, c.get('openalex') or [])
            comp['openalex_share'] = sh
        settles = sh and (undecided or c['source'] == 'openalex_rule' or any(N.match(n) for n in SETTLE)
                          or (sh['result'] == 'too_few_school_works') or win < MIN_DBLP)
        if sh and pi_fac and not settles:  # a DBLP-decided acceptance stands; a failing share is recorded for the owner
            if sh['result'] == 'not_computing':
                comp['share_flag'] = 'the computing-share test fails; the DBLP decision stands (owner to decide)'
            sh = None
        if sh and pi_fac:
            why_s = f"{sh['dblp_indexed']} of {sh['school_works']} school works DBLP-indexed (share {sh['share']:.2f}; {len(sh['ids'])} OpenAlex author ids)"
            if sh['result'] == 'computing':
                d = 'accepted'; why = f'faculty ({pi_fac[0]["unit"]} listing, {basis_label}); computing-share test passes: ' + why_s
            elif sh['result'] == 'not_computing':
                d = 'faculty_not_computing'; why = f'faculty ({pi_fac[0]["unit"]}); computing-share test fails: ' + why_s
            elif undecided or not comp.get('dblp'):
                d = 'too_few_school_works'; why = f'faculty ({pi_fac[0]["unit"]}); fewer than {SHARE_MIN_N} school works and no pass, no decided DBLP record: ' + why_s
            elif win >= MIN_DBLP:  # too few school works to measure: the decided DBLP record stands
                d = 'accepted'; why = f'faculty ({pi_fac[0]["unit"]} listing, {basis_label}) with {win} DBLP records 2016-2026; share test cannot measure (' + why_s + ')'
            else:
                d = 'faculty_not_computing'; why = f'faculty ({pi_fac[0]["unit"]}), {win} DBLP records 2016-2026 (< {MIN_DBLP}); share test cannot measure (' + why_s + ')'
        elif undecided:
            d, why = undecided
        elif using_group and c['source'] == 'openalex_rule':
            d = 'pending_openalex'; why = 'source-verified non-ladder PI basis; computing-share test pending school works'
        elif c['source'] == 'openalex_rule' and fac:
            d = 'research_or_other_rank'; why = 'listed by a searched unit only with a research, adjunct, clinical or emeritus title'
        elif pi_fac and win >= MIN_DBLP:
            record_basis = 'in the decided person record' if comp.get('dblp_basis') else 'naming the school'
            d = 'accepted'; why = f'faculty ({pi_fac[0]["unit"]} listing, {basis_label}) with {win} DBLP records 2016-2026 {record_basis}'
        elif pi_fac:
            d = 'faculty_not_computing'; why = f'faculty ({pi_fac[0]["unit"]}), {win} DBLP records 2016-2026 (< {MIN_DBLP})'
        elif fac:
            d = 'research_or_other_rank'; why = 'listed by a searched unit only with a research, adjunct, clinical or emeritus title'
        else:
            # A missing match proves nothing when even one directory capture is a
            # shell, a year is absent, or a paged listing is incomplete. The unit
            # fetch checks URLs, not source completeness. Require an individual
            # reviewed exclusion before treating absence as a negative decision.
            d = 'pending_source_coverage'; why = f'no faculty evidence in the collected pages of {", ".join(searched)}; directory coverage and pagination require review before exclusion'
        om = next((OBJ_METHOD[nm_] for nm_ in names if nm_ in OBJ_METHOD), None)
        if om and pi_fac and d in ('faculty_not_computing', 'too_few_school_works'):   # owner rule 10-28 (computing as object or method) judged by hand: the venue-share test is only a proxy
            d = 'accepted'; why = f'faculty ({pi_fac[0]["unit"]} listing, {basis_label}); computing as object or method, reviewed by hand (the share test was: {why}): {om}'
            comp['object_method_review'] = om
        measurement = comp.get('openalex_share')
        if c['source'] == 'openalex_rule' and measurement and not set(c.get('openalex') or []) <= set(measurement['ids']):
            d = 'pending_identity_collision'
            why = 'the computing-share measurement excluded this exact discovery author ID; another same-name author cannot settle its faculty association'
        n[d] += 1
        year_evidence = pi_fac if d == 'accepted' else fac
        row = dict(name=c['name'], aliases=names[1:], source=c['source'], decision=d, reason=why, cs_basis=comp,
                   faculty_evidence=sorted(fac, key=faculty_observed)[:3] + (sorted(fac, key=faculty_observed)[-1:] if len(fac) > 3 else []),
                   years_listed=sorted({int(faculty_observed(e)[:4]) for e in year_evidence if not e.get('historical_appointment')}), units_searched=searched)
        if EA.source_selector(c):
            row.update(source_id=EA.source_selector(c), source_record=c)
        if not SH:
            row['provisional'] = 'computing share pending the OpenAlex sweep (DBLP-indexed share of school works >= 20%)'
        dec.append(row)
        if d == 'accepted' and c['source'] != 'affiliated_department':
            # Census scope is not a person-identifier review. Honor the same
            # charter predicate as stage 5 before exporting a proposed DBLP id.
            bound_dblp = comp['dblp'][:1] if identity_binds(S.get(key).get('identity') or {}, c['name'],
                row['aliases'], comp.get('dblp_basis') or 'school_affiliation') else []
            first, last = pi_fac[0], sorted(pi_fac, key=faculty_observed)[-1]
            basis = group_basis if using_group else first
            basis_role = 'professor title on the unit faculty listing'
            if using_group:
                basis_role = group_basis['role']
            elif basis.get('historical_appointment'):
                basis_role = 'source-stated historical faculty appointment'
            elif basis.get('dated_listing'):
                basis_role = ('Reader' if basis['dated_listing']['heading'] == 'READERS' else 'Professor') + ' on the dated officer listing'
            elif basis.get('dated_roster'):
                basis_role = 'professor title on the dated academic appointment roster'
            adds.append(dict(name=c['name'], aliases=row['aliases'], collection_person_id=f'{key}_fac_' + census_slug(c['name']),
                             dblp=bound_dblp, rank=group_basis['appointment_rank'] if using_group else 'ladder', title_as_listed=last['quote'], departments=units_by_recency(pi_fac, CENTERS),
                             years_listed=row['years_listed'], sources=[dict(url=e['url'], sha256=e['sha256'], quote=e['quote'], kind=f"{'historical_appointment' if e.get('historical_appointment') else 'unit_listing'}:{e['unit']}",
                                                                          observed=faculty_observed(e), **dated_source_fields(e)) for e in sorted(pi_fac, key=faculty_observed)],
                             is_pi=True, pi_basis=dict(kind=group_basis['kind'] if using_group else 'ladder_faculty', url=basis['url'], sha256=basis['sha256'], quote=basis['quote'], observed=faculty_observed(basis),
                                                       role=basis_role,
                                                       **(independent_project_basis(key, basis) if using_group and basis['kind'] == 'independent_project_pi' else {}),
                                                       **(current_project_basis(key, basis) if using_group and basis['kind'] == 'current_project_pi' else {}),
                                                       **({'academic_project_leadership': basis['academic_project_leadership']}
                                                          if using_group and basis['kind'] == 'academic_project_leadership' else {}),
                                                       **({'academic_research_responsibility': basis['academic_research_responsibility'],
                                                           'source_role_observation_point': basis['source_role_observation_point']}
                                                          if using_group and basis['kind'] in ('advises_research_theses',
                                                              'academic_research_group_leadership',
                                                              'personal_research_funding_responsibility') else {}),
                                                       **dated_source_fields(basis),
                                                       **({'doctoral_research_mentorship': basis['doctoral_research_mentorship'],
                                                           'source_role_observation_point': basis['source_role_observation_point']}
                                                          if using_group and basis.get('doctoral_research_mentorship') else {}),
                                                       **({'historical_appointment': basis['historical_appointment']} if basis.get('historical_appointment') else {}),
                                                       cs_related=dict(dblp=comp['dblp'], dblp_window=win, openalex=(comp.get('openalex_share') or {}).get('ids'),
                                                                                 share=(comp.get('openalex_share') or {}).get('share'))),
                             lab_units=[], added=f'cs_related_review_{TODAY.replace("-", "")}'))
    doc = dict(school=key, reviewed=TODAY, rule=__doc__.split('\nusage')[0], min_dblp=MIN_DBLP, share_test=dict(min_dblp_indexed=SHARE_MIN_CS, min_share=SHARE_MIN,
               min_works_for_negative=SHARE_MIN_N, applied=bool(SH)), units_searched=searched, counts=dict(n), decisions=dec)
    P.data_w('cs-related-review.json', key).write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    # rows a reviewer added by hand (`reviewed_by`, e.g. UW 2026-11-22: Allen adjuncts by home-unit rank, departed professors by dated archived
    # profiles whose listing card says only 'Faculty') are not this review's output: carry them over unless the review now adds the same person
    mine = {' '.join(toks(a['name'])) for a in adds}
    kept = [x for x in read(P.data('census-additions.json', key), []) or []
            if isinstance(x.get('reviewed_by'), str) and x['reviewed_by'].strip() and ' '.join(toks(x['name'])) not in mine]
    P.data_w('census-additions.json', key).write_text(json.dumps(adds + kept, indent=1, ensure_ascii=False))
    print(json.dumps(dict(decisions=len(dec), additions=len(adds), hand_rows_kept=len(kept), **n)))


if __name__ == '__main__':
    if sys.argv[1] == 'units-check':
        sys.exit(0 if units_current(sys.argv[2]) else 1)
    if sys.argv[1] == 'profile':
        sys.exit(profile(*sys.argv[2:6]))
    {'candidates': candidates, 'units': units, 'review': review}[sys.argv[1]](sys.argv[2])
