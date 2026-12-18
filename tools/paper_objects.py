#!/usr/bin/env python3
"""Paper files (store objects) that live on Hugging Face instead of the shared drive.

Owner 2026-12-18: the full-text collection is stored privately at hamlab-princeton/papers-fulltext and the
uploaded local copies are deleted to free the share. Readers keep working through this module:

    import paper_objects as PO
    PO.exists(path)       # True if the file is local OR offloaded to Hugging Face
    PO.resolve(path)      # a readable local Path: the file itself, or a sha256-verified copy fetched into a
                          # node-local cache (never the shared drive); FileNotFoundError if neither
    PO.read_bytes(path)   # bytes of the file
    PO.size(path)         # bytes, local or offloaded; None if neither
    PO.is_offloaded(path)

`path` is any path whose real target is named <sha256>.<ext> (objects/<sha>.pdf, a by_lab link to it, ...).
The registry <STORES>/OFFLOADED-papers.sqlite maps sha256 -> (repo file, byte offset, size) inside the tar
shards, so one paper costs one HTTP range request (~1 s), not a 2 GiB shard download.
Cache: $PAPER_OBJECTS_CACHE, else $TMPDIR/paper-objects-<uid> (bounded by $PAPER_OBJECTS_CACHE_GB, default 20).
Token: $HF_TOKEN, else ~/.config/cs-atlas/hf.env (never printed).

CLI:  paper_objects.py status
      paper_objects.py fetch <path-or-sha256> [-o OUT]
      paper_objects.py offload --work DIR [--apply] [--max-shards N] [--school S]  # register verified shards, delete local copies
"""
import argparse, gzip, hashlib, json, os, random, re, sqlite3, sys, tempfile, time
from pathlib import Path

import atlas_paths as P  # noqa: E402  (tools/ is on sys.path: the script's own directory, or the caller's)

REPO = 'hamlab-princeton/papers-fulltext'
REGISTRY = Path(os.environ.get('PAPER_OBJECTS_REGISTRY') or Path(P.STORES) / 'OFFLOADED-papers.sqlite')  # route-ok: one project-wide registry at the stores root, not a per-school path
SHA_RX = re.compile(r'^[0-9a-f]{64}$')
OPEN_LICENSE_RX = re.compile(r'^(cc|public[- ]?domain|pd\b)', re.I)
SCHEMA = """
create table if not exists offloaded(sha256 text primary key, repo text not null, file text not null,
  offset integer not null, bytes integer not null, member text not null, offloaded_at text not null,
  kind text, quality text, rules text);  -- quality: copy_quality.file_quality's verdict when the local copy went
create table if not exists removed(path text primary key, sha256 text not null, bytes integer, removed_at text not null);
"""

_con = None
_session = None
_fetches = 0


def _db():
    global _con
    if _con is None:
        if not REGISTRY.exists():
            return None
        _con = sqlite3.connect(f'file:{REGISTRY}?mode=ro', uri=True, timeout=60)
    return _con


def sha_of(path):
    """The sha256 a store path names (its real target's file stem), or None."""
    s = str(path)
    if SHA_RX.match(s.lower()):
        return s.lower()
    stem = os.path.basename(os.path.realpath(s)).split('.')[0].lower()
    return stem if SHA_RX.match(stem) else None


def lookup(sha):
    db = _db()
    if db is None or not sha:
        return None
    cols = ('sha256', 'repo', 'file', 'offset', 'bytes', 'member', 'kind', 'quality', 'rules')
    r = db.execute(f'select {",".join(cols)} from offloaded where sha256=?', (sha,)).fetchone()
    return dict(zip(cols, r)) if r else None


def is_offloaded(path):
    return not os.path.exists(path) and lookup(sha_of(path)) is not None


def exists(path):
    return os.path.exists(path) or lookup(sha_of(path)) is not None


def size(path):
    try:
        return os.stat(path).st_size
    except FileNotFoundError:
        r = lookup(sha_of(path))
        return r['bytes'] if r else None


def _token():
    t = os.environ.get('HF_TOKEN')
    if t:
        return t
    f = Path.home() / '.config/cs-atlas/hf.env'
    for line in f.read_text().splitlines():
        if line.startswith('HF_TOKEN='):
            return line.split('=', 1)[1].strip().strip('"\'')
    raise RuntimeError('no HF_TOKEN in the environment or ~/.config/cs-atlas/hf.env')


def cache_dir():
    d = os.environ.get('PAPER_OBJECTS_CACHE') or os.path.join(tempfile.gettempdir(), f'paper-objects-{os.getuid()}')
    if os.path.realpath(d).startswith('/n/fs/'):
        raise RuntimeError(f'paper cache {d} is on the shared drive; set PAPER_OBJECTS_CACHE to node-local disk')
    os.makedirs(d, exist_ok=True)
    return Path(d)


def _evict(d):
    limit = float(os.environ.get('PAPER_OBJECTS_CACHE_GB', '20')) * 2**30
    files = [(e.stat().st_atime, e.stat().st_size, e.path) for e in os.scandir(d) if e.is_file()]
    total = sum(f[1] for f in files)
    for _, sz, p in sorted(files):
        if total <= limit:
            break
        try:
            os.remove(p); total -= sz
        except OSError:
            pass


def fetch_range(r, tries=4):
    """Bytes of one offloaded file (one HTTP range request), sha256-checked by the caller."""
    global _session
    import requests
    from huggingface_hub import hf_hub_url
    if _session is None:
        _session = requests.Session(); _session.headers['Authorization'] = 'Bearer ' + _token()
    url = hf_hub_url(r['repo'], r['file'], repo_type='dataset')
    start = r['offset'] + 512                      # skip the member's 512-byte tar header
    for i in range(tries):
        try:
            resp = _session.get(url, headers={'Range': f'bytes={start}-{start + r["bytes"] - 1}'}, timeout=300)
            if resp.status_code == 206 and len(resp.content) == r['bytes']:
                return resp.content
            err = f'HTTP {resp.status_code}, {len(resp.content)} bytes'
        except Exception as e:  # network
            err = f'{type(e).__name__}: {str(e)[:200]}'
        if i < tries - 1:
            time.sleep([5, 30, 120][i])
    raise OSError(f'could not fetch {r["member"]} from {r["repo"]}/{r["file"]}: {err}')


def resolve(path):
    """A readable local Path for a store object: the file itself or a verified cached copy from Hugging Face."""
    global _fetches
    if os.path.exists(path):
        return Path(path)
    sha = sha_of(path)
    r = lookup(sha)
    if r is None:
        raise FileNotFoundError(f'{path}: not on disk and not offloaded')
    d = cache_dir()
    out = d / r['member']
    if out.exists() and out.stat().st_size == r['bytes']:
        os.utime(out)
        return out
    data = fetch_range(r)
    if hashlib.sha256(data).hexdigest() != sha:
        raise OSError(f'{path}: fetched bytes do not match sha256 {sha}')
    tmp = d / f'.{r["member"]}.{os.getpid()}.part'
    tmp.write_bytes(data); os.replace(tmp, out)
    _fetches += 1
    if _fetches % 50 == 0:
        _evict(d)
    return out


def read_bytes(path):
    return resolve(path).read_bytes()


def vendored_extract(job):
    """vendor/homogenization_tools/fulltext_store.extract (vendored: never edited) for a job whose object was offloaded:
    it runs on a fetched node-local copy and returns the original relative path, so callers key their rows as before.
    Top-level, so a ProcessPoolExecutor can map it."""
    import fulltext_store as fs
    path, kind, title = job
    p = fs.FT / path
    if not p.exists() and lookup(sha_of(p)):
        try:
            local = resolve(p)
        except OSError as e:
            return path, kind, None, dict(error=type(e).__name__)
        return (path,) + tuple(fs.extract((str(local), kind, title))[1:])
    return fs.extract(job)


# ---------------------------------------------------------------------------------------------- offload (writer)

def _lab_tree_links(root, schools=None):
    """{inode: [paths]} of every PDF in the organized lab trees (schools/<s>/labs/<pi>/papers/*.pdf, tools/organize_tree.py):
    they are hard links of store objects, so a store object's bytes are freed only when these go too."""
    out = {}
    base = Path(P.schools_base())
    for school in sorted(os.scandir(base), key=lambda e: e.name):
        labs = Path(school.path) / 'labs'
        if (schools and school.name not in schools) or not school.is_dir(follow_symlinks=False) or not labs.is_dir():
            continue
        for lab in os.scandir(labs):
            pdir = Path(lab.path) / 'papers'
            if not pdir.is_dir():
                continue
            for e in os.scandir(pdir):
                if e.name.endswith('.pdf') and e.is_file(follow_symlinks=False):
                    out.setdefault(e.inode(), []).append(e.path)
    return out


def _offload(a):
    from huggingface_hub import HfApi, hf_hub_download
    import copy_quality as CQ
    tok = _token()
    api = HfApi(token=tok)
    if not api.repo_info(REPO, repo_type='dataset').private:
        sys.exit(f'refusing: {REPO} is not private')
    work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    dl = lambda f: hf_hub_download(REPO, f, repo_type='dataset', cache_dir=str(work), token=tok)
    root = Path(P.ROOT)
    log = lambda *x: print(time.strftime('%Y-%m-%d %H:%M:%S'), *x, flush=True)

    files = set(api.list_repo_files(REPO, repo_type='dataset'))
    shards = sorted(f[len('data/'):-len('.tar')] for f in files if f.startswith('data/') and f.endswith('.tar')
                    and f'index/{f[len("data/"):-len(".tar")]}.jsonl.gz' in files)
    con = sqlite3.connect(REGISTRY, timeout=120)
    con.executescript(SCHEMA)
    done = {r[0] for r in con.execute('select distinct file from offloaded')}
    todo = [s for s in shards if (a.redo_registered or f'data/{s}.tar' not in done) and (not a.school or s.split('/')[0] in a.school)]
    if a.max_shards:
        todo = todo[:a.max_shards]
    log(f'{len(shards)} shards in the repo, {len(done)} already registered, {len(todo)} to do')

    # every catalog path of each sha256 (the upload plan) and its kind; openly licensed copies stay local
    paths, kinds, keep = {}, {}, set()
    for o in map(json.loads, gzip.open(dl('plan/objects.jsonl.gz'))):
        paths.setdefault(o['sha256'], set()).add(o['src'])
    for r in map(json.loads, gzip.open(dl('plan/refs.jsonl.gz'))):
        paths.setdefault(r['sha256'], set()).add(r['store_path'])
        kinds.setdefault(r['sha256'], r.get('kind') or 'pdf')
        if a.keep_licensed and r.get('license') and OPEN_LICENSE_RX.match(str(r['license'])):
            keep.add(r['sha256'])  # the site reader hosts these: stay local
    log(f'plan: {len(paths):,} files; {len(keep):,} openly licensed kept local')
    tree = _lab_tree_links(root, a.school)  # a link outside the scanned trees only makes a file 'held elsewhere'
    log(f'lab trees: {sum(map(len, tree.values())):,} PDF links')

    T = dict(registered=0, removed_paths=0, freed=0, kept_licensed=0, held_elsewhere=0, held_bytes=0,
             changed=0, quality_mismatch=0, gone=0)
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        infos = {p.path: p for p in api.get_paths_info(REPO, [f'data/{s}.tar' for s in batch], repo_type='dataset', expand=True)}
        rows = []
        for s in batch:
            idx = [json.loads(l) for l in gzip.open(dl(f'index/{s}.jsonl.gz'))]
            p = infos.get(f'data/{s}.tar')
            if not idx or p is None or getattr(getattr(p, 'lfs', None), 'sha256', None) != idx[0]['shard_sha256'] \
                    or p.size != idx[0]['shard_bytes']:
                log(f'shard {s}: not verified against the repo; skipped'); continue
            off = 0
            for m in idx:
                if m['status'] != 'ok':
                    continue
                rows.append((m['sha256'], REPO, f'data/{s}.tar', off, m['bytes'], m['member']))
                off += 512 + (m['bytes'] + 511) // 512 * 512
        rng = random.Random(i)
        for sha, repo, f, off, b, mem in rng.sample(rows, min(a.test_per_batch, len(rows))):
            data = fetch_range(dict(repo=repo, file=f, offset=off, bytes=b, member=mem))
            if hashlib.sha256(data).hexdigest() != sha:
                sys.exit(f'RANGE TEST FAILED {f} {mem}: nothing deleted from this batch')

        now = time.strftime('%Y-%m-%dT%H:%M:%S')
        reg, plan_rm = [], []
        for sha, repo, f, off, b, mem in rows:
            kind = kinds.get(sha, 'pdf')
            rules = f'{kind}:{CQ.PDF_RULES_VERSION if kind == "pdf" else 0}'
            if sha in keep:
                reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); T['kept_licensed'] += 1; continue
            local, inodes, bad = [], {}, False
            for rel in sorted(paths.get(sha, ())):
                fp = root / rel
                try:
                    st = os.lstat(fp)
                except FileNotFoundError:
                    T['gone'] += 1; continue
                if not os.path.isfile(fp) or os.path.islink(fp) or st.st_size != b:
                    bad = True; break
                local.append(fp); inodes[(st.st_dev, st.st_ino)] = st
            if bad:
                T['changed'] += 1; reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); continue
            if not local:
                reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); continue
            # every link of each inode must be known (catalog paths + lab-tree links), or deleting frees nothing
            known = {str(p) for p in local}
            for (_, ino), st in inodes.items():
                known.update(tree.get(ino, ()))
            n_links = {k: sum(1 for p in known if os.lstat(p).st_ino == k[1]) for k in inodes}
            if any(n_links[k] < st.st_nlink for k, st in inodes.items()):
                T['held_elsewhere'] += 1; T['held_bytes'] += b
                reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); continue
            store = local[0].parent.parent if local[0].parent.name == 'objects' else None
            q = CQ.file_quality(local[0], kind, store)
            if 'actual_sha256' in q and (q['actual_sha256'] != sha or q['actual_bytes'] != b):
                T['quality_mismatch'] += 1; reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); continue
            if 'actual_sha256' not in q and hashlib.sha256(local[0].read_bytes()).hexdigest() != sha:
                T['quality_mismatch'] += 1; reg.append((sha, repo, f, off, b, mem, now, kind, None, rules)); continue
            reg.append((sha, repo, f, off, b, mem, now, kind, json.dumps(q, sort_keys=True), rules))
            plan_rm.append((sha, b, sorted(known), sum(st.st_blocks * 512 for st in inodes.values())))
        if not a.apply:
            log(f'batch {i // 20 + 1}: {len(rows):,} verified; would remove {len(plan_rm):,} files '
                f'({sum(x[3] for x in plan_rm) / 2**30:.1f} GiB); totals {T} (dry run)')
            T['freed'] += sum(x[3] for x in plan_rm)
            continue
        # a row with a verdict replaces; one without never overwrites a recorded verdict (its local copy may be gone)
        con.executemany('insert or replace into offloaded values (?,?,?,?,?,?,?,?,?,?)', [r for r in reg if r[8]])
        con.executemany('insert or ignore into offloaded values (?,?,?,?,?,?,?,?,?,?)', [r for r in reg if not r[8]])
        con.commit()                                  # registered (with the quality verdict) BEFORE any local file goes
        T['registered'] += len(reg)
        removed = []
        for sha, b, known, freed in plan_rm:
            for p in known:
                try:
                    os.unlink(p)
                except FileNotFoundError:
                    continue
                removed.append((os.path.relpath(p, root), sha, b, now))
            T['freed'] += freed
        con.executemany('insert or replace into removed values (?,?,?,?)', removed)
        con.commit()
        T['removed_paths'] += len(removed)
        log(f'batch {i // 20 + 1}: shards {batch[0]}..{batch[-1]}; totals {T} ({T["freed"] / 2**30:.1f} GiB freed)')
    log(f'done; totals {T} ({T["freed"] / 2**30:.1f} GiB {"freed" if a.apply else "would be freed"}, '
        f'{T["held_bytes"] / 2**30:.1f} GiB held by links outside the stores and lab trees)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('status')
    f = sub.add_parser('fetch'); f.add_argument('target'); f.add_argument('-o', '--out')
    o = sub.add_parser('offload')
    o.add_argument('--work', required=True, help='node-local working dir for index/plan downloads')
    o.add_argument('--apply', action='store_true')
    o.add_argument('--max-shards', type=int, default=0)
    o.add_argument('--test-per-batch', type=int, default=10)
    o.add_argument('--school', action='append', help='only these schools (repeatable)')
    o.add_argument('--redo-registered', action='store_true',
                   help='also re-check registered shards: copies kept because other links held them can go once those links are gone')
    o.add_argument('--no-keep-licensed', dest='keep_licensed', action='store_false')
    a = ap.parse_args()
    if a.cmd == 'status':
        db = _db()
        if db is None:
            print('no registry yet:', REGISTRY); return
        n, b = db.execute('select count(*), coalesce(sum(bytes),0) from offloaded').fetchone()
        m, mb = db.execute('select count(*), coalesce(sum(bytes),0) from removed').fetchone()
        print(f'registry {REGISTRY}\noffloaded to {REPO}: {n:,} files, {b / 2**30:.1f} GiB\n'
              f'local copies removed: {m:,} paths, {mb / 2**30:.1f} GiB')
    elif a.cmd == 'fetch':
        src = resolve(a.target)  # a path, or a bare sha256
        if a.out:
            Path(a.out).write_bytes(src.read_bytes()); print(a.out)
        else:
            print(src)
    elif a.cmd == 'offload':
        _offload(a)


if __name__ == '__main__':
    main()
