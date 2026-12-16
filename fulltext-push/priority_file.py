"""Priority file for the download loops (2026-11-03, owner): the link-only papers still waiting in the download queue go first.

A link-only paper is a reader row of a release (reader/<school>.jsonl.gz) with decision 'link', no stored copy and a link_basis
other than 'confirmed_copy': the site links to an open copy confirmed at the source, and we hold no local copy. It is *queued* when
the release's unavailability ledger (hierarchy/<school>/unavailable.jsonl.gz) gives it reason_code found_awaiting_download or
pending_retry. Every other ledger code is left out: the policy-blocked ones (robots_disallowed, bot challenge, login, paywall_only)
must stay blocked, and the rest has nothing queued to attempt.

usage: priority_file.py <school> [<school> ...] [--release DIR] [--out-dir DIR] [--store DIR] [--measure]
  (2026-12-10) uncopied works whose catalog holds a never-attempted candidate are listed first, for every school.
  writes <out-dir>/<school>-priority-work-ids.tsv (default out-dir = FT_RAW; default release = RELEASES/latest):
  '#' comment lines, then work_id TAB paper key TAB reason_code TAB link_basis. --measure prints the per-school counts instead.
"""
import gzip, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ftp_common as F

QUEUED = ('found_awaiting_download', 'pending_retry')
BLOCKED = ('open_copy_robots_disallowed', 'open_copy_bot_challenge', 'open_copy_behind_login', 'paywall_only')


def priority_path(school, out_dir=None):
    return Path(out_dir or F.P.FT_RAW) / f'{school}-priority-work-ids.tsv'


def release_dir(release=None):
    return Path(release) if release else (Path(F.P.RELEASES) / 'latest').resolve()


def link_only_rows(school, release):
    """[(reader row, ledger record or None)] for the school's link-only papers in the release."""
    release = Path(release)
    led = {}
    with gzip.open(release / 'hierarchy' / school / 'unavailable.jsonl.gz', 'rt') as f:
        for line in f:
            r = json.loads(line)
            led[r['key']] = r
    out = []
    with gzip.open(release / 'reader' / f'{school}.jsonl.gz', 'rt') as f:
        for line in f:
            r = json.loads(line)
            if r.get('decision') == 'link' and not r.get('stored_copy') and r.get('link_basis') not in (None, 'confirmed_copy'):
                out.append((r, led.get(r['key'])))
    return out


def classify(rec):
    """'queued' | 'blocked' | 'other' | 'no_ledger' for a ledger record."""
    if rec is None:
        return 'no_ledger'
    code = rec.get('reason_code')
    return 'queued' if code in QUEUED else 'blocked' if code in BLOCKED else 'other'


def measure(school, release):
    n = Counter()
    for r, rec in link_only_rows(school, release):
        c = classify(rec)
        n['total'] += 1
        n[c] += 1
        if c == 'queued':
            n[rec['reason_code']] += 1
        if c in ('blocked', 'other'):
            n['code:' + rec['reason_code']] += 1
    return dict(n)


def queued_entries(school, release):
    return [(rec['work_id'], r['key'], rec['reason_code'], r['link_basis'])
            for r, rec in link_only_rows(school, release) if classify(rec) == 'queued' and rec.get('work_id')]


def untried_entries(school, store=None):
    """[(work_id, '', 'untried_candidate', source)] for the school's uncopied catalog works that hold a candidate URL never attempted
    (2026-12-10, owner: "prioritize the reruns"). A loop restarts every ~44 min and walks the lab papers from the top, so links found by
    a later search (the 12-09 rerun: DSpace REST, S2/arXiv bulk, PubMed) at the far end of a large school's list waited for days.
    Only the order changes: the collector's robots, pacing, paused hosts and identity checks are unchanged."""
    import sqlite3
    db_path = Path(store or F.P.store(school)) / 'catalog.sqlite'
    if not db_path.exists():
        return []
    local = tuple(F.LOCAL)
    marks = ','.join('?' * len(local))
    db = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True, timeout=120)
    try:
        rows = db.execute(
            f"select c.work_id, min(c.metadata_source) from candidates c join works w on w.id=c.work_id where w.status not in ({marks}) "
            "and not exists (select 1 from attempts a where a.work_id=c.work_id and a.url=c.url) group by c.work_id", local).fetchall()
    finally:
        db.close()
    return [(w, '', 'untried_candidate', Path(m or 'unknown').name[:80]) for w, m in rows if w]


def write(school, release, out_dir=None, store=None):
    """Untried catalog candidates first, then the release's queued link-only papers (a school the release does not hold yet: only the first)."""
    untried = untried_entries(school, store)
    try:
        queued = queued_entries(school, release)
    except FileNotFoundError:
        queued = []
    seen, rows = set(), []
    for r in untried + queued:
        if r[0] not in seen:
            seen.add(r[0])
            rows.append(r)
    p = priority_path(school, out_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(f'# {school}: {len(untried)} uncopied works with untried candidates, then link-only papers queued in release {Path(release).name}\n'
                   + ''.join('\t'.join(r) + '\n' for r in rows))
    tmp.replace(p)
    return p, len(rows)


def read_ids(path):
    """The work ids of a priority file (first column; blank and '#' lines skipped)."""
    ids = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            ids.append(line.split('\t')[0].strip())
    return list(dict.fromkeys(i for i in ids if i))


def main(argv):
    args = list(argv)
    opts = {}
    for flag in ('--release', '--out-dir', '--store'):
        if flag in args:
            i = args.index(flag)
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    do_measure = '--measure' in args
    schools = [a for a in args if not a.startswith('--')]
    rel = release_dir(opts.get('--release'))
    for s in schools:
        if do_measure:
            print(s, json.dumps(measure(s, rel), sort_keys=True))
        else:
            p, n = write(s, rel, opts.get('--out-dir'), opts.get('--store'))
            print(json.dumps(dict(school=s, release=rel.name, file=str(p), queued=n)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
