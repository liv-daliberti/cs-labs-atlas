"""personal.ntu.edu.sg (owner 2026-12-20): one member folder's stock IIS 403 must not close the staff-page host; a burst of three does."""
import sqlite3
import zlib

import school_web as W

IIS = (b'<title>403 - Forbidden: Access is denied.</title>\n<h3>You do not have permission to view this directory or page '
       b'using the credentials that you supplied.</h3>')
U = 'https://personal.ntu.edu.sg/%s/'


def db(*denied):
    c = sqlite3.connect(':memory:')
    c.execute('create table live (url text primary key, fetched_at text, status int, raw_zlib blob)')
    for i, n in enumerate(denied):   # a name starting with '+' is a folder that answered
        c.execute('insert into live values (?,?,?,?)', (U % n, f'2026-12-20T00:{i:02d}:00', 200 if n.startswith('+') else 403, zlib.compress(IIS)))
    return c


def test_one_folder_is_a_path_denial_and_three_close_the_host():
    assert W.iis_path_denial(db('a'), U % 'a', 403, IIS)
    assert W.iis_path_denial(db('a'), U % 'b', 403, IIS)
    assert not W.iis_path_denial(db('a', 'b'), U % 'c', 403, IIS)


def test_other_hosts_statuses_and_bodies_still_close_the_host():
    assert not W.iis_path_denial(db(), 'https://example.org/a/', 403, IIS)
    assert not W.iis_path_denial(db(), U % 'a', 429, IIS)
    assert not W.iis_path_denial(db(), U % 'a', 403, b'<title>403 Forbidden</title>Access denied by WAF')


def test_refusals_spread_over_many_folders_do_not_close_the_host():
    far = ['a'] + [f'+{i}' for i in range(12)] + ['b'] + [f'+{i}' for i in range(12, 24)]
    assert W.iis_path_denial(db(*far), U % 'c', 403, IIS)
    near = ['a'] + ['+1', '+2'] + ['b'] + ['+3']
    assert not W.iis_path_denial(db(*near), U % 'c', 403, IIS)


def test_a_stored_burst_keeps_the_host_closed():
    c = db('a', 'b', 'c', *[f'+{i}' for i in range(20)])
    assert not W.iis_path_denial(c, U % 'c', 403, IIS)   # judged at the time it was served
