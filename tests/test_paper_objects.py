"""tools/paper_objects.py: store objects offloaded to Hugging Face stay readable (no network: fetch_range is faked)."""
import hashlib
import importlib
import sqlite3

import pytest


@pytest.fixture
def PO(tmp_path, monkeypatch):
    monkeypatch.setenv('PAPER_OBJECTS_REGISTRY', str(tmp_path / 'reg.sqlite'))
    monkeypatch.setenv('PAPER_OBJECTS_CACHE', str(tmp_path / 'cache'))
    import paper_objects
    m = importlib.reload(paper_objects)
    data = b'%PDF-1.5 offloaded paper'
    sha = hashlib.sha256(data).hexdigest()
    con = sqlite3.connect(tmp_path / 'reg.sqlite'); con.executescript(m.SCHEMA)
    con.execute('insert into offloaded (sha256, repo, file, offset, bytes, member, offloaded_at) values (?,?,?,?,?,?,?)', (sha, m.REPO, 'data/x/x-00000.tar', 0, len(data), sha + '.pdf', 'now'))
    con.commit(); con.close()
    calls = []
    def fake(r, tries=4):
        calls.append(r)
        return data
    monkeypatch.setattr(m, 'fetch_range', fake)
    m._test = dict(data=data, sha=sha, calls=calls)
    return m


def test_local_file_wins(PO, tmp_path):
    f = tmp_path / 'objects' / ('a' * 64 + '.pdf'); f.parent.mkdir(); f.write_bytes(b'local')
    assert PO.exists(f) and PO.resolve(f) == f and PO.read_bytes(f) == b'local' and not PO.is_offloaded(f)
    assert PO._test['calls'] == []


def test_offloaded_file_is_fetched_once_and_verified(PO, tmp_path):
    t = PO._test
    gone = tmp_path / 'store' / 'objects' / (t['sha'] + '.pdf')
    assert not gone.exists() and PO.exists(gone) and PO.is_offloaded(gone) and PO.size(gone) == len(t['data'])
    assert PO.read_bytes(gone) == t['data'] and PO.read_bytes(gone) == t['data']
    assert len(t['calls']) == 1                                        # second read is served from the cache
    assert str(PO.resolve(gone)).startswith(str(tmp_path / 'cache'))  # never written back to the store


def test_by_lab_link_and_bare_sha(PO, tmp_path):
    t = PO._test
    link = tmp_path / 'by_lab' / 'w1.pdf'; link.parent.mkdir()
    link.symlink_to(tmp_path / 'objects' / (t['sha'] + '.pdf'))   # dangling: its target was offloaded
    assert PO.exists(link) and PO.read_bytes(link) == t['data']
    assert PO.read_bytes(t['sha']) == t['data']


def test_unknown_missing_file_raises(PO, tmp_path):
    p = tmp_path / ('b' * 64 + '.pdf')
    assert not PO.exists(p) and PO.size(p) is None
    with pytest.raises(FileNotFoundError):
        PO.resolve(p)


def test_corrupt_fetch_is_rejected(PO, tmp_path, monkeypatch):
    monkeypatch.setattr(PO, 'fetch_range', lambda r, tries=4: b'not the paper')
    with pytest.raises(OSError, match='do not match'):
        PO.resolve(tmp_path / (PO._test['sha'] + '.pdf'))


def test_cache_refuses_shared_drive(PO, monkeypatch):
    monkeypatch.setenv('PAPER_OBJECTS_CACHE', '/n/fs/resemble/x-cache')
    with pytest.raises(RuntimeError, match='shared drive'):
        PO.cache_dir()


def test_copy_quality_counts_an_offloaded_copy_from_its_recorded_verdict(PO, tmp_path, monkeypatch):
    import json
    import copy_quality as CQ
    monkeypatch.setitem(__import__('sys').modules, 'paper_objects', PO)
    t = PO._test
    con = sqlite3.connect(tmp_path / 'reg.sqlite')
    con.execute('update offloaded set kind=?, quality=?, rules=?', ('pdf', json.dumps(dict(ok=True, reason=None)), f'pdf:{CQ.PDF_RULES_VERSION}'))
    con.commit(); con.close()
    store = tmp_path / 'store'; (store / 'objects').mkdir(parents=True)
    asset = dict(kind='pdf', path=f'objects/{t["sha"]}.pdf', sha256=t['sha'], bytes=len(t['data']), identity_check='pass')
    got, q = CQ.catalog_copy(store, dict(status='downloaded'), [asset])
    assert got == asset and q['ok'] and t['calls'] == []          # counted without any download
    con = sqlite3.connect(tmp_path / 'reg.sqlite'); con.execute("update offloaded set rules='pdf:old'"); con.commit(); con.close()
    q = CQ.file_quality(store / asset['path'], 'pdf')               # rules changed: checked again on a fetched copy
    assert len(t['calls']) == 1 and q['actual_sha256'] == t['sha']


def test_missing_and_not_offloaded_is_still_missing(PO, tmp_path):
    import copy_quality as CQ
    assert CQ.file_quality(tmp_path / ('c' * 64 + '.pdf'), 'pdf') == dict(ok=False, reason='asset_missing')


def test_vendored_extract_reads_a_fetched_copy_and_keeps_the_key(PO, tmp_path, monkeypatch):
    import types
    t = PO._test
    seen = []
    fs = types.SimpleNamespace(FT=tmp_path / 'ft', extract=lambda job: (seen.append(job[0]) or (job[0], job[1], {'body': 'x'}, {})))
    monkeypatch.setitem(__import__('sys').modules, 'fulltext_store', fs)
    rel = f'berkeley/objects/{t["sha"]}.pdf'
    path, kind, sec, flags = PO.vendored_extract((rel, 'pdf', 'T'))
    assert path == rel and sec == {'body': 'x'} and seen[0].startswith(str(tmp_path / 'cache'))
    (fs.FT / 'x').mkdir(parents=True); (fs.FT / 'x' / 'a.pdf').write_bytes(b'local')
    assert PO.vendored_extract(('x/a.pdf', 'pdf', 'T'))[0] == 'x/a.pdf' and seen[-1] == 'x/a.pdf'
