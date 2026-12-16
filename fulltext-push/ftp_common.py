"""Shared helpers for the lab-paper full-text push (2026-10-22): lab papers per school, their OpenAlex records, the
catalogs' state read in short rowid chunks, and candidate writes that commit per small batch.

The catalogs (homogenizing-science/data/fulltext/<school>/catalog.sqlite) live on NFS with a rollback journal and are
written by running collectors that wait at most 120 s for a lock: every read here is a short rowid-chunked statement
on a read-only connection, and every write commits per batch of at most BATCH rows (retrying on a lock).
"""
import gzip, json, os, re, sqlite3, sys, time, unicodedata, zlib
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE.parent / 'tools') not in sys.path:  # appended, never first: tools/ must not shadow the stages' modules
    sys.path.append(str(HERE.parent / 'tools'))
import atlas_paths as P  # noqa: E402  (every path in one place; collectors reach it as F.P)
import copy_quality as CQ  # noqa: E402
from catalog_lock import backup_catalog, catalog_lock, catalog_lock_for  # noqa: E402,F401  (one writer per catalog)
SCHOOLS = P.WORK
FT = P.STORES
CMU_TOOLS = P.vendor('cmu_tools')  # vendored 2026-10-30 from claude-cmu-20261017/tools (vendor/PROVENANCE.tsv)
PRIN_TOOLS = P.vendor('princeton_tools')  # vendored from claude-princeton-20261015/tools
for p in (CMU_TOOLS, PRIN_TOOLS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
LOCAL = ('downloaded', 'fulltext_xml')
BATCH = 200
UA = 'HomogenizingScienceResearch/0.2 (academic metadata inventory)'
KEYS = Path.home() / '.config/cs-atlas'
# Shared scratch for pace / lock files: a project path every host and compute node sees (2026-10-29; it was one Claude
# session's /tmp scratchpad, which compute nodes and later sessions do not have). Never a place for keys.
SCRATCH = P.FT_LOGS


# The owner confirmed on 2026-11-15 that CORE API use is allowed for every school
# in this project (docs/DECISIONS.md). The credential is loaded from the private
# mode-600 config file by load_env(); never put it in source or job logs.
CORE_PAUSED = False
PAUSED_CHANNELS = ('core', 'core_bulk') if CORE_PAUSED else ()


def now():
    return datetime.now(timezone.utc).isoformat()


def nt(t):
    t = re.sub(r'<[^>]+>', ' ', t or '')
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', t)


def ndoi(s):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/', '', str(s or '').strip(), flags=re.I).lower()


def load_env():
    """API keys into os.environ (never printed or written): ~/.config/cs-atlas/<name>.env (mode 600, shared by every host
    since 2026-10-27; the old session-scratchpad fallback is gone)."""
    import os
    for name in ('openalex', 's2', 'core'):
        f = KEYS / f'{name}.env'
        if f.exists():
            for line in f.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    k = k.replace('export ', '').strip()
                    os.environ.setdefault(k, v.strip().strip('"').strip("'"))


def oa_short(oa):
    return (oa or '').rsplit('/', 1)[-1]


def oa_work_id(school, r):
    return f"{school}_oa_{oa_short(r['oa'])}"


def lab_papers(school, keep=None):
    """{paper key: row} (first row per key, as tools/lab_paper_copies.py) with 'pis' = every PI the paper is listed for.
    keep (R3c, add_works --early): a predicate over rows; a row it rejects is left out (a PI not yet settled)."""
    out, pis = {}, defaultdict(list)
    for line in gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt'):
        r = json.loads(line)
        if keep is not None and not keep(r):
            continue
        k = r['work'] or r['oa']
        out.setdefault(k, r)
        if r['pi'] not in pis[k]:
            pis[k].append(r['pi'])
    for k, r in out.items():
        r['pis'] = pis[k]
    return out


def oa_store(school):
    """The school's OpenAlex work records (table works: id, zlib JSON body): hierarchy/<school>/pi-works.sqlite, else
    (a school whose hierarchy has none, e.g. Stanford, 2026-10-27) the push's own raw/<school>-oa-works.sqlite."""
    p = P.data('pi-works.sqlite', school)
    return p if p.exists() else P.FT_RAW / f'{school}-oa-works.sqlite'


def snapshot_bodies(ids):
    """{OpenAlex id URL: work record} for the ids the local snapshot (tools/oa_snapshot.py) holds; {} when there is none. Each record
    carries `snapshot_date`; a work the snapshot lacks (newer than it) is left to the older stores and the API."""
    try:
        import oa_snapshot as OS
        stores = [OS.conn()] + OS.exts()
    except (ImportError, FileNotFoundError, OSError):
        return {}
    out, keys, dois = {}, defaultdict(list), []
    for i in ids:
        k = i.strip()
        if k.lower().startswith('10.') or 'doi.org/' in k.lower():
            dois.append(i)
        else:
            keys[k if k.startswith('http') else 'https://openalex.org/' + k].append(i)
    # A single query per missing id per extension made a new 9k-paper catalog
    # spend minutes on NFS metadata before adding its first work. Keep the main
    # store's priority and short statements, but look up at most 200 ids at once.
    pending = set(keys)
    for db, date in stores:
        todo = sorted(pending)
        for start in range(0, len(todo), 200):
            part = todo[start:start + 200]
            rows = read_retry(db, f'SELECT id, body FROM works WHERE id IN ({",".join("?" * len(part))})', part)
            for key, body in rows:
                w = OS.unpack(body)
                w['snapshot_date'] = date
                for original in keys[key]:
                    out[original] = w
                pending.discard(key)
        if not pending:
            break
    for i in dois:  # preserve work()'s DOI normalization; ordinary callers pass OA ids
        if (w := OS.work(i)):
            out[i] = w
    return out


def oa_bodies(school, ids):
    """{OpenAlex id URL: work record} from the school's oa_store (zlib JSON), plus our own cache."""
    want = set(ids)
    if not want:
        return {}
    out = {}
    out.update(snapshot_bodies(want))  # the OpenAlex bulk snapshot first (ROADMAP #24): complete `locations`, no API credits
    want = want - set(out)
    if not want:
        return out
    store = oa_store(school)
    if store.exists():
        db = sqlite3.connect(f"file:{store}?mode=ro", uri=True, timeout=60)
        for i, b in db.execute('SELECT id, body FROM works'):
            if i in want:
                try:
                    out[i] = json.loads(zlib.decompress(b))
                except Exception:
                    pass
        db.close()
    want.difference_update(out)
    if not want:
        return out
    cache = P.FT_RAW / 'openalex_works.jsonl'
    if cache.exists():
        for line in cache.open():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get('id') in want and r.get('body') and r['id'] not in out:
                out[r['id']] = r['body']
                want.remove(r['id'])
                if not want:
                    break
    return out


def fetch_oa_bodies(ids):
    """OpenAlex single-work records by id for papers whose record is not cached (with the key from the environment)."""
    import os, requests
    load_env()
    cache = P.FT_RAW / 'openalex_works.jsonl'
    cache.parent.mkdir(exist_ok=True)
    s = requests.Session(); s.headers['User-Agent'] = UA
    key = os.environ.get('OPENALEX_API_KEY')
    got = {}
    with cache.open('a') as f:
        for i in ids:
            time.sleep(0.15)
            try:
                r = s.get('https://api.openalex.org/works/' + oa_short(i),
                          params=dict(select='id,doi,title,publication_year,ids,locations,primary_location', **({'api_key': key} if key else {})),
                          timeout=(15, 60))
            except Exception:
                continue
            if r.status_code == 200:
                got[i] = r.json()
                f.write(json.dumps(dict(id=i, at=now(), body=got[i])) + '\n')
    return got


def recover_journal(path):
    """A writer killed mid-transaction (scancel, the 59-min restart) leaves <db>-journal; a read-only handle cannot roll it back and fails with
    'attempt to write a readonly database' (2026-11-12: the gatech loop died on it). An ordinary read-write open rolls it back (SQLite does nothing
    while a live writer holds its lock), so do that first. Nothing is deleted or rewritten otherwise."""
    p = str(path)
    if os.path.exists(p + '-journal'):
        try:
            c = sqlite3.connect(p, timeout=60)
            c.execute('SELECT count(*) FROM sqlite_master').fetchone()
            c.close()
        except sqlite3.Error:
            pass


def read_retry(db, sql, args=(), tries=10):
    """fetchall() of one short read statement; 'database is locked' (a writer held the rollback-journal lock past the
    connection's busy timeout) is waited out, 30 s apart, instead of failing the whole step (2026-10-29: princeton oa_arxiv)."""
    for i in range(tries):
        try:
            return db.execute(sql, args).fetchall()
        except sqlite3.OperationalError as e:
            if 'locked' not in str(e) and 'busy' not in str(e) or i == tries - 1:
                raise
            time.sleep(30)


def chunks(db, table, cols, n=1500):
    hi = read_retry(db, f'SELECT MAX(rowid) FROM {table}')[0][0] or 0
    for lo in range(0, hi + 1, n):
        yield from read_retry(db, f'SELECT {cols} FROM {table} WHERE rowid >= ? AND rowid < ?', (lo, lo + n))
        time.sleep(0.05)


SLIM_INDEX = 'works_slim'
SLIM_COLS = ('id', 'status', 'doi', 'title', 'year', 'identity_check', 'byte_count', 'sha256')
SLIM_SQL = f"CREATE INDEX IF NOT EXISTS {SLIM_INDEX} ON works({', '.join(SLIM_COLS)})"


def alias_map(db):
    """{alias work id: canonical work id} of a catalog connection ({} before tools/catalog_alias.py made work_alias). ROADMAP #28: DOI sibling
    works alias onto one canonical work; nothing is deleted, so every reader that counts or matches works maps through this."""
    try:
        return dict(read_retry(db, 'SELECT alias_id, canonical_id FROM work_alias'))
    except sqlite3.OperationalError:
        return {}


def works_rows(db, cols, n=5000, canonical=False):
    """canonical=True skips alias works (columns must include id)."""
    if canonical:
        al = alias_map(db)
        i = [c.strip() for c in cols.split(',')].index('id')
        yield from (r for r in works_rows(db, cols, n) if r[i] not in al)
        return
    yield from _works_rows(db, cols, n)


def _works_rows(db, cols, n=5000):
    """Rows of `cols` (a comma list of works columns) in rowid order, as chunks(db, 'works', cols) yields them.

    When the catalog has the covering index works_slim (2026-10-29: SLIM_SQL) and every column is in it, the rows come from
    the index alone, keyset-paged by id in short statements: no table page is read. Princeton's works rows carry ~30 KB of
    graph_json / oa_json each and status is stored after them, so a rowid scan that reads status walked the whole 2.1 GB
    table on NFS. Without the index (or for other columns) this is chunks() as before."""
    want = [c.strip() for c in cols.split(',')]
    if not set(want) <= set(SLIM_COLS) or not read_retry(db, "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (SLIM_INDEX,)):
        yield from chunks(db, 'works', cols)
        return
    rows, last = [], ''
    while True:
        part = read_retry(db, f'SELECT rowid, id, {cols} FROM works INDEXED BY {SLIM_INDEX} WHERE id > ? ORDER BY id LIMIT ?', (last, n))
        if not part:
            break
        rows += part
        last = part[-1][1]
        time.sleep(0.02)
    rows.sort(key=lambda r: r[0])
    for r in rows:
        yield tuple(r[2:])


def catalog_state(school, with_urls=True):
    """Read-only, rowid-chunked: status {id: st}, doi {doi: id (a local one preferred)}, title {nt: id (local preferred)},
    local keys (ids, 'doi:..', 't:..' with a copy), urls {id: set(candidate and attempted urls)}."""
    path = P.store(school) / 'catalog.sqlite'
    st, doi, title, local, urls = {}, {}, {}, set(), defaultdict(set)
    if not path.exists():
        return dict(status=st, doi=doi, title=title, local=local, urls=urls, alias={})
    recover_journal(path)
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=120)
    alias = alias_map(db)   # ROADMAP #28: a sibling's rows and URLs belong to its canonical work
    for i, d, s, t in works_rows(db, 'id, doi, status, title'):
        s, _ = CQ.catalog_status(db, P.store(school), i, s)
        i = alias.get(i, i)
        if st.get(i) not in LOCAL:
            st[i] = s
        if d:
            d = ndoi(d)
            if s in LOCAL or d not in doi:
                doi[d] = i
        if t:
            k = nt(t)
            if s in LOCAL or k not in title:
                title[k] = i
        if s in LOCAL:
            local.update(x for x in (i, d and 'doi:' + ndoi(d), t and 't:' + nt(t)) if x)
    if with_urls:
        for tbl in ('candidates', 'attempts'):
            for w, u in chunks(db, tbl, 'work_id, url', n=20000):
                urls[alias.get(w, w)].add(u)
    db.close()
    for a, c in alias.items():
        st[a] = st.get(c, st.get(a))   # an alias id answers with its canonical's status
    return dict(status=st, doi=doi, title=title, local=local, urls=urls, alias=alias)


def match_work(school, r, cs):
    """An exact accepted work/edition, OA id or DOI match, preferring an eligible local copy.

    Keep the candidate order of lab_paper_copies.resolve without copying the full
    catalog status map for each paper. Titles are discovery hints, never identity.
    """
    st = cs['status']
    al = cs.get('alias') or {}
    first = None
    for edition in [r] + list(r.get('editions') or []):
        oaw = f"{school}_oa_{oa_short(edition.get('oa'))}"
        candidates = [edition.get('work'), oaw, cs['doi'].get(ndoi(edition.get('doi')))]
        if r.get('arxiv'):
            candidates.append(cs['doi'].get('10.48550/arxiv.' + r['arxiv']))
        for candidate in candidates:
            candidate = al.get(candidate, candidate)
            if candidate not in st:
                continue
            if first is None:
                first = candidate
            if st[candidate] in LOCAL:
                return candidate
    return first


def is_local(school, r, cs):
    """Only an identity-matched, quality-eligible catalog record suppresses missing seeds."""
    w = match_work(school, r, cs)
    return bool(w and cs['status'].get(w) in LOCAL)


def connect_rw(school):
    return sqlite3.connect(str(P.store(school) / 'catalog.sqlite'), timeout=120)


def write_batches(db, sql, rows, batch=BATCH):
    """executemany in batches, each committed on its own; a lock held by the collector is waited out. -> rows changed."""
    n = 0
    for i in range(0, len(rows), batch):
        part = rows[i:i + batch]
        for attempt in range(30):
            try:
                with catalog_lock_for(db):  # one writer per catalog (catalog_lock.py)
                    c = 0
                    for r in part:
                        c += db.execute(sql, r).rowcount
                    db.commit()
                n += c; break
            except sqlite3.OperationalError as error:
                db.rollback()
                if not any(cause in str(error).lower() for cause in ('locked', 'busy')):
                    raise
                time.sleep(20)
        else:
            raise RuntimeError('catalog stayed locked')
        time.sleep(0.2)
    return n


def write_candidates(school, rows, evidence, label):
    """rows: dicts work_id, url, landing_url, version, source, detail -> evidence JSON + INSERT OR IGNORE candidates
    (committed per batch). Returns the number of new candidate rows."""
    # 2026-11-22: a URL without a host is never a candidate (one such row stopped every collector pass of Harvard and JHU for three days)
    rows = list({(r['work_id'], r['url']): r for r in rows if urlsplit(r.get('url') or '').hostname}.values())
    if not rows:
        return 0
    evidence.parent.mkdir(parents=True, exist_ok=True)
    # small evidence files: the collector reads a candidate's evidence file (as JSON) once per attempt
    n = 0
    db = connect_rw(school)
    for i in range(0, len(rows), 100):
        part = rows[i:i + 100]
        ev = evidence.with_name(f'{evidence.stem}-{i // 100:04d}.json')
        ev.write_text(json.dumps(dict(rule=label, created_at=now(), rows=part)))
        n += write_batches(db, 'INSERT OR IGNORE INTO candidates VALUES (?,?,?,?,?,?)',
                           [(r['work_id'], r['url'], r.get('landing_url'), r.get('license'), r.get('version'), str(ev)) for r in part])
    db.close()
    return n


ARXIV_LOC = re.compile(r'arxiv\.org[:/](?:abs/|pdf/)?(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})', re.I)
PMC_LINK = re.compile(r'(?:ncbi\.nlm\.nih\.gov/pmc/articles|pmc\.ncbi\.nlm\.nih\.gov/articles|europepmc\.org/articles)/(?:PMC)?(\d+)', re.I)


def arxiv_of(r, body):
    """An arXiv id for the paper: its 10.48550 DOI, else an arXiv location in its OpenAlex record."""
    d = ndoi(r.get('doi'))
    if d.startswith('10.48550/arxiv.'):
        return d.split('arxiv.', 1)[1]
    for loc in (body or {}).get('locations') or []:
        for v in (loc.get('id'), loc.get('landing_page_url'), loc.get('pdf_url')):
            m = ARXIV_LOC.search(v or '')
            if m:
                return re.sub(r'v\d+$', '', m.group(1))
    return None


def oa_location_rows(work_id, body):
    """Candidate rows from an OpenAlex record's locations (arXiv and PMC excluded: they go through the bulk copies):
    an open location's pdf_url on a host the collectors may use; a repository's pdf_url even when OpenAlex marks it not
    OA (an author-deposited file is served openly or fails); a repository's landing page (the collector follows its
    citation_pdf_url). Returns (rows, pmcids)."""
    import s2_key_lookup as s2k, core_search as cs
    rows, pmc = [], set()
    for loc in (body or {}).get('locations') or []:
        pdf, land = loc.get('pdf_url') or '', loc.get('landing_page_url') or ''
        src = loc.get('source') or {}
        if ARXIV_LOC.search(pdf + ' ' + land + ' ' + (loc.get('id') or '')):
            continue
        m = PMC_LINK.search(pdf + ' ' + land)
        if m:
            pmc.add(m.group(1)); continue
        repo = src.get('type') == 'repository'
        url = None
        if pdf and (loc.get('is_oa') or repo) and s2k.ok_pdf(pdf) and cs.usable(pdf):
            url = pdf
        elif pdf and loc.get('is_oa') and (urlsplit(pdf).hostname or '') == 'link.springer.com' and '/content/pdf/' in pdf:
            url = pdf  # an open-access Springer article's own PDF (robots.txt still decides)
        elif repo and land and s2k.ok_pdf(land) and cs.usable(land) and (urlsplit(land).hostname or '') != 'pubmed.ncbi.nlm.nih.gov':  # a PubMed page has no PDF link: fulltext-push/pubmed_pmc.py routes it to PMC
            url = land
        if url:
            rows.append(dict(work_id=work_id, url=url, landing_url=land or None, version=loc.get('version'), license=loc.get('license'),
                             source='openalex_location', detail=src.get('display_name')))
    return rows, pmc


def pmc_rows(work_id, pmcids, memo, session):
    import s2_key_lookup as s2k
    out = []
    for p in sorted(pmcids):
        for u in s2k.pmc_files(session, p, memo):
            out.append(dict(work_id=work_id, url=u, landing_url=f'https://pmc.ncbi.nlm.nih.gov/articles/PMC{p}/', version=None,
                            source='pmc_open_data', detail=p))
    return out


def bulk_rows(want, source):
    """{work_id: arXiv id} -> bulk-copy candidates; ARXIV_DIRECT=1 allows modern IDs missing from the bucket to use arxiv.org."""
    from arxiv_bulk import listing
    urls = listing(list(dict.fromkeys(want.values())))
    rows, missing = [], 0
    for w, a in want.items():
        if urls.get(a):
            rows.append(dict(work_id=w, url=urls[a], landing_url=f'https://arxiv.org/abs/{a}', version='submittedVersion', source=source, detail=a))
        elif os.environ.get('ARXIV_DIRECT') == '1' and re.match(r'^\d{4}\.\d{4,5}$', a):
            # owner 2026-11-06: an id the bucket lacks (a recent one) is fetched from arxiv.org/pdf/<id> itself, on the 15 s shared clock
            # (host_throttle, collector_wrapper MIN_DELAY); the collector stops the host on a 403 or 429. Opt-in: only the run the owner asked for.
            rows.append(dict(work_id=w, url=f'https://arxiv.org/pdf/{a}', landing_url=f'https://arxiv.org/abs/{a}', version='submittedVersion', source=source, detail=a))
        else:
            missing += 1
    return rows, missing


PROCEEDINGS_EXTRA = P.FT_RAW / 'proceedings_extra.json.gz'


def proceedings_index():
    """The open proceedings title index: the Princeton sweep's frozen index.json.gz plus raw/proceedings_extra.json.gz
    (proceedings_extra.py, 2026-11-25: CVF workshops, ACCV, CVPR Findings, MICCAI). Returns (rows, built), rows being
    [title, year, pdf_url, landing_url, venue] and built the newest file's mtime (UTC datetime)."""
    files = [P.archive_sweep('claude-princeton-20261015') / 'cs-structure/raw/proceedings/index.json.gz']
    if PROCEEDINGS_EXTRA.exists():
        files.append(PROCEEDINGS_EXTRA)
    rows = []
    for f in files:
        rows += json.loads(gzip.decompress(f.read_bytes()))
    return rows, datetime.fromtimestamp(max(f.stat().st_mtime for f in files), timezone.utc)
