"""Set aside publisher files that are not recorded open access (owner 2026-12-07, D-0117): nothing is deleted and nothing uses or publishes them.

The plan (<plan>/plan.json, written by the read-only find.py beside it) lists every catalog row whose file is one of them. Per row:
  the file moves (os.rename) to <store>/quarantine/publisher-not-open/<its path>; works.status -> 'quarantined_publisher', which is not a local copy for
  the counter, the reader or the study, while the collector may still try the paper's other links; works.file_path and assets.path -> the new path; the
  paper's by_lab links are removed. <store>/quarantine/publisher-not-open/manifest.jsonl records each step, and restore reverses it.
A row that changed since the plan, or whose file another local paper uses, is left as it is and reported.

usage: set_aside_publisher.py apply|check|restore <plan directory> [<school> ...]"""
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ftp_common as F  # noqa: E402

STATUS, DIR = 'quarantined_publisher', Path('quarantine') / 'publisher-not-open'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()


def connect(store):
    db = sqlite3.connect(str(store / 'catalog.sqlite'), timeout=120)
    db.execute('PRAGMA busy_timeout=120000')
    return db


def swap(db, store, wid, old, new):
    """One paper's status and path, (status, path) -> (status, path), in one transaction; False when the row is not as expected."""
    with F.catalog_lock(store):
        try:
            n = db.execute('UPDATE works SET status=?, file_path=? WHERE id=? AND status=? AND file_path=?', (*new, wid, *old)).rowcount
            m = db.execute('UPDATE assets SET path=? WHERE work_id=? AND path=?', (new[1], wid, old[1])).rowcount
            if n != 1 or m != 1:
                db.rollback()
                return False
            db.commit()
            return True
        except sqlite3.Error:
            db.rollback()
            raise


def apply(store, rows):
    n, db = Counter(), connect(store)
    F.backup_catalog(store, 'before-publisher-set-aside')
    (store / DIR).mkdir(parents=True, exist_ok=True)
    with open(store / DIR / 'manifest.jsonl', 'a') as man:
        for r in rows:
            wid, fp = r['id'], r['file_path']
            others = db.execute("SELECT count(*) FROM works WHERE file_path=? AND id<>? AND status IN ('downloaded','fulltext_xml')", (fp, wid)).fetchone()[0]
            cur = db.execute('SELECT status, file_path FROM works WHERE id=?', (wid,)).fetchone()
            if not cur or cur[0] not in F.LOCAL or cur[1] != fp or others or not (store / fp).is_file() or sha(store / fp) != r['sha256']:
                n['left_as_it_was'] += 1
                print(json.dumps(dict(work=wid, left=cur, other_papers=others)), flush=True)
                continue
            new = str(DIR / fp)
            (store / new).parent.mkdir(parents=True, exist_ok=True)
            links = [dict(link=str(x), target=os.readlink(x)) for x in (store / 'by_lab').glob(f"*/{r['year']}--{wid}.*") if x.is_symlink()]
            # written before the change: an interrupted run can always be reversed (restore skips a row that was never moved)
            man.write(json.dumps(dict(at=F.now(), work_id=wid, old_status=cur[0], original_path=fp, quarantine_path=new, sha256=r['sha256'], url=r['url'],
                                      by_lab_links=links, why='publisher copy not recorded open access (owner 2026-12-07, D-0117)')) + '\n')
            man.flush()
            os.rename(store / fp, store / new)
            try:
                done = swap(db, store, wid, (cur[0], fp), (STATUS, new))
            except Exception:
                os.rename(store / new, store / fp)
                raise
            if not done:
                os.rename(store / new, store / fp)
                n['left_as_it_was'] += 1
                continue
            for x in links:
                os.unlink(x['link'])
            n['set_aside'] += 1
    db.close()
    return n


def check(store, rows):
    n, db = Counter(), connect(store)
    for r in rows:
        cur, new = db.execute('SELECT status, file_path FROM works WHERE id=?', (r['id'],)).fetchone(), str(DIR / r['file_path'])
        ok = cur == (STATUS, new) and not (store / r['file_path']).exists() and sha(store / new) == r['sha256']
        n['ok' if ok else 'not_set_aside'] += 1
    db.close()
    return n


def restore(store, rows):
    want, n, db = {r['id'] for r in rows}, Counter(), connect(store)
    for m in map(json.loads, open(store / DIR / 'manifest.jsonl')):
        old, new = store / m['original_path'], store / m['quarantine_path']
        if m['work_id'] not in want or not new.exists() or old.exists():
            continue
        os.rename(new, old)
        if not swap(db, store, m['work_id'], (STATUS, m['quarantine_path']), (m['old_status'], m['original_path'])):
            os.rename(old, new)
            n['changed_since'] += 1
            continue
        for x in m['by_lab_links']:
            if not os.path.lexists(x['link']):
                os.symlink(x['target'], x['link'])
        n['restored'] += 1
    db.close()
    return n


def main(action, plan, schools):
    rows = json.loads((Path(plan) / 'plan.json').read_text())['rows']
    for s in schools or sorted({r['school'] for r in rows}):
        n = dict(apply=apply, check=check, restore=restore)[action](Path(F.FT) / s, [r for r in rows if r['school'] == s])
        print(json.dumps(dict(school=s, action=action, **n)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
