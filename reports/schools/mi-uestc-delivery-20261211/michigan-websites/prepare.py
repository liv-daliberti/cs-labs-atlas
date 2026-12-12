"""Inventory every retained Michigan website kind against original source bytes.

This writes source-worker review leads only. No store, managed view, audit,
native output, URL, provenance, member or paper is changed.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import zlib


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    runpy.run_path(str(tools / 'school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    import evidence_store as E
    import lab_websites as W
    from bs4 import BeautifulSoup

    candidate = P.SCRATCH / 'michigan-stage5-close-20261209/native-32833651'
    seal = json.loads((candidate / 'input-seal.json').read_text())
    board = json.loads((candidate / 'repair-board.json').read_text())
    view = P.reviewed_path('lab-websites.json', 'michigan', code=Path(seal['overlay']))
    rows = json.loads(view.read_text())['labs']
    source_store = Path(board['private_store']['path'])
    assert sha(source_store) == board['private_store']['sha256']
    stored = {record['pi']: dict(id=ident, container=container, entry_key=entry_key, record=record)
              for ident, container, _, entry_key, _, record in E.find('michigan', 'lab-websites.json', stores_dir=source_store.parents[1])}
    assert len(stored) == len(rows) == 381
    assert all(stored[row['pi']]['record'] == row for row in rows)
    args.out.mkdir(exist_ok=False)
    originals = args.out / 'originals'
    originals.mkdir()
    wanted = {row['sha256'] for row in rows if row.get('sha256')}
    bodies = {}
    databases = list(W.capture_stores('michigan'))
    databases.extend(P.data(name, 'michigan') for name in ('school-captures.sqlite', 'cs-related-captures.sqlite',
                     'listings-captures.sqlite', 'labpage-captures.sqlite', 'pubs-pages.sqlite'))
    for database in dict.fromkeys(databases):
        if not database.is_file():
            continue
        with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as connection:
            connection.row_factory = sqlite3.Row
            for table in ('live', 'captures', 'pages'):
                columns = {r[1] for r in connection.execute('pragma table_info(' + table + ')')}
                blob = next((c for c in ('raw_zlib', 'content', 'body') if c in columns), None)
                status = next((c for c in ('http_status', 'status') if c in columns), None)
                if not blob or 'sha256' not in columns:
                    continue
                missing = sorted(wanted - bodies.keys())
                for offset in range(0, len(missing), 100):
                    batch = missing[offset:offset + 100]
                    for record in connection.execute('select * from ' + table + ' where sha256 in (' + ','.join('?' for _ in batch) + ')', batch):
                        if not record[blob] or (status and record[status] != 200):
                            continue
                        raw = record[blob]
                        try:
                            raw = zlib.decompress(raw)
                        except zlib.error:
                            pass
                        digest = hashlib.sha256(raw).hexdigest()
                        if digest != record['sha256']:
                            continue
                        path = originals / (digest + '.raw')
                        if not path.exists():
                            path.write_bytes(raw)
                        metadata = {k: record[k] for k in record.keys() if k != blob and not isinstance(record[k], bytes)}
                        bodies[digest] = dict(raw=raw, original=str(path), database=str(database), table=table, metadata=metadata)
    cases = []
    for row in rows:
        original = bodies.get(row.get('sha256'))
        case = dict(person=row['pi'], before=stored[row['pi']], source_available=original is not None,
                    current_kind=row.get('kind'), current_code=row.get('reason_code'))
        if original:
            raw = original['raw']
            visible = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
            soup = BeautifulSoup(visible, 'html.parser')
            title = ' '.join(soup.title.get_text(' ', strip=True).split()) if soup.title else ''
            headings = [' '.join(tag.get_text(' ', strip=True).split()) for tag in soup.find_all(['h1', 'h2', 'h3'])]
            links = [dict(text=tag.get_text(' ', strip=True), href=tag['href']) for tag in soup.find_all('a', href=True)
                     if any(word in tag.get_text(' ', strip=True).lower() for word in ('people', 'members', 'students', 'postdoc', 'team', 'alumni', 'group', 'lab'))]
            for tag in soup(['script', 'style', 'nav', 'footer']):
                tag.decompose()
            text_path = originals / (row['sha256'] + '.txt')
            text_path.write_text(' '.join(soup.get_text(' ', strip=True).split()) + '\n')
            proposed = W.site_kind(row.get('url'), title, W.school_domains('michigan'), W.dept_hosts('michigan'))
            case.update(source={k: v for k, v in original.items() if k != 'raw'}, title=title, headings=headings,
                        literal_links=links, text_path=str(text_path), stock_title_kind=proposed,
                        kind_mismatch=proposed != row.get('kind'))
        cases.append(case)
    receipt = dict(source_worker='codex-mi-uestc-finish-1211', candidate=str(candidate),
        baseline_view=dict(path=str(view), sha256=sha(view)), source_store=board['private_store'],
        cases=cases, count=len(cases), source_bodies=len(bodies),
        missing_sources=[c['person'] for c in cases if not c['source_available'] and c['before']['record'].get('url')],
        proposed_classification_counts=dict(collections.Counter(c.get('stock_title_kind') for c in cases)),
        scientific_operations_authored=0, canonical_writes=0, status='source_worker_inventory_pending_full_read')
    with (args.out / 'inventory.json').open('x') as stream:
        stream.write(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    assert sha(source_store) == board['private_store']['sha256']
    print(args.out / 'inventory.json', receipt['source_bodies'], receipt['missing_sources'])


if __name__ == '__main__':
    main()
