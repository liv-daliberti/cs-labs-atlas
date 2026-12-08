"""Listing histories of the units whose professors the census admitted from one current list (protocol stage 4; ETH 2026-11-25).

The census additions (accepted CS-related professors of other units) carry one dated source, so their window was one year. The owner rules: a dated
same-year listing proves a year, affiliation-based lower bounds do not, and D-0080 bridges only department-wide capture gaps. This reads each unit's
professor-list pages in the Wayback Machine for 2016-2025 (the pages cited by the additions' own sources, plus the unit host's professor/faculty
pages found in the CDX), keeps for each year the capture that names most of the unit's PIs, and records every PI named in it as a dated listing
year (url, sha256, verbatim quote). A year in which the unit has no 200 capture at all is a department-wide capture gap: a PI named before and after
it is bridged (D-0080), with the CDX coverage evidence stored once per unit-year.

  unit_history_school.py <key> fetch [--units A,B]     Wayback pages -> captures store; writes hierarchy/<key>/reviewed/unit-history.json
  unit_history_school.py <key> apply                   folds unit-history.json into census-additions.json (sources + years_listed; never removes one)
  unit_history_school.py <key> cards [--units A,B] [--reviewed DIR]     the same record from the list pages named in reviewed/unit-history-sources.json (NTU 2026-12-07):
                                                       several pages may make up one year's list, and a person is named only by an own card (see `card_of`)
usage: nice unit_history_school.py ethz fetch
"""
import collections, itertools, json, re, sys, unicodedata
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P  # noqa: E402
import school_web as W  # noqa: E402

YEARS = range(2016, 2026)
LIST_PATH = re.compile(r'professor|faculty|people|personen|who-is-who|persons|team|mitarbeit', re.I)


def fold(s):
    """Accent-fold one character at a time, so the folded text keeps the length and positions of the original (quotes are cut from the original)."""
    out = []
    for ch in str(s or ''):
        d = ''.join(c for c in unicodedata.normalize('NFKD', ch) if not unicodedata.combining(c))
        out.append((d[:1] or ch).lower() if d else ch.lower())
    return ''.join(out)


def name_forms(name, aliases=()):
    """[(family, first given)] folded forms of a person's names."""
    out = []
    for n in [name, *aliases]:
        t = [w for w in re.sub(r"[^\w\s.-]", ' ', fold(n)).replace('.', ' ').split() if len(w) > 1]
        if len(t) >= 2:
            out.append((t[-1], t[0]))
    return out


def find_name(text, forms):
    """The verbatim stretch of `text` that names a person ('Surname, Given' or 'Given Surname'), or None. Accent-insensitive; the quote keeps the page's characters."""
    ft = fold(text)
    for fam, giv in forms:
        for pat in (rf'\b{re.escape(fam)}\b.{{0,3}},?\s{{0,3}}{re.escape(giv)}', rf'\b{re.escape(giv)}\w*\s+(?:\w+\s+){{0,2}}{re.escape(fam)}\b'):
            m = re.search(pat, ft)
            if m:
                return ' '.join(text[max(0, m.start() - 20):m.end() + 40].split())
    return None


def units_of(key):
    """{unit code: {'pis': {name: forms}, 'urls': set of the additions' own unit-listing urls}} from census-additions.json."""
    adds = json.loads(P.data('census-additions.json', key).read_text())
    out = collections.defaultdict(lambda: dict(pis={}, urls=set()))
    for x in adds:
        if not x.get('is_pi'):
            continue
        code = (x.get('departments') or ['ETH'])[-1]
        u = out[code]
        u['pis'][x['name']] = name_forms(x['name'], x.get('aliases') or [])
        for s in x.get('sources') or []:
            if str(s.get('kind', '')).startswith('unit_listing') and s.get('url'):
                u['urls'].add(re.sub(r'^https?://(?:web\.archive\.org/web/\d+(?:id_)?/)?', '', s['url']))
    for code, u in out.items():   # only the unit's own list pages: not Board notices, news items or other institutions' pages
        u['urls'] = {x for x in u['urls'] if re.match(r'^[\w.-]*ethz\.ch/', x) and re.search(r'who-is-who/\w+\.html|/people/|/professors|/faculty', x) and 'news' not in x and 'retired' not in x}
        if code not in ('ETH', 'INFK', 'ITET'):
            u['urls'].add(f'ethz.ch/en/the-eth-zurich/organisation/who-is-who/{code.lower()}.html')
    return {k: v for k, v in out.items() if k not in ('ETH', 'INFK', 'ITET')}   # INFK and ITET have their own listing rows (stage 1)


STEMS = ['/people', '/the-department/people', '/department/people', '/en/department/people', '/the-department/professors', '/professors']
UNIT_HOSTS = {'EAPS': ['erdw.ethz.ch', 'eaps.ethz.ch']}   # other units: <code>.ethz.ch


def candidates(c, unit_urls, code=None):
    """{year: [(timestamp, original)]} of 200 captures of the unit's list pages (their own urls and the professor/faculty pages of their hosts)."""
    by_year = collections.defaultdict(list)
    hosts = {urlsplit('https://' + u).hostname for u in unit_urls} | set(UNIT_HOSTS.get(code, [f'{code.lower()}.ethz.ch'] if code else []))
    for u in sorted(unit_urls):
        for r in W.cdx_rows(c, u, frm='2016', to='2025', collapse='timestamp:6'):
            by_year[int(r['timestamp'][:4])].append((r['timestamp'], r['original'], u))
    for h in sorted(hosts):   # narrow prefix queries (a whole-host prefix is too heavy for the shared lane): the people/professor sections of the unit host
        if not h or h == 'ethz.ch':
            continue
        for stem in STEMS:
            for r in W.cdx_rows(c, h + stem, exact=False, frm='2016', to='2025', collapse='urlkey')[:400]:
                if re.search(r'professor|faculty|people|personen', urlsplit(r['original']).path, re.I) and not re.search(r'\.(?:pdf|jpg|png|css|js)$', r['original'], re.I):
                    by_year[int(r['timestamp'][:4])].append((r['timestamp'], r['original'], h))
    return by_year


def fetch(key, only=None):
    c = W.con(key)
    out_path = P.data('cs-related-hand.json', key).parent / 'unit-history.json'
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    for code, u in sorted(units_of(key).items()):
        if only and code not in only:
            continue
        pis = u['pis']
        cand = candidates(c, u['urls'], code)
        rec = dict(urls=sorted(u['urls']), pis=sorted(pis), cdx_captures_by_year={str(y): len(v) for y, v in sorted(cand.items())}, years={}, listed={})
        for y in YEARS:
            best = None
            for ts, orig, via in sorted(cand.get(y, []), key=lambda t: abs(int(t[0][4:6]) - 7))[:4]:   # nearest July first, at most four fetches a year
                try:
                    cap, st, sha, blocks = W.capture(c, ts, orig, via, f'unit:{code}')
                except RuntimeError as e:   # the shared Wayback clock is cooling down after a 429
                    if 'cooling down' in str(e):
                        print(json.dumps(dict(unit=code, year=y, pending='wayback cooling down')), flush=True)
                        continue
                    raise
                if st != 200:
                    continue
                text = W.flat(blocks)
                hits = {n: q for n, f in pis.items() if (q := find_name(text, f))}
                if best is None or len(hits) > len(best[3]):
                    best = (cap, sha, ts, hits)
            if best and best[3]:
                cap, sha, ts, hits = best
                rec['years'][str(y)] = dict(url=cap, sha256=sha, timestamp=ts, pis_named=len(hits))
                for n, q in hits.items():
                    rec['listed'].setdefault(n, {})[str(y)] = dict(url=cap, sha256=sha, quote=q, observed=ts[:8], kind=f'unit_listing:{code}')
        out[code] = rec
        out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False))
        print(json.dumps(dict(unit=code, pis=len(pis), years_with_a_list=sorted(rec['years']), pis_with_history=len(rec['listed']))), flush=True)


HONORIFIC = re.compile(r'^(?:(?:(?:nanyang\s+)?(?:assoc(?:iate)?|asst|assistant)?\.?\s*prof(?:essor)?|dr|mr|ms|mrs)\b\.?\s*'
                       r'|(?:er|ar)(?:\.\s*|\s+(?=(?:dr|prof|assoc|asst)\b)))+(?:\(dr\)\s*)?', re.I)   # 'Er' and 'Ar' are also surnames: titles only as 'Er.' or before another title
PROFESSOR = re.compile(r'\bprof(?:essors?)?\b', re.I)
NOT_LADDER = re.compile(r'\b(?:adjunct|visiting|emerit\w+|honorary|courtesy|research (?:assistant |associate )?prof\w*|teaching|practice|lecturer|fellow|postdoc\w*)\b', re.I)
NEXT_PERSON = re.compile(r'(?:(?:assoc|asst)\.?\s+)?prof\b\.?\s+[^\W\d_]', re.I)   # 'Assoc Prof Tan ...' under a name is the next card, not a rank
OFFICE = re.compile(r'(?:(?:associate|assistant|deputy|vice|acting|interim)[ -]+)*(?:chair|dean|head|director|president|provost)\b', re.I)


def joined_orders(name):
    """Every word order of a name with the spaces and punctuation removed: 'GUAN Yong Liang', 'Yong Liang Guan' and 'Guan Yong-Liang' share one."""
    t = [w for w in re.split(r'[^a-z]+', fold(name)) if w]
    return {''.join(p) for p in itertools.permutations(t)} if 2 <= len(t) <= 6 else set()


def initials_fit(name, card):
    """'Ali I. Maswood' fits 'Ali Iftekhar Maswood': every full word of the name is on the card (two or more), and the card's other words are spelled by
    the name's initials, one each and none left over."""
    words, other = [w for w in re.split(r'[^a-z]+', fold(name)) if w], [w for w in re.split(r'[^a-z]+', fold(card)) if w]
    full, initials = [w for w in words if len(w) > 1], [w for w in words if len(w) == 1]
    if len(full) < 2 or not initials:
        return False
    for w in full:
        if w not in other:
            return False
        other.remove(w)
    return sorted(initials) == sorted(w[0] for w in other)


SECTION = re.compile(r'^(?:full |associate |assistant |nanyang assistant |adjunct |visiting |emeritus |research |courtesy |senior )*(?:professors?|lecturers?|faculty|fellows?)$', re.I)


def under_headings(texts):
    """A list whose ranks are section headings ('Associate Professor', 'Adjunct Faculty'), one name a line: [(name line, its heading)]."""
    head, out = None, []
    for t in texts:
        if SECTION.match(t.strip(' :\u200b')):
            head = t.strip(' :\u200b')
        elif head:
            out.append((t, head))
    return out


def section_card(texts, orders, names=()):
    """(quote, heading) of the one line that names a person under a ladder professor heading; a role in brackets after the name is allowed. None when the
    person is on no line, on two, or under an adjunct, visiting, emeritus, courtesy, research or lecturer heading."""
    hits = []
    for t, head in under_headings(texts):
        bare = re.sub(r'\s*\([^)]*\)\s*$', '', HONORIFIC.sub('', t)).strip(' ,\u200b')
        if len(bare) <= 60 and (''.join(w for w in re.split(r'[^a-z]+', fold(bare)) if w) in orders or any(initials_fit(n, bare) for n in names)):
            hits.append((t, head))
    return hits[0] if len(hits) == 1 and PROFESSOR.search(hits[0][1]) and not NOT_LADDER.search(hits[0][1]) else None


def card_of(texts, orders, page_rank=None, names=()):
    """The quote of the one faculty card that names a person: a text block that is the whole name (an honorific before it is allowed) whose own rank
    (the honorific, the next two blocks, or the rank the page lists) is a professor rank and not adjunct, visiting, emeritus, courtesy, research or
    teaching. None without such a card, or with more than one (a namesake on the same list decides nothing). A page that shows its officers above the
    list repeats a card: the same name line with the same office under it ('Associate Chair, Faculty') is one person, not two."""
    hits, seen = [], set()
    for i, t in enumerate(texts):
        bare = HONORIFIC.sub('', t).strip(' ,')
        if len(bare) > 60 or not (''.join(w for w in re.split(r'[^a-z]+', fold(bare)) if w) in orders or any(initials_fit(n, bare) for n in names)):
            continue
        near = [x for x in texts[i + 1:i + 3] if (len(x) < 130 or re.match(r'\W*(?:\w+\W+){0,3}professor\b', x, re.I)) and not re.search(r'\S@\S+\.\w', x)
                and not re.match(r'(?:phone|office|email|profile|research interests)\b', x, re.I) and not NEXT_PERSON.match(x)]   # a biography line is no rank
        rank = next((x for x in near if PROFESSOR.search(x) or NOT_LADDER.search(x)), None)
        if not rank and bare == t.strip(' ,') and 'Appointments:' in (k := texts[i + 1:i + 4]):   # a card without a title gives its rank under 'Appointments:' (name, unit, biography, then that line)
            rank = next((x for x in texts[i + 2 + k.index('Appointments:'):][:1] if PROFESSOR.search(x) or NOT_LADDER.search(x)), None)
        if NOT_LADDER.search(t) or (rank and NOT_LADDER.search(re.sub(r'\([^)]*\)', '', rank).split(',')[0])):   # '(NRF Fellow)' after a professor rank is an award
            continue
        same = tuple(' '.join(fold(x).strip(' \u200b').split()) for x in (bare, *texts[i + 1:i + 2]))   # 'Associate Professor Xu Hong' among the officers is 'XU Hong' in the list
        if OFFICE.match(same[-1]) and same in seen:
            continue
        seen.add(same)
        if rank and PROFESSOR.search(rank):
            hits.append(t + ' ' + rank if texts[i + 1] == rank else t)
        elif PROFESSOR.search(t[:len(t) - len(bare)]) or page_rank:
            hits.append(t)
    return hits[0] if len(hits) == 1 else None


def reviewed_dir(key, base=None):
    """The folder of the reviewed files: a worktree names its own with --reviewed (atlas_paths points a worktree at main's files)."""
    return Path(base) if base else P.data('cs-related-hand.json', key).parent


def cards(key, only=None, base=None):
    """unit-history.json from the pages of reviewed/unit-history-sources.json: {unit: {group: [{url, rank? (the page lists one rank), headings? (ranks are section headings), not_list? (an officers' or staff page: it names people but is not the faculty list, so it fills no gap year), from?, to?}]}}. A group is one list of people
    (a division, or a school); each year takes, per page, the capture nearest July that names most PIs, and a year's list is the union of its pages."""
    c = W.con(key)
    base = reviewed_dir(key, base)
    src, out_path = json.loads((base / 'unit-history-sources.json').read_text()), base / 'unit-history.json'
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    adds = [x for x in json.loads((base / 'census-additions.json').read_text()) if x.get('is_pi')]
    built = P.data('pis.json', key)
    names = {p['pi']: p.get('names') or [] for p in (lambda d: d if isinstance(d, list) else d['pis'])(json.loads(built.read_text()))} if built.exists() else {}
    forms = {x['name']: set().union(*[joined_orders(n) for n in {x['name'], *(x.get('aliases') or []), *names.get(x['name'], [])}]) for x in adds}
    owners = collections.Counter(o for f in forms.values() for o in f)
    forms = {n: {o for o in f if owners[o] == 1} for n, f in forms.items()}   # a name two PIs share decides nothing
    spelled = {x['name']: sorted({x['name'], *(x.get('aliases') or []), *names.get(x['name'], [])}) for x in adds}
    for code, groups in sorted(src.items()):
        if only and code not in only:
            continue
        pis = {x['name'] for x in adds if code in (x.get('departments') or [])}
        unit = dict(urls=sorted({g['url'] for L in groups.values() for g in L if not g.get('not_list')}), pis=sorted(pis), groups={}, listed={})
        for group, pages in sorted(groups.items()):
            rec = dict(urls=sorted(g['url'] for g in pages if not g.get('not_list')), cdx_captures_by_year={}, years={}, listed={})
            for y in YEARS:
                total = 0
                for g in pages:
                    if not int(g.get('from', 2016)) <= y <= int(g.get('to', 2025)):
                        continue
                    caps = W.cdx_rows(c, g['url'], frm=str(y), to=str(y), collapse='digest')
                    total += 0 if g.get('not_list') else len(caps); best = None
                    for r in sorted(caps, key=lambda r: abs(int(r['timestamp'][4:6]) - 7))[:3]:
                        cap, st, sha, blocks = W.capture(c, r['timestamp'], r['original'], g['url'], f'unit:{code}')
                        if st != 200:
                            continue
                        texts, flat = [' '.join(t.split()) for _, t in blocks if t.strip()], W.flat(blocks)
                        if g.get('headings'):
                            found = {n: r_ for n in pis if (r_ := section_card(texts, forms[n], spelled[n]))}
                        else:
                            found = {n: (q, g.get('rank')) for n in pis if (q := card_of(texts, forms[n], g.get('rank'), spelled[n]))}
                        hits = {n: q for n, q in found.items() if q[0] in flat}
                        if best is None or len(hits) > len(best[3]):
                            best = (cap, sha, r['timestamp'], hits)
                        if len(best[3]) >= 3:
                            break
                    if best and best[3]:
                        rec['years'].setdefault(str(y), []).append(dict(url=best[0], sha256=best[1], timestamp=best[2], pis_named=len(best[3])))
                        for n, (q, rank) in best[3].items():
                            e = dict(url=best[0], sha256=best[1], quote=q, observed=best[2][:8], kind=f'unit_listing:{code}')
                            if rank:
                                e['list'] = rank
                            rec['listed'].setdefault(n, {}).setdefault(str(y), e)
                rec['cdx_captures_by_year'][str(y)] = total
            for n in rec['listed']:
                for y, e in {**bridged(rec, n), **{int(y): e for y, e in rec['listed'][n].items()}}.items():
                    unit['listed'].setdefault(n, {}).setdefault(str(y), e)
            rec['listed'] = dict(sorted(rec['listed'].items()))
            unit['groups'][group] = rec
        unit['cdx_captures_by_year'] = {str(y): sum(r['cdx_captures_by_year'][str(y)] for r in unit['groups'].values()) for y in YEARS}
        unit['listed'] = dict(sorted(unit['listed'].items()))
        out[code] = unit
        out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False))
        print(json.dumps(dict(unit=code, pis=len(pis), pis_with_history=len(unit['listed']), pi_years=sum(len(v) for v in unit['listed'].values()))), flush=True)


def bridged(rec, name):
    """D-0080 per unit: {year: evidence} for the years with no 200 capture of the unit's pages at all, between two years the PI is named."""
    ys = sorted(int(y) for y in rec['listed'].get(name, {}))
    out = {}
    if len(ys) < 2:
        return out
    for y in range(ys[0] + 1, ys[-1]):
        if y not in ys and not rec['cdx_captures_by_year'].get(str(y)):
            out[y] = dict(url='; '.join(rec['urls'])[:300], sha256='0' * 64, kind='interpolated_department_gap', observed=f'{y}0701',
                          quote=f'{name}: no archived 200 capture of the unit listing pages for {y} (CDX: 0 captures); named in {ys[0]} and {ys[-1]}')
    return out


def apply(key, base=None):
    hist = json.loads((reviewed_dir(key, base) / 'unit-history.json').read_text())
    fa = reviewed_dir(key, base) / 'census-additions.json'
    text = fa.read_text()
    adds = json.loads(text)
    indent = len(text.split('\n', 2)[1]) - len(text.split('\n', 2)[1].lstrip()) if '\n' in text.strip() else 1   # the file keeps its own spacing
    n = collections.Counter()
    for x in adds:
        if not x.get('is_pi'):
            continue
        new = {}
        for code in x.get('departments') or ['ETH']:   # a joint appointment is listed by either unit
            rec = hist.get(code) or {}
            if rec:
                for y, e in {**bridged(rec, x['name']), **{int(y): e for y, e in (rec['listed'].get(x['name']) or {}).items()}}.items():
                    if e.get('kind') == 'interpolated_department_gap' and x['name'] not in e['quote']:
                        e = dict(e, quote=f"{x['name']}: {e['quote']}")   # the build counts a dated source only when its quote names the person (D-0080 years too)
                    new.setdefault(y, e)
        ended = [h for q in x.get('sources') or [] if (h := q.get('historical_appointment')) and h.get('end')]
        if ended:   # a list kept after a stated end is stale: it proves no year outside the stated appointment
            new = {y: e for y, e in new.items() if any(int(str(h.get('start') or y)[:4]) <= y <= int(str(h['end'])[:4]) for h in ended)}
        if not new:
            continue
        words = [w for w in re.split(r'[^a-z]+', fold(x['name'])) if len(w) > 1]
        have = {int(str(s.get('observed'))[:4]) for s in x.get('sources') or [] if s.get('observed') and str(s.get('kind', 'unit_listing')).startswith(('unit_listing', 'interpolated'))
                and (str(s.get('kind', '')).startswith('interpolated') or all(w in fold(s.get('quote') or '') for w in words))}
        for y, e in sorted(new.items()):
            if y not in have and e not in x.get('sources', []):   # a topic source, or a biography sentence that does not name the person, is no listing of that year
                x.setdefault('sources', []).append(e); n['years'] += 1
        x['years_listed'] = sorted(set(x.get('years_listed') or []) | set(new))
        n['pis'] += bool(new)
    fa.write_text(json.dumps(adds, indent=indent, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''))
    print(json.dumps(dict(n)))


if __name__ == '__main__':
    k, cmd = sys.argv[1], sys.argv[2]
    units = set(sys.argv[sys.argv.index('--units') + 1].split(',')) if '--units' in sys.argv else None
    where = sys.argv[sys.argv.index('--reviewed') + 1] if '--reviewed' in sys.argv else None
    if cmd == 'cards':
        cards(k, units, where)
    elif cmd == 'fetch':
        fetch(k, units)
    else:
        apply(k, where)
