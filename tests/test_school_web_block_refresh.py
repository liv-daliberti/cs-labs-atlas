"""A running collector must honor a refusal another collector has persisted."""
import zlib

import pytest
import requests

import school_web as W


@pytest.mark.parametrize('legacy', [False, True])
def test_new_cross_process_refusal_prevents_next_uncached_get(tmp_path, monkeypatch, legacy):
    monkeypatch.setattr(W, 'db_path', lambda key: tmp_path / 'captures.sqlite')
    monkeypatch.setattr(W, '_blocked', set())
    reader = W.con('test')
    writer = W.con('test')
    if legacy:
        writer.execute('insert into live values (?,?,?,?,?,?,?)', (
            'https://example.org/denied', 'now', 403, None, 'text/html', zlib.compress(b'Forbidden'), None))
    else:
        writer.execute('insert into blocked values (?,?,?)', (
            'example.org', 'now', 'HTTP 429 access refusal at https://example.org/denied'))
    writer.commit()
    # Separate processes do not share school_web._blocked.
    W._blocked.clear()
    monkeypatch.setattr(requests, 'get', lambda *args, **kwargs: pytest.fail('network request after persisted host refusal'))
    assert W.live(reader, 'https://example.org/new-person') is None
    reader.close()
    writer.close()
