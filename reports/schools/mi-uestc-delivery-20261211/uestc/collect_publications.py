"""Capture literal UESTC publication-page links through the shared archive lane.

The faculty host's recorded live challenge is preserved. Only links present in
retained originals are queried; no live request, guessed path, or identity
acceptance is made. Progress is restartable and original receipts are retained.
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import time
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--max-cases', type=int, default=30)
    args = parser.parse_args()
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    import atlas_paths as P

    board = json.loads(args.board.read_text())
    board_sha = hashlib.sha256(args.board.read_bytes()).hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    database = args.output / 'captures.sqlite'
    progress_path = args.output / 'progress.json'
    if not database.exists():
        with sqlite3.connect(P.data('school-captures.sqlite', 'uestc').resolve().as_uri() + '?mode=ro', uri=True) as source:
            with sqlite3.connect(database) as destination:
                source.backup(destination)
    W.db_path = lambda _: database
    connection = W.con('uestc')
    if progress_path.exists():
        progress = json.loads(progress_path.read_text())
        if progress['source_board_sha256'] != board_sha:
            raise ValueError('Source board changed; retain this run and choose a new output directory')
    else:
        progress = dict(source_board_sha256=board_sha, source_board=str(args.board), cases={},
                        canonical_writes=0, live_requests=0, identity_decisions=0)

    def save():
        progress['updated_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        temporary = progress_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + '\n')
        temporary.replace(progress_path)

    count, started = 0, time.monotonic()
    for case in board['cases']:
        if progress['cases'].get(case['pi'], {}).get('status'):
            continue
        if count >= args.max_cases or time.monotonic() - started > 660:
            break
        links = [r for r in case['literal_links']
                 if re.search(r'论文|paper publications', r['link_text'], re.I)
                 and (urlsplit(r['url']).hostname or '').endswith('.uestc.edu.cn')]
        if not links:
            progress['cases'][case['pi']] = dict(status='no_literal_publication_link_in_this_board',
                                                academic_absence_inferred=False)
            save()
            continue
        # The exact target is the final retained anchor occurrence; no scheme,
        # path, locale or endpoint is synthesized.
        selected = links[-1]
        target = selected['url']
        result = dict(literal_source=selected, requested_url=target, cdx_rows=[], captures=[])
        progress['cases'][case['pi']] = result
        save()
        rows = W.cdx_rows(connection, target, frm='2016', to='2026')
        result['cdx_rows'] = rows
        unique = {r['timestamp']: r for r in rows}
        chosen = [unique[k] for k in sorted(unique)[-1:]]
        for observation in chosen:
            capture, status, digest, _ = W.capture(connection, observation['timestamp'], observation['original'], target, 'stage5-owned-publications')
            result['captures'].append(dict(url=capture, status=status, sha256=digest))
        result['status'] = 'captured' if result['captures'] else 'no_archived_capture_found'
        result['academic_absence_inferred'] = False
        count += 1
        save()
        print(json.dumps(dict(pi=case['pi'], status=result['status'], captures=result['captures']), ensure_ascii=False), flush=True)
    connection.close()
    save()


if __name__ == '__main__':
    main()
