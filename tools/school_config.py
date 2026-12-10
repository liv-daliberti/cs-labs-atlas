"""The school charters (schools/<key>.toml): one place every stage tool learns a school from (protocol stage 0).

Python   import school_config as S
         S.keys()              every configured school, in `order` (TEMPLATE excluded)
         S.released()          the released schools (status = "released"); atlas_paths.SCHOOL_IDS is the same list
         S.get('michigan')     the parsed charter (dict)
         S.inst_ids(k)         lineage institution ids (['I27837315']); S.inst(k) the primary one
         S.sweep_ids(k)        lineage + related ids (what the OpenAlex sweep filters on)
         S.aff(k)              the affiliation regex (str); S.aff_rx(k) compiled, case-insensitive
         S.evidence_source(k)  'json' (default) or 'store': where the school's reviewed decisions are written (docs/EVIDENCE-STORE.md)
         S.short_names(), S.full_names(), S.computing(k), S.dblp_sweep(k), S.own_units(k)
CLI      school_config.py --check [key ...]     validate charters: required fields, ids, regex and its test cases
         school_config.py <key> [dotted.field]  print a charter or one field (JSON)

TOML is read with tomllib (3.11+) or tomli (the 3.10 env). Every charter field is documented in schools/TEMPLATE.toml.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_paths as P  # noqa: E402

try:
    import tomllib as _toml
except ImportError:  # Python 3.10
    import tomli as _toml

DIR = P.SCHOOL_CONFIGS
REQUIRED = ['key', 'name', 'short', 'status', 'order', 'ids.openalex', 'ids.ror', 'affiliation.regex']
_cache = {}


def _path(key):
    return DIR / f'{key}.toml'


def get(key):
    if key not in _cache:
        p = _path(key)
        if not p.exists():
            raise KeyError(f'no charter schools/{key}.toml (copy schools/TEMPLATE.toml; docs/SCHOOL-PROCESS.md stage 0)')
        with open(p, 'rb') as f:
            _cache[key] = _toml.load(f)
    return _cache[key]


def keys():
    ks = [p.stem for p in DIR.glob('*.toml') if p.stem != 'TEMPLATE']
    return sorted(ks, key=lambda k: (get(k).get('order') or 999, k))


def released():
    return [k for k in keys() if get(k).get('status') == 'released']


def onboarding():
    return [k for k in keys() if get(k).get('status') == 'onboarding']


def ledger_groups(selected):
    """Separate online copy searches from explicitly authorized cached-only searches.

    Newly started schools without a package cannot have a copy ledger yet.
    Missing inputs of selected release schools remain errors in the ledger itself.
    """
    online, offline = [], []
    for key in selected:
        policy = get(key).get('release', {})
        if policy.get('ledger_mode') == 'offline':
            if not policy.get('owner_quote') or not policy.get('reason'):
                raise ValueError(f'{key}: offline release ledger requires documented authorization and reason')
            offline.append(key)
        else:
            online.append(key)
    for key in onboarding():
        if key not in selected and all(P.data(name, key).exists() for name in ('copies.json', 'lab_papers.jsonl.gz')):
            online.append(key)
    return online, offline


def field(cfg, dotted, default=None):
    x = cfg
    for part in dotted.split('.'):
        if not isinstance(x, dict) or part not in x:
            return default
        x = x[part]
    return x


EVIDENCE_SOURCES = ('json', 'store')


def evidence_source(key):
    """[evidence] source of a charter: 'store' = the school's evidence store is the source of truth and its reviewed JSON files are an export."""
    return field(get(key), 'evidence.source', 'json')


def evidence_shared(key):
    """[evidence] shared of a charter: 'store' = the school's slices of the shared reviewed files (hierarchy/reviewed/*.json) are sourced from its evidence
    store too (needs source = "store"); other schools' slices stay JSON-sourced."""
    return field(get(key), 'evidence.shared', 'json')


def evidence_unmanaged(key):
    """[evidence] unmanaged of a charter: fnmatch patterns of reviewed file names that a store-sourced school keeps OUT of its store and out of the guard
    (files that a tool regenerates, e.g. the dated student-recall-check audit samples); they stay ordinary tracked/untracked files."""
    return list(field(get(key), 'evidence.unmanaged', []))


def inst_ids(key):
    return list(get(key)['ids']['openalex'])


def inst(key):
    return inst_ids(key)[0]


def sweep_ids(key):
    return inst_ids(key) + list(get(key)['ids'].get('openalex_related') or [])


def aff(key):
    return get(key)['affiliation']['regex']


def aff_rx(key):
    return re.compile(aff(key), re.I)


def own_units(key):
    s = field(get(key), 'affiliation.own_units') or ''
    return re.compile(s, re.I) if s else None


def short_names():
    return {k: get(k)['short'] for k in keys()}


def full_names():
    return {k: get(k)['name'] for k in keys()}


def computing(key):
    """The departments listed_not_in_census.py treats as computing (None: every listed department)."""
    v = field(get(key), 'census.computing_departments')
    return set(v) if v else None


def dblp_sweep(key):
    return field(get(key), 'dblp.legacy_sweep') or None


def check(key):
    """Problems with one charter (empty list: the charter passes)."""
    out = []
    try:
        cfg = get(key)
    except Exception as e:  # noqa: BLE001 (a TOML syntax error is a finding)
        return [f'{key}: unreadable: {e}']
    for f in REQUIRED:
        v = field(cfg, f)
        if v in (None, '', []):
            out.append(f'{key}: missing {f}')
    if cfg.get('key') != key:
        out.append(f'{key}: key field {cfg.get("key")!r} differs from the file name')
    if cfg.get('status') not in ('onboarding', 'released'):
        out.append(f'{key}: status must be onboarding or released')
    for i in field(cfg, 'ids.openalex', []) + field(cfg, 'ids.openalex_related', []) + field(cfg, 'ids.openalex_excluded', []):
        if not re.fullmatch(r'I\d+', i):
            out.append(f'{key}: bad OpenAlex institution id {i!r}')
    if set(field(cfg, 'ids.openalex', [])) & set(field(cfg, 'ids.openalex_excluded', [])):
        out.append(f'{key}: an id is both included and excluded')
    if field(cfg, 'evidence.source', 'json') not in EVIDENCE_SOURCES:
        out.append(f'{key}: evidence.source must be one of {EVIDENCE_SOURCES}')
    if not isinstance(field(cfg, 'evidence.unmanaged', []), list):
        out.append(f'{key}: evidence.unmanaged must be a list of file-name patterns')
    if field(cfg, 'evidence.shared', 'json') not in EVIDENCE_SOURCES:
        out.append(f'{key}: evidence.shared must be one of {EVIDENCE_SOURCES}')
    if field(cfg, 'evidence.shared', 'json') == 'store' and field(cfg, 'evidence.source', 'json') != 'store':
        out.append(f'{key}: evidence.shared = "store" needs evidence.source = "store"')
    try:
        rx = re.compile(field(cfg, 'affiliation.regex', ''), re.I)
        for s in field(cfg, 'affiliation.must_match', []):
            if not rx.search(s):
                out.append(f'{key}: affiliation regex misses must_match {s!r}')
        for s in field(cfg, 'affiliation.must_not_match', []):
            if rx.search(s):
                out.append(f'{key}: affiliation regex matches must_not_match {s!r}')
    except re.error as e:
        out.append(f'{key}: affiliation regex does not compile: {e}')
    excluded_rx = field(cfg, 'affiliation.excluded_regex', '')
    if excluded_rx:
        try:
            re.compile(excluded_rx, re.I)
        except (re.error, TypeError) as e:
            out.append(f'{key}: affiliation.excluded_regex does not compile: {e}')
    for r, rx in (field(cfg, 'census.rank_words', {}) or {}).items():
        try:
            re.compile(rx)
        except re.error as e:
            out.append(f'{key}: census.rank_words.{r} does not compile: {e}')
    pat = field(cfg, 'repository.pattern', '')
    if pat:
        try:
            re.compile(pat)
        except re.error as e:
            out.append(f'{key}: repository.pattern does not compile: {e}')
    chans = Path(__file__).resolve().parents[1] / 'fulltext-push' / 'channels'
    for c in field(cfg, 'collector.channels', []) or []:
        if chans.is_dir() and not (chans / f'{c}.py').exists():
            out.append(f'{key}: collector.channels names {c!r}, which is not a module of fulltext-push/channels/')
    for department in cfg.get('departments') or []:
        out.extend(f'{key}: {error}' for error in listing_group_errors(department))
        out.extend(f'{key}: {error}' for error in profile_evidence_errors(department))
    if cfg.get('status') == 'onboarding':
        deps = cfg.get('departments') or []
        if not any(d.get('coverage') == 'full' for d in deps):
            out.append(f'{key}: no department with coverage = "full"')
        for d in deps:
            if d.get('coverage') not in ('full', 'affiliated'):
                out.append(f'{key}: department {d.get("code")} coverage must be full or affiliated')
            for s in d.get('listings') or []:
                if not s.get('slot') or not s.get('url'):
                    out.append(f'{key}: department {d.get("code")} has a listing slot without slot/url')
                out.extend(f'{key}: {e}' for e in edition_errors(d.get('code'), s))
        if not cfg.get('hosts'):
            out.append(f'{key}: no [[hosts]] (stage 0 checks every host against robots.txt)')
        dept_of = {}
        for d in listing_units(cfg):
            for s in d.get('listings') or []:
                if dept_of.setdefault(s.get('slot'), d.get('code')) != d.get('code'):
                    out.append(f'{key}: listing slot {s.get("slot")!r} is in two departments')
    return out


def host_use(key, host):
    """How a stage tool may fetch from a host: the charter's [[hosts]] entry, else 'wayback-only' when the host is
    under one of [web].wayback_only_suffixes (Michigan: every umich.edu host sits behind a Cloudflare challenge),
    else 'live' (robots.txt and challenges are still checked by school_web.live)."""
    host = host.lower().split(':')[0]
    for h in get(key).get('hosts') or []:
        if h.get('host', '').lower() == host:
            return h.get('use') or 'live'
    if any(host == s_ or host.endswith('.' + s_) for s_ in field(get(key), 'web.wayback_only_suffixes', []) or []):
        return 'wayback-only'
    return 'live'


def listing_group_errors(department):
    """A category group must name real slots and a bounded source era."""
    errors = []
    slots = {s.get('slot') for s in department.get('listings') or []}
    seen = set()
    for group in department.get('listing_groups') or []:
        name = group.get('name')
        members = group.get('slots')
        dates = [group.get('from'), group.get('to')]
        if (not isinstance(name, str) or not name.strip() or name in seen
                or not isinstance(members, list) or not members
                or any(not isinstance(s, str) or s not in slots for s in members)
                or len(set(members)) != len(members)
                or any(not isinstance(d, str) or not re.fullmatch(r'\d{8}', d) for d in dates)
                or dates[0] > dates[1]):
            errors.append(f'{department.get("code")}: invalid listing group {name!r}')
        if isinstance(name, str):
            seen.add(name)
    return errors


PROFILE_HALF = re.compile(r'(\d{4})H([12])$')
PROFILE_SLUG_FIELDS = {'first', 'last', 'f', 'l'}


def profile_evidence_errors(department):
    """Problems with a department's optional [departments.profile_evidence] table (docs/SCHOOL-PROCESS.md stage 1, ladder step 5;
    tools/profile_evidence.py). Absent table: no problems."""
    pe = department.get('profile_evidence')
    if pe is None:
        return []
    code, errors = department.get('code'), []
    def bad(msg):
        errors.append(f'{code}: profile_evidence {msg}')
    if not isinstance(pe, dict):
        return [f'{code}: profile_evidence must be a table']
    halves = pe.get('halves')
    if (not isinstance(halves, list) or not halves or len(set(halves)) != len(halves)
            or any(not isinstance(h, str) or not PROFILE_HALF.fullmatch(h) for h in halves)):
        bad('halves must be a non-empty list of distinct "YYYYH1"/"YYYYH2" strings')
    import profile_formats
    if pe.get('format') not in profile_formats.FORMATS:
        bad(f'format {pe.get("format")!r} is not registered in tools/profile_formats.py')
    fields = pe.get('link_fields', ['profile'])
    if not isinstance(fields, list) or any(f not in ('profile', 'homepage') for f in fields):
        bad('link_fields must be a list of "profile" and/or "homepage"')
    for k in ('link_match',):
        if pe.get(k) is not None:
            try:
                re.compile(pe[k])
            except (re.error, TypeError):
                bad(f'{k} does not compile')
    if pe.get('prefix') is not None and not isinstance(pe['prefix'], bool):
        bad('prefix must be true or false')
    for k in ('max_people_per_half', 'max_gap_halves'):
        if pe.get(k) is not None and (type(pe[k]) is not int or pe[k] < 1):
            bad(f'{k} must be a positive integer')
    adj = pe.get('adjacent', {})
    if not isinstance(adj, dict) or any(h not in (halves or []) or not isinstance(v, list) or not v
                                        or any(not isinstance(x, str) or not PROFILE_HALF.fullmatch(x) for x in v) for h, v in adj.items()):
        bad('adjacent must map a declared half to a list of half names')
    pats = pe.get('patterns', [])
    if not isinstance(pats, list):
        bad('patterns must be an array of tables')
        pats = []
    for pat in pats:
        url, slug = pat.get('url'), pat.get('slug')
        if not isinstance(url, str) or '{slug}' not in url or '://' in url:
            bad('pattern url must hold {slug} and no scheme (www.host/path/{slug}.html)')
        if not isinstance(slug, str) or not slug or not set(re.findall(r'\{(\w+)\}', slug)) <= PROFILE_SLUG_FIELDS:
            bad(f'pattern slug must use only {sorted(PROFILE_SLUG_FIELDS)}')
        for d in (pat.get('from'), pat.get('to')):
            if d is not None and not (isinstance(d, str) and re.fullmatch(r'\d{8}', d)):
                bad('pattern from/to must be YYYYMMDD')
    if not pats and not any(f in ('profile', 'homepage') for f in fields):
        bad('needs row links (link_fields) or a pattern')
    return errors


def edition_errors(code, slot):
    """Problems with a slot's optional `edition = {regex, covers}` (a catalog page that prints its edition; tools/profile_evidence.parse_edition)."""
    ed = slot.get('edition')
    if ed is None:
        return []
    try:
        ok = isinstance(ed, dict) and ed.get('covers') == 'academic_year' and re.compile(ed['regex']).groups >= 2
    except (KeyError, re.error, TypeError):
        ok = False
    return [] if ok else [f'{code} slot {slot.get("slot")!r}: edition must be {{regex = "...(start year)...(end year)...", covers = "academic_year"}} with two groups']


def listing_units(cfg):
    """Every unit that has dated listing slots: the departments, plus each [[affiliated_units]] entry that carries
    [[affiliated_units.slots]] (an affiliated unit with archived rosters, e.g. a state key laboratory or a college whose roster
    is names-only). A unit's slots are read like a department's, but its class stays "affiliated": it is not a Stage 1 department
    (stage_gate.g1 reads only [[departments]]), its people are candidates for the CS-related review, and the absence of a person
    claims only the years its archived rosters cover."""
    units = list(cfg.get('departments') or [])
    for u in cfg.get('affiliated_units') or []:
        if u.get('slots'):
            units.append(dict(u, coverage='affiliated', listings=u['slots']))
    return units


def listing_slots(key):
    """The charter's listing slots in the listings pipeline's shape (listings/scripts/plan_fetch.py SLOTS). Entries
    with the same slot name are one slot with several URL eras (a site move), tried in the order listed."""
    out, by = [], {}
    for d in listing_units(get(key)):
        for s in d.get('listings') or []:
            opt = {}
            if s.get('prefix'):
                opt['prefix'] = True
            if s.get('match'):
                opt['match'] = s['match']
            spec = (s['url'], s.get('from') or '20160101', s.get('to') or '20261231') + ((opt,) if opt else ())
            if s['slot'] in by:
                by[s['slot']]['urls'].append(spec); continue
            by[s['slot']] = dict(dept=d['code'], slot=s['slot'], kind=s.get('kind') or 'main', urls=[spec])
            if s.get('format'):
                by[s['slot']]['format'] = s['format']   # plan_fetch reads s.get('format'); formats with no detector (hkust_faculty_table) need it
            if s.get('min_entries') is not None:
                by[s['slot']]['min_entries'] = s['min_entries']
            if s.get('partial_ok'):
                by[s['slot']]['partial_ok'] = True   # the first page of a paged list is a usable PARTIAL source (people kept, the year stays open): PKU CS
            out.append(by[s['slot']])
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == '--check':
        ks = a[1:] or keys()
        probs = [p for k in ks for p in check(k)]
        print('\n'.join(probs) if probs else f'ok: {len(ks)} charters ({", ".join(ks)})')
        sys.exit(1 if probs else 0)
    cfg = get(a[0])
    print(json.dumps(field(cfg, a[1]) if len(a) > 1 else cfg, indent=1, ensure_ascii=False))
