"""Closed CV episodes require literal source blocks and trusted capture dates."""

import student_recall
import sqlite3
import hashlib
import html
import zlib

import pytest


R = vars(student_recall)
URL = 'https://example.edu/cv'


def document(quote, year=2025, name='Known Person', observed='2026-12-23T11:13:05'):
    body = ("<html><body>" + "".join("<p>" + html.escape(line) + "</p>" for line in quote.splitlines()) + "</body></html>").encode()
    sha = hashlib.sha256(body).hexdigest()
    proof = {'url': URL, 'sha256': sha, 'quote': quote,
             'kind': 'historical_episode', 'year': year}
    entry = {'name': name, 'role': 'phd alumnus', 'section': 'alumni',
             'years': [year], 'scope_hold': {'role_source': dict(proof),
                                          'time_source': dict(proof)}}
    conn = sqlite3.connect(':memory:')
    conn.execute('create table live (url text, fetched_at text, status int, sha256 text, raw_zlib blob)')
    conn.execute('insert into live values (?,?,?,?,?)',
                 (URL, observed, 200, sha, zlib.compress(body)))
    return entry, proof, conn


@pytest.mark.parametrize('quote,year', [
    ('Graduated\nKnown Person (Ph.D., 2025) (first job: Riverlane)', 2025),
    ('Graduated\nAda Other (PhD2023)\nKnown Person (PhD2025)', 2025),
    ('Graduated\nAda Other (Ph.D., 2025) (first job: Lab)\nKnown Person (Ph.D., 2020) (first job: Founder of Systems)', 2020),
])
def test_literal_closed_degree_block(quote, year):
    entry, proof, conn = document(quote, year)
    assert R['scope_time_findings'](entry, proof, conn) == []
    assert not R['source_scope_current_phd'](entry, conn=conn)


@pytest.mark.parametrize('quote,year', [
    ('Graduated\nKnown Person (PhD2030)', 2030),
    ('Graduated\nAda Other (PhD2030)\nKnown Person (PhD2019)', 2019),
    ('Current\nKnown Person (PhD2025)', 2025),
    ('Graduated\nCurrent students: Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nCurrent Students Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nExpected graduation: Ada Other (PhD2030)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nNew section: Ada Other (PhD2018)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nNot graduated: Ada Other (PhD2018)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nCurrent. Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nCurrent-Students Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nExpected. Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nNot. Graduated. Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nNew-Section Ada Other (PhD2025)\nKnown Person (PhD2019)', 2019),
    ('Graduated\nKnown Person (PhD2025 expected)', 2025),
    ('Graduated\nKnown Person (PhD2023-2025)', 2025),
    ('Graduated\nOther Person (PhD2025)', 2025),
    ('Graduated\nKnown Person (PhD2024)', 2025),
    ('Graduated\nKnown Person (PhD2025)\nKnown Person (PhD2025)', 2025),
    ('Graduated\nKnown Person (PhD2025)\nOther Person (PhD2025)', 2025),
])
def test_unqualified_or_wrong_episode_stays_held(quote, year):
    entry, proof, conn = document(quote, year)
    assert R['scope_time_findings'](entry, proof, conn)
    assert R['source_scope_current_phd'](entry, conn=conn)


def test_no_current_potential_removed_without_trusted_source():
    entry, proof, conn = document('Graduated\nKnown Person (PhD2025)')
    assert R['scope_episode_time_findings'](entry, proof)
    assert R['source_scope_current_phd'](entry)


@pytest.mark.parametrize('body', [
    b'Not Graduated Known Person (PhD2025)',
    b'<p>Not Graduated Known Person (PhD2025)</p>',
    b'<p>Graduated Known Person (PhD2025)</p>',
])
def test_editable_quote_line_breaks_cannot_create_a_heading(body):
    entry, proof, conn = document('Graduated\nKnown Person (PhD2025)')
    sha = hashlib.sha256(body).hexdigest()
    conn.execute('update live set sha256=?,raw_zlib=?', (sha, zlib.compress(body)))
    proof['sha256'] = sha
    entry['scope_hold']['role_source']['sha256'] = sha
    entry['scope_hold']['time_source']['sha256'] = sha
    assert R['scope_time_findings'](entry, proof, conn)
    assert R['source_scope_current_phd'](entry, conn=conn)


def test_completed_year_cannot_postdate_actual_source_capture():
    entry, proof, conn = document('Graduated\nKnown Person (PhD2025)', observed='2024-12-23T11:13:05')
    assert R['scope_time_findings'](entry, proof, conn)
    assert R['source_scope_current_phd'](entry, conn=conn)


def test_no_future_intervening_row_relative_to_capture():
    quote = 'Graduated\nAda Other (PhD2025)\nKnown Person (PhD2019)'
    entry, proof, conn = document(quote, 2019, observed='2024-12-23T11:13:05')
    assert R['scope_time_findings'](entry, proof, conn)
    assert R['source_scope_current_phd'](entry, conn=conn)


def test_role_and_time_must_still_bind_same_original_and_quote():
    entry, proof, conn = document('Graduated\nKnown Person (PhD2025)')
    entry['scope_hold']['role_source']['sha256'] = '0' * 64
    assert R['scope_time_findings'](entry, proof, conn)


@pytest.mark.parametrize('heading', [
    '<h2 hidden>Graduated</h2>',
    '<h2 hidden="false">Graduated</h2>',
    '<div hidden><h2>Graduated</h2></div>',
    '<h2 style="display: none">Graduated</h2>',
    '<h2 style="color:red;DISPLAY:none!important;">Graduated</h2>',
    '<h2 style="visibility:hidden">Graduated</h2>',
    '<h2 aria-hidden="true">Graduated</h2>',
    '<template><h2>Graduated</h2></template>',
])
def test_hidden_heading_cannot_establish_completed_episode(heading):
    entry, proof, conn = document('Graduated\nKnown Person (PhD2025)')
    body = ('<html><body>' + heading + '<p>Known Person (PhD2025)</p></body></html>').encode()
    sha = hashlib.sha256(body).hexdigest()
    conn.execute('update live set sha256=?,raw_zlib=?', (sha, zlib.compress(body)))
    proof['sha256'] = sha
    entry['scope_hold']['role_source']['sha256'] = sha
    entry['scope_hold']['time_source']['sha256'] = sha
    assert R['scope_time_findings'](entry, proof, conn)
    assert R['source_scope_current_phd'](entry, conn=conn)
