"""An announced appointment in a later year is not an observed professorship."""
import re

import pytest
from bs4 import BeautifulSoup

import listing_formats as F
import listing_rows as R


PAGE = '''<h2>Tenure-Track Faculty</h2><ul><li>
<p class="name"><a href="https://example.edu/owned/">Example Person</a></p>
<p class="title">Professor of Computer Science and Engineering</p>
<p class="info">Ph.D. 2010<br>Email: private@example.edu<br>
Note: Starting January 2027<br>Research: networks</p></li></ul>'''


def test_note_is_literal_and_quote_omits_contact_details():
    entry, = F.nyu_cs_dynamic(PAGE)
    assert entry['appointment_note'] == 'Starting January 2027'
    flat = ' '.join(BeautifulSoup(PAGE, 'html.parser').stripped_strings)
    quote = R.quote_of(flat, entry)
    assert quote == 'Example Person [...] Professor of Computer Science and Engineering [...] Note: Starting January 2027'
    assert 'private@' not in quote and 'Ph.D.' not in quote


@pytest.mark.parametrize('year,rank', [(2026, 'other'), (2027, 'ladder'), (2028, 'ladder')])
def test_observed_year_bounds_appointment_without_inventing_a_day(year, rank):
    entry, = F.nyu_cs_dynamic(PAGE)
    assert R.listing_rank(entry['titles'], entry['titles'], 'main', appointment_note=entry['appointment_note'], observed_year=year) == rank


def test_research_project_date_is_not_an_appointment_note():
    entry, = F.nyu_cs_dynamic(PAGE.replace('Note: Starting January 2027', 'Project: Starting January 2027'))
    assert 'appointment_note' not in entry
    assert R.listing_rank(entry['titles'], entry['titles'], 'main') == 'ladder'


def test_live_rows_keep_note_and_withhold_future_appointment(tmp_path, monkeypatch):
    import hashlib
    import json
    import sqlite3
    import zlib

    paths = {}
    monkeypatch.setattr(R.P, 'data', lambda name, key=None: paths.setdefault(name, tmp_path / name))
    raw = PAGE.encode()
    sha = hashlib.sha256(raw).hexdigest()
    with sqlite3.connect(tmp_path / 'school-captures.sqlite') as conn:
        conn.execute('create table live (url text, fetched_at text, status int, sha256 text, raw_zlib blob, content_type text)')
        conn.execute('insert into live values (?,?,?,?,?,?)', ('https://example.edu/faculty/', '2026-11-24T12:00:00Z', 200, sha, zlib.compress(raw), 'text/html'))
    (tmp_path / 'live-listing-sources.json').write_text(json.dumps({'sources': [{'dept': 'CS', 'slot': 'Faculty', 'format': 'nyu_cs_dynamic', 'complete': True, 'expected_entries': 1, 'pages': [{'url': 'https://example.edu/faculty/', 'sha256': sha}]}]}))
    cfg = {'departments': [{'code': 'CS', 'listings': [{'slot': 'Faculty'}]}]}
    rows, _, _ = R.live_listing_rows('test', cfg, {}, {'CS': re.compile('Computer Science')}, {}, {'Faculty': 'main'})
    row, = rows
    assert row['rank'] == 'other' and row['year'] == 2026
    assert row['appointment_note'] == 'Starting January 2027'
    assert 'Note: Starting January 2027' in row['quote']
