"""Retain exact cited PSU capture rows without replacing concurrent captures.

Defaults to a read-only plan. --apply inserts missing verified rows only, after
an SQLite backup, and reads every cited hash back from the canonical stores.
"""
import argparse
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    assert P.overlay_main() is None, 'Run against canonical paths'
    report = Path(__file__).resolve().parent
    private = P.SCRATCH / 'psu-stage4-1213' / 'overlay'
    school_tree = private / 'school-data'
    # Route both sets of paths through the project's school layout helper.
    src_path = (school_tree / P.school_part('psu', 'raw').relative_to(P.schools_base())) / 'school-captures.sqlite'
    dst_path = P.data('school-captures.sqlite', 'psu')
    lab_path = P.data('labpage-audit-captures.sqlite', 'psu')
    src = sqlite3.connect(src_path.as_uri() + '?mode=ro', uri=True)
    dst = sqlite3.connect(dst_path, timeout=60)
    lab = sqlite3.connect(lab_path.as_uri() + '?mode=ro', uri=True)
    refs = sorted({(s['source']['url'], s['source']['sha256']) for s in json.loads((report / 'source-review.json').read_text()) if s['accepted']})
    def present(url, sha):
        return dst.execute('select 1 from live where status=200 and url=? and sha256=? union all select 1 from captures where http_status=200 and capture_url=? and sha256=?', (url, sha, url, sha)).fetchone() or lab.execute('select 1 from captures where status=200 and (url=? or capture_url=?) and sha256=?', (url, url, sha)).fetchone()
    additions = []
    for url, sha in refs:
        if present(url, sha):
            continue
        found = False
        for table, status in [('live', 'status'), ('captures', 'http_status')]:
            cols = [x[1] for x in src.execute(f'pragma table_info({table})')]
            for row in src.execute(f'select * from {table} where {status}=200 and sha256=? and {"url" if table == "live" else "capture_url"}=?', (sha, url)):
                item = dict(zip(cols, row))
                assert hashlib.sha256(zlib.decompress(item['raw_zlib'])).hexdigest() == sha
                additions.append((table, cols, row))
                found = True
                break
            if found:
                break
        assert found, f'No original source bytes for {sha}'
    plan = dict(canonical=str(dst_path), private=str(src_path), cited_hashes=len({sha for _, sha in refs}), cited_url_hash_pairs=len(refs),
                missing_rows=len(additions), apply=args.apply,
                rows=[dict(table=t, sha256=dict(zip(c, r))['sha256'], url=dict(zip(c, r)).get('capture_url') or dict(zip(c, r))['url']) for t, c, r in additions])
    if args.apply:
        backup = P.SCRATCH / 'psu-stage4-1213' / 'canonical-captures-before-retention.sqlite'
        if not backup.exists():
            with sqlite3.connect(backup) as b:
                dst.backup(b)
        with dst:
            for table, cols, row in additions:
                placeholders = ','.join('?' for _ in cols)
                dst.execute(f'insert or ignore into {table} ({",".join(cols)}) values ({placeholders})', row)
            assert all(present(url, sha) for url, sha in refs), 'Capture-key conflict: transaction rolled back'
        plan['all_cited_url_hash_pairs_retained'] = True
        (report / 'source-retention-receipt.json').write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(plan, indent=2))


if __name__ == '__main__':
    main()
