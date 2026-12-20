"""personal.ntu.edu.sg (owner 2026-12-20): one member folder's stock IIS 403 must not close the staff-page host; a burst of three does."""
import sqlite3
import zlib

import school_web as W

IIS = (b'<title>403 - Forbidden: Access is denied.</title>\n<h3>You do not have permission to view this directory or page '
       b'using the credentials that you supplied.</h3>')
U = 'https://personal.ntu.edu.sg/%s/'


def db(*denied):
    c = sqlite3.connect(':memory:')
    c.execute('create table live (url text primary key, status int, raw_zlib blob)')
    for n in denied:
        c.execute('insert into live values (?,403,?)', (U % n, zlib.compress(IIS)))
    return c


def test_one_folder_is_a_path_denial_and_three_close_the_host():
    assert W.iis_path_denial(db('a'), U % 'a', 403, IIS)
    assert W.iis_path_denial(db('a'), U % 'b', 403, IIS)
    assert not W.iis_path_denial(db('a', 'b'), U % 'c', 403, IIS)


def test_other_hosts_statuses_and_bodies_still_close_the_host():
    assert not W.iis_path_denial(db(), 'https://example.org/a/', 403, IIS)
    assert not W.iis_path_denial(db(), U % 'a', 429, IIS)
    assert not W.iis_path_denial(db(), U % 'a', 403, b'<title>403 Forbidden</title>Access denied by WAF')
