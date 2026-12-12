"""A catalog's explicit name columns normalize spelling, never invent identity."""
import copy
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import pytest

import listing_rows as LR
import profile_evidence as PE


HEADER = '<tr><th>Last Name</th><th>First Name</th><th>Title</th><th>Department</th></tr>'
ENTRY = '<tr><td>de Alfaro</td><td>Luca</td><td>Professor</td><td>Computer Science and Engineering</td></tr>'
OTHER = '<tr><td>Smith</td><td>Jane</td><td>Associate Professor</td><td>Statistics</td></tr>'


def evidence(html=None):
    raw = (html or '<h1>2022-23 General Catalog</h1><table>' + HEADER + ENTRY + OTHER + '</table>').encode()
    sha = hashlib.sha256(raw).hexdigest()
    con = sqlite3.connect(':memory:')
    con.execute('create table live(url text,fetched_at text,status int,sha256 text,raw_zlib blob,content_type text)')
    con.execute('insert into live values(?,?,?,?,?,?)',
                ('https://school.edu/catalog/2022-23', '2026-12-12T12:00:00', 200, sha, zlib.compress(raw), 'text/html'))
    source = dict(dept='CS', slot='catalog', source_kind='catalog_faculty_list',
                  url='https://school.edu/catalog/2022-23', fetched_at='2026-12-12T12:00:00',
                  sha256=sha, name_order='family_given_table', date_text='2022-23 General Catalog',
                  evidence_date=dict(year=2022, academic_year='2022-2023'),
                  entries=[dict(name='de Alfaro Luca', title='Professor',
                                quote='de Alfaro Luca Professor Computer Science and Engineering')])
    return con, source


def rows(con, source):
    return PE.dated_evidence_rows(
        dict(sources=[source]), con, {'CS'}, {}, {'CS': re.compile('Computer Science')},
        LR.listing_rank, LR.public_quote,
        lambda raw, ct, url: ' '.join(BeautifulSoup(zlib.decompress(raw), 'html.parser').stripped_strings),
        given_first=LR.given_first)[0]


def test_explicit_original_columns_preserve_literal_name_role_and_evidence_dates():
    con, source = evidence()
    found = rows(con, source)
    assert len(found) == 2
    assert {row['name'] for row in found} == {'Luca de Alfaro'}
    assert {row['name_listed'] for row in found} == {'de Alfaro Luca'}
    assert {row['year'] for row in found} == {2022, 2023}
    assert all(row['observed'] == '20220701' and row['fetched_at'].startswith('2026') for row in found)
    assert all(row['quote'] == source['entries'][0]['quote'] for row in found)
    assert all(row['source_name_parts'] == dict(family='de Alfaro', given='Luca') for row in found)
    assert all(row['source_table_department'] == 'Computer Science and Engineering' for row in found)
    assert all(row['titles'] == ['Professor'] for row in found)
    assert all(row['reviewed_name_forms'] == ['Luca de Alfaro', 'de Alfaro Luca'] for row in found)


def test_actual_ucsc_header_and_qualifiers_are_bound_to_their_original_cells():
    fixture = json.loads((Path(__file__).parent / 'fixtures' / 'ucsc-2022-faculty-name-columns.json').read_text())
    assert hashlib.sha256(fixture['excerpt_html'].encode()).hexdigest() == fixture['excerpt_sha256']
    names = PE.dated_table_name_order(zlib.compress(fixture['excerpt_html'].encode()))
    assert names[('Abadi Martin', 'Professor Emeritus',
                  'Abadi Martin Professor Emeritus Computer Science and Engineering')][0]['name'] == 'Martin Abadi'
    assert names[('de Alfaro Luca', 'Professor',
                  'de Alfaro Luca Professor Computer Science and Engineering')][0]['name'] == 'Luca de Alfaro'
    assert names[('Finkelstein Sheldon (Shel)', 'Lecturer Continuing',
                  'Finkelstein Sheldon (Shel) Lecturer Continuing Computer Science and Engineering')][0]['given'] == 'Sheldon (Shel)'


def test_sources_without_explicit_declaration_keep_existing_name_behavior():
    con, source = evidence()
    source.pop('name_order')
    assert {row['name'] for row in rows(con, source)} == {'de Alfaro Luca'}


@pytest.mark.parametrize('header', [
    HEADER.replace('Last Name', 'Name'), HEADER.replace('First Name', 'Given'),
    HEADER.replace('Last Name', 'First Name').replace('First Name</th><th>First Name', 'First Name</th><th>Last Name'),
    '',
])
def test_flat_names_or_different_original_columns_cannot_authorize_reversal(header):
    con, source = evidence('<h1>2022-23 General Catalog</h1><table>' + header + ENTRY + OTHER + '</table>')
    with pytest.raises(ValueError, match='explicit original'):
        rows(con, source)


def test_cross_person_quote_cannot_borrow_the_next_person_role():
    con, source = evidence()
    source['entries'][0].update(title='Associate Professor', quote=(
        'de Alfaro Luca Professor Computer Science and Engineering Smith Jane Associate Professor Statistics'))
    with pytest.raises(ValueError, match='one exact original'):
        rows(con, source)


def test_duplicate_original_rows_are_not_a_unique_person_binding():
    con, source = evidence('<h1>2022-23 General Catalog</h1><table>' + HEADER + ENTRY + ENTRY + '</table>')
    with pytest.raises(ValueError, match='one exact original'):
        rows(con, source)


def test_multiple_matching_header_tables_are_ambiguous_even_with_different_names():
    con, source = evidence('<h1>2022-23 General Catalog</h1><table>' + HEADER + ENTRY + '</table>'
                           '<table>' + HEADER + OTHER + '</table>')
    with pytest.raises(ValueError, match='ambiguous original column headers'):
        rows(con, source)


def test_changed_original_bytes_still_need_the_source_receipt():
    con, source = evidence()
    con.execute('update live set raw_zlib=?', (zlib.compress(b'changed'),))
    with pytest.raises(ValueError, match='do not hash'):
        rows(con, source)


def test_unknown_name_order_never_becomes_a_generic_name_alias():
    con, source = evidence()
    source['name_order'] = 'guess_from_surname'
    with pytest.raises(ValueError, match='unknown name_order'):
        rows(con, source)


def test_entries_cannot_request_a_different_full_name_than_original_columns():
    con, source = evidence()
    before = copy.deepcopy(source)
    source['entries'][0]['canonical_name'] = 'A Different Person'
    assert {row['name'] for row in rows(con, source)} == {'Luca de Alfaro'}
    assert source['entries'][0]['quote'] == before['entries'][0]['quote']
