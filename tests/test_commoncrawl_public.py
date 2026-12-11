import json
import sqlite3

import pytest

import commoncrawl_public as C


QUERY = 'https://index.commoncrawl.org/CC-MAIN-2018-22-index?url=csd.cs.cmu.edu%2Fdirectory%2Ffaculty&output=json&filter=status%3A200&matchType=exact'


def database():
    db = sqlite3.connect(':memory:')
    db.execute('create table responses(url text primary key,fetched_at text,status int,sha256 text,raw_zlib blob,headers text)')
    return db


def test_approval_is_scoped_to_the_actual_owner_decision(tmp_path):
    path = tmp_path / 'approval.json'
    with pytest.raises(C.Pending):
        C.authorization('cmu', path)
    path.write_text(json.dumps(dict(decision='D-0145', schools=['cmu'])))
    assert C.authorization('cmu', path)['decision'] == 'D-0145'
    with pytest.raises(C.Pending):
        C.authorization('unapproved', path)
    path.write_text(json.dumps(dict(decision='D-0145', schools=['cmu'], halted=dict(reason='SlowDown'))))
    with pytest.raises(C.Pending, match='halted'):
        C.authorization('cmu', path)


@pytest.mark.parametrize('status', [301, 401, 403, 429, 503])
def test_refusal_is_retained_and_not_retried(status):
    db = database()
    calls = []
    def http(url):
        calls.append(url)
        return status, {}, b'refused'
    for _ in range(2):
        with pytest.raises(C.Pending):
            C.cached_get(db, QUERY, http)
    assert calls == [QUERY]
    assert db.execute('select status from responses').fetchone()[0] == status
    db.execute("update responses set fetched_at='2020-01-01T00:00:00+00:00'")
    with pytest.raises(C.Pending):
        C.cached_get(db, QUERY, http, retry_transient=True)
    assert calls == [QUERY]  # even an explicit delayed retry cannot override a stop


def test_only_explicit_no_capture_message_means_an_empty_index():
    db = database()
    assert C.cached_get(db, QUERY, lambda u: (404, {}, b'{"message":"No Captures found for: csd.cs.cmu.edu/directory/faculty"}')) == b''
    with pytest.raises(C.Pending):
        C.cached_get(database(), QUERY, lambda u: (404, {}, b'No handler for collection'))


def test_records_must_match_the_requested_url_and_actual_year():
    row = dict(timestamp='20180601010203', status='200', url='https://www.csd.cs.cmu.edu/directory/faculty')
    encode = lambda x: json.dumps(x).encode()
    assert C.query_rows(encode(row), 2018, 'csd.cs.cmu.edu/directory/faculty') == [row]
    for change in [dict(timestamp='20170601010203'), dict(status='302'), dict(url='https://example.org/another-page')]:
        with pytest.raises(C.Pending):
            C.query_rows(encode({**row, **change}), 2018, 'csd.cs.cmu.edu/directory/faculty')
    with pytest.raises(C.Pending):
        C.query_rows(b'<title>Login required</title>', 2018)


def test_wildcards_and_other_endpoints_are_rejected():
    assert C.index_query(QUERY) == (2018, 'csd.cs.cmu.edu/directory/faculty')
    for bad in [QUERY.replace('index.commoncrawl.org', 'other.example'), QUERY.replace('matchType=exact', 'matchType=prefix'), QUERY.replace('faculty', '*')]:
        with pytest.raises(C.Pending):
            C.index_query(bad)


def test_cached_bytes_are_verified_and_login_pages_are_not_index_data():
    db = database()
    C.cached_get(db, QUERY, lambda u: (200, {}, b''))
    db.execute("update responses set sha256='corrupt'")
    with pytest.raises(C.Pending, match='hash mismatch'):
        C.cached_get(db, QUERY)
    with pytest.raises(C.Pending, match='Login'):
        C.valid_response(200, b'<form action="login"><input type="password"></form>')


def test_transient_retry_is_explicit_delayed_and_preserves_the_old_receipt():
    db = database()
    with pytest.raises(C.Pending):
        C.cached_get(db, QUERY, lambda u: (504, {}, b'timed out'))
    calls = []
    def recovered(url):
        calls.append(url)
        return 200, {}, b''
    with pytest.raises(C.Pending):
        C.cached_get(db, QUERY, recovered, retry_transient=True)
    assert not calls
    db.execute("update responses set fetched_at='2020-01-01T00:00:00+00:00'")
    assert C.cached_get(db, QUERY, recovered, retry_transient=True) == b''
    assert len(calls) == 1
    assert db.execute('select status from response_history').fetchone()[0] == 504


def test_run_resumes_past_cached_unknown_collections_without_repeating_them(tmp_path, monkeypatch):
    approval = tmp_path / 'approval.json'
    approval.write_text(json.dumps(dict(decision='D-0145', schools=['cmu'])))
    monkeypatch.setattr(C.W, 'con', lambda key: None)
    monkeypatch.setattr(C.W, 'robots_row', lambda c, host: (200, 'User-agent: *\nAllow: /'))
    monkeypatch.setattr(C.S, 'get', lambda key: dict(web=dict(domains=['cmu.edu'])))
    monkeypatch.setattr(C.S, 'host_use', lambda key, host: 'live')
    queries = [QUERY.replace('2018-22', '2018-' + week) for week in ['05', '09', '13', '17']]
    calls = []
    def unavailable(url):
        calls.append(url)
        return (200, {}, b'User-agent: *\nDisallow: /') if url.endswith('robots.txt') else (504, {}, b'timeout')
    out = tmp_path / 'results'
    with pytest.raises(C.Pending, match='Three new'):
        C.run('cmu', queries, out, approval, unavailable)
    assert len(calls) == 4  # robots plus three bounded queries
    calls.clear()
    row = dict(timestamp='20180401010203', status='200', url='https://csd.cs.cmu.edu/directory/faculty')
    def available(url):
        calls.append(url)
        return 200, {}, json.dumps(row).encode()
    with pytest.raises(C.Pending, match='remain unknown'):
        C.run('cmu', queries, out, approval, available)
    assert calls == [queries[-1] + '&limit=3']
    saved = json.loads((out / 'index-results.json').read_text())
    assert saved[0]['records'] == [row] and saved[0]['discovery_only']
