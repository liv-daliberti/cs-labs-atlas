"""Publisher files that are not open are set aside reversibly (owner 2026-12-07)."""
import hashlib
import sqlite3

import ftp_common as F
import set_aside_publisher as S


def make(tmp_path):
    store = tmp_path / 'x'
    (store / 'objects').mkdir(parents=True); (store / 'by_lab/lab').mkdir(parents=True)
    db = sqlite3.connect(store / 'catalog.sqlite')
    db.execute('CREATE TABLE works (id TEXT PRIMARY KEY, status TEXT, file_path TEXT, year INT)')
    db.execute('CREATE TABLE assets (work_id TEXT, path TEXT, sha256 TEXT)')
    rows = []
    for w, body, path in (('a', b'A', 'objects/a.pdf'), ('b', b'B', 'objects/b.pdf'), ('c', b'B', 'objects/b.pdf')):
        (store / path).write_bytes(body)
        db.execute("INSERT INTO works VALUES (?,'downloaded',?,2020)", (w, path)); db.execute('INSERT INTO assets VALUES (?,?,?)', (w, path, 'x'))
        rows.append(dict(id=w, file_path=path, sha256=hashlib.sha256(body).hexdigest(), url='u', year=2020))
    db.commit(); db.close()
    (store / 'by_lab/lab/2020--a.pdf').symlink_to('../../objects/a.pdf')
    return store, rows


def state(store):
    db = sqlite3.connect(store / 'catalog.sqlite')
    return dict((r[0], r[1:]) for r in db.execute('SELECT w.id,w.status,w.file_path,a.path FROM works w JOIN assets a ON a.work_id=w.id'))


def test_set_aside_check_and_restore(tmp_path, monkeypatch):
    store, rows = make(tmp_path); before = state(store)
    monkeypatch.setattr(F, 'backup_catalog', lambda *a: None)
    assert S.apply(store, rows[:2]) == {'set_aside': 1, 'left_as_it_was': 1}   # b's file is also c's, so it stays
    new = 'quarantine/publisher-not-open/objects/a.pdf'
    assert state(store)['a'] == ('quarantined_publisher', new, new) and state(store)['b'] == before['b']
    assert S.STATUS not in F.LOCAL and (store / new).read_bytes() == b'A' and not (store / 'objects/a.pdf').exists()
    assert not list((store / 'by_lab/lab').iterdir())
    assert S.check(store, rows[:1]) == {'ok': 1} and S.apply(store, rows[:1]) == {'left_as_it_was': 1}
    assert S.restore(store, rows[:1]) == {'restored': 1}
    assert state(store) == before and (store / 'by_lab/lab/2020--a.pdf').read_bytes() == b'A'
