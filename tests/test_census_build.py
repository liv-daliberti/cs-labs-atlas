"""Reviewed relative profile links must identify their actual listing row."""
import hashlib
import json
import sqlite3
import urllib.parse
import zlib

from bs4 import BeautifulSoup
import pytest

import census_build as C
import listing_formats as L
from listing_rows import quote_of


@pytest.mark.parametrize('archived', [False, True])
def test_source_binding_resolves_relative_profile_without_accepting_namesake(tmp_path, monkeypatch, archived):
    original = 'https://university.example/people/faculty'
    url = 'https://web.archive.org/web/20260101000000id_/' + original if archived else original
    relative = '../profiles/person'
    html = f'''<div class="img-card--academic"><h3 class="img-card__title"><a href="{relative}">Prof Jane Scholar</a></h3>
      <p class="img-card__desc">Appointments: Professor, Computing</p></div>'''
    raw = html.encode()
    sha = hashlib.sha256(raw).hexdigest()
    flat = ' '.join(BeautifulSoup(html, 'html.parser').get_text(' ', strip=True).split())
    entry = L.parse(html, 'ntu_img_cards')[1][0]
    quote = quote_of(flat, entry, html)
    evidence = dict(url=url, sha256=sha, format='ntu_img_cards', name_listed=entry['name_listed'],
                    profile=relative, quote=quote)
    doc = dict(school='ntu', source_names=[dict(canonical_name='Jane Scholar', evidence=[evidence])])
    review = tmp_path / 'aliases.json'
    review.write_text(json.dumps(doc))
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as connection:
        connection.execute('create table captures(capture_url text, http_status int, sha256 text, raw_zlib blob, text text)')
        connection.execute('insert into captures values(?,?,?,?,?)', (url, 200, sha, zlib.compress(raw), flat))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: review if name == 'census-name-aliases.json' else db)
    row = dict(name='Jane Scholar', name_listed=entry['name_listed'], profile=urllib.parse.urljoin(original, relative),
               capture_url=url, sha256=sha, quote=quote)
    mapped = C.reviewed_source_names('ntu', [row], doc)
    assert mapped[0]['reviewed_profile_name'] == 'Jane Scholar'
    assert mapped[0]['profile'] == row['profile']
    assert mapped[0]['quote'] == quote
    with pytest.raises(ValueError, match='unreviewed source row'):
        C.reviewed_source_names('ntu', [dict(row, profile='https://university.example/profiles/namesake')], doc)
