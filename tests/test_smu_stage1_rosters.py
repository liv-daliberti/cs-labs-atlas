import hashlib
import json
import re
import sqlite3
import zlib

import pytest

import listing_formats as F
import listing_rows as R


def widget(name, page=1, pages=2, total=2):
    return (f'<span class="smu-faculty-results-count">{total} result(s)</span>'
            f'<div class="smu-faculty-pagination"><span class="smu-faculty-page-info">Page {page} of {pages}</span></div>'
            '<div class="smu-faculty-cards"><article class="smu-faculty-card">'
            f'<a class="smu-faculty-card-name-link" href="/{name}">{name}</a>'
            '<p class="smu-faculty-card-designation">Professor of Information Systems</p>'
            '<span class="smu-faculty-badge-type">Professor Emeritus</span></article></div>')


def test_card_quotes_retain_literal_designation_and_emeritus_category():
    html = widget('Ada Able')
    row, = F.parse(html, 'smu_rendered_faculty')[1]
    assert row['titles'] == ['Professor of Information Systems', 'Professor Emeritus']
    _, flat = R.archived_source_text(zlib.compress(html.encode()), 'text/html')
    assert R.quote_of(flat, row) == 'Ada Able [...] Professor of Information Systems [...] Professor Emeritus'
    assert F.is_paged(html)
    assert not F.is_paged(widget('Ada Able', pages=1))


def test_instructor_cards_exclude_award_lists_and_repeated_modal_biographies():
    html = '<h4>Previous award winner</h4><div class="card-profile-horizontal"><div class="card-body"><div class="row">'
    html += '<div class="col-md-9"><h4>Ada Able</h4><p>Senior Instructor</p><p>Email: private@example.edu</p></div></div>'
    html += '<div class="modal"><h4>Ada Able</h4><p>Previous Lecturer</p></div></div></div>'
    rows = F.parse(html, 'smu_rendered_faculty')[1]
    assert len(rows) == 1
    assert rows[0]['name_listed'] == 'Ada Able' and rows[0]['titles'] == ['Senior Instructor']


@pytest.mark.parametrize('proofs,valid', [([(1,2,2)], False), ([(1,2,2),(1,2,2)], False),
                                          ([(1,2,2),(2,2,3)], False), ([(1,2,2),(2,2,2)], True)])
def test_complete_live_group_requires_all_printed_pages_and_the_full_result_count(tmp_path, monkeypatch, proofs, valid):
    db = tmp_path / 'school-captures.sqlite'
    pages = []
    with sqlite3.connect(db) as con:
        con.execute('create table live(url,fetched_at,status,sha256,raw_zlib,content_type)')
        for i, (page, count, total) in enumerate(proofs):
            url = 'https://u.edu/faculty' + (f'#page={i+1}' if i else '')
            html = widget(f'Name {i}', page, count, total).encode()
            sha = hashlib.sha256(html).hexdigest()
            con.execute('insert into live values(?,?,?,?,?,?)', (url, '2026-12-11T01:00:00', 200, sha, zlib.compress(html), 'text/html'))
            pages.append(dict(url=url, sha256=sha))
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(dict(sources=[dict(dept='SCIS', slot='Faculty', format='smu_rendered_faculty',
        complete=True, expected_entries=len(pages), pages=pages)])))
    cfg = dict(departments=[dict(code='SCIS', listings=[dict(slot='Faculty')])])
    monkeypatch.setattr(R.P, 'data', lambda name, key: db)
    def run():
        return R.live_listing_rows('fixture', cfg, {}, {'SCIS': re.compile('Information Systems')}, {}, {'Faculty': 'main'}, manifest)
    if valid:
        rows, _, coverage = run()
        assert len(rows) == 2 and coverage[0][-1] == 'ok'
    else:
        with pytest.raises(ValueError, match='every distinct printed page and result'):
            run()
