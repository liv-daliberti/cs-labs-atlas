"""Faculty role tooltips are checked against a unique element in original bytes."""
import hashlib
import sqlite3
import zlib

import pytest

import cs_related_school as C


def source():
    raw = b'<a href="/faculty/avery" title="Avery Scientist | Associate Professor of Computing">Avery Scientist</a>'
    sha = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text, capture_url text, http_status int, raw_zlib blob)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob, status int)')
    db.execute('insert into live values (?,?,?,?)', ('https://school.example/faculty', sha, zlib.compress(raw), 200))
    entry = dict(name='Avery Scientist', unit='CS', url='https://school.example/faculty', sha256=sha,
                 observed='20261203', quote='Avery Scientist | Associate Professor of Computing', ladder=True,
                 html_attribute=dict(selector='a[href="/faculty/avery"]', attribute='title'))
    return db, entry


def test_original_tooltip_role_is_supported_and_retains_its_selector():
    db, entry = source()
    try:
        facts = C.hand_evidence('example', db, entries=[entry])['avery scientist']
        assert facts[0]['ladder']
        assert facts[0]['quote'] == entry['quote']
        assert facts[0]['html_attribute'] == entry['html_attribute']
    finally:
        db.close()


@pytest.mark.parametrize('failure', ['wrong_quote', 'wrong_hash', 'wrong_url', 'unsuccessful', 'missing_element', 'ambiguous_element', 'unsupported_attribute'])
def test_tooltip_review_fails_closed(failure):
    db, entry = source()
    try:
        if failure == 'wrong_quote': entry['quote'] = 'Unstated Professor'
        if failure == 'wrong_hash': entry['sha256'] = '0' * 64
        if failure == 'wrong_url': entry['url'] += '/other'
        if failure == 'unsuccessful': db.execute('update live set status=403')
        if failure == 'missing_element': entry['html_attribute']['selector'] = 'a.missing'
        if failure == 'ambiguous_element':
            raw = b'<a title="Avery Scientist | Associate Professor of Computing">Avery Scientist</a>' * 2
            entry['sha256'] = hashlib.sha256(raw).hexdigest()
            db.execute('update live set sha256=?,raw_zlib=?', (entry['sha256'], zlib.compress(raw)))
            entry['html_attribute']['selector'] = 'a'
        if failure == 'unsupported_attribute': entry['html_attribute']['attribute'] = 'onclick'
        with pytest.raises(SystemExit):
            C.hand_evidence('example', db, entries=[entry])
    finally:
        db.close()
