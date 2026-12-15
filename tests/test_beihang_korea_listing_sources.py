import hashlib
import json
import re
import sqlite3
import zlib

import pytest

import listing_formats as F
import listing_rows as R


def beihang(items):
    return '<ul id="showdatainfo"></ul><script>var ret = ' + json.dumps(items, ensure_ascii=False) + ';</script>'


def person(name='李波', title='教授'):
    return dict(date='2018-01-01', treename='全体教师', showTitle=name, fields={'zc': title, 'yx': 'contact@example.edu'},
                showAbstract='biography omitted', url='../info/1131/person.htm')


def korea(category, page=1, total=1, name='Ada Able'):
    pager = ''.join(f'<a href="?mode=list&amp;articleLimit=10&amp;article.offset={(i-1)*10}">{i}</a>'
                    if i != page else f'<a class="selected" href="#page">{i}</a>' for i in range(1, total + 1))
    return (f'<h3 class="content-h3-small">{category}</h3><div class="pro_list"><div><a href="?mode=view&amp;articleNo={page}">'
            f'<dl><dt>{name}</dt><dd>contact@example.edu</dd><dd>research biography</dd></dl></a></div></div><div class="paging">{pager}</div>')


def import_live(tmp_path, monkeypatch, source, pages):
    db = tmp_path / 'raw.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table live(url,fetched_at,status,sha256,raw_zlib,content_type)')
        source['pages'] = []
        for i, html in enumerate(pages):
            url = f'https://u.edu/faculty?page={i}'
            raw = html.encode()
            sha = hashlib.sha256(raw).hexdigest()
            c.execute('insert into live values(?,?,?,?,?,?)', (url, '2026-12-11T05:00:00', 200, sha, zlib.compress(raw), 'text/html'))
            source['pages'].append(dict(url=url, sha256=sha, fetched_at='2026-12-11T05:00:00'))
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(dict(sources=[source])))
    monkeypatch.setattr(R.P, 'data', lambda *args: db)
    cfg = dict(departments=[dict(code=source['dept'], listings=[dict(slot=source['slot'])])])
    return R.live_listing_rows('fixture', cfg, {}, {source['dept']: re.compile('.')}, {}, {source['slot']: 'main'}, manifest_path=manifest)


def test_beihang_all_embedded_records_keep_only_their_own_explicit_role():
    html = beihang([person(), person('张三', '')])
    rows = F.beihang_faculty_embedded(html)
    assert [r['titles'] for r in rows] == [['教授'], []]
    assert all(R.quote_of('', r, html) for r in rows)
    assert all('contact' not in r['quote_raw'] and 'biography' not in r['quote_raw'] and '2018' not in r['quote_raw'] for r in rows)


def test_beihang_live_rows_use_actual_fetch_year_not_article_date(tmp_path, monkeypatch):
    source = dict(dept='CS', slot='Faculty', format='beihang_faculty_embedded', complete=True, expected_entries=1)
    rows, _, coverage = import_live(tmp_path, monkeypatch, source, [beihang([person()])])
    assert len(rows) == 1 and rows[0]['year'] == 2026 and rows[0]['observed'] == '20261211050000'
    assert rows[0]['titles'] == ['教授'] and rows[0]['source_kind'] == 'live'
    assert coverage == [('CS', 2026, 'Faculty live H2', 'ok')]


def test_beihang_an_unreviewed_array_record_cannot_silently_drop_out():
    item = person()
    item['treename'] = '新闻'
    with pytest.raises(ValueError, match='record type'):
        F.beihang_faculty_embedded(beihang([person(), item]))


def test_beihang_truncated_array_is_not_a_complete_roster():
    html = beihang([person()]).replace('];</script>', ',</script>')
    with pytest.raises(ValueError):
        F.beihang_faculty_embedded(html)


def test_beihang_role_cannot_borrow_biography_or_contact_field():
    item = person()
    item['fields'] = {'yx': 'contact@example.edu', 'zc': '教授'}
    with pytest.raises(ValueError, match='contact or biography'):
        F.beihang_faculty_embedded(beihang([item]))


def test_beihang_dual_appointment_and_personal_site_are_source_bound():
    item = person()
    item['showIntroTitle'] = '双聘'
    item['fields']['grzy'] = 'https://person.example/'
    html = beihang([item, person('张三')])
    first, second = F.beihang_faculty_embedded(html)
    assert first['titles'] == ['教授', '双聘']
    assert first['homepage'] == 'https://person.example/'
    quote = R.quote_of('', first, html)
    assert '双聘' in quote and 'contact' not in quote and 'biography' not in quote
    assert R.listing_rank(first['titles'], [], 'main', {'adjunct': '双聘'}) == 'adjunct'
    assert second['titles'] == ['教授'] and '双聘' not in R.quote_of('', second, html)
    assert R.quote_of('', first, html.replace('"showIntroTitle": "双聘"', '"showIntroTitle": ""')) is None


def test_raw_fragment_quote_requires_every_literal_and_its_own_name_and_role():
    html = beihang([dict(person(), showIntroTitle='双聘')])
    row, = F.beihang_faculty_embedded(html)
    assert R.quote_of('', row, None) is None
    assert R.quote_of('', dict(row, titles=['访问教授']), html) is None
    assert R.quote_of('', dict(row, name_listed='王五'), html) is None


def test_korea_no_personal_rank_is_guessed_from_the_directory_category():
    html = korea('Dept of Artificial Intelligence')
    row, = F.korea_professor_cards(html)
    assert row['titles'] == []
    assert row['quote_parts'] == ['Ada Able', 'Dept of Artificial Intelligence']
    assert 'contact' not in str(row)


def test_korea_explicit_active_professor_category_is_an_ordinary_role_without_subrank():
    html = ('<a class="active" href="/en_info/about/fulltime_computer.do">Professor</a>'
            '<a href="/en_info/about/honor.do">Professor Emeriti</a>' + korea('Dept of Artificial Intelligence'))
    row, = F.korea_professor_cards(html)
    assert row['titles'] == ['Professor'] and R.rank_of(row['titles']) == 'ladder'
    assert row['quote_parts'] == ['Ada Able', 'Dept of Artificial Intelligence', 'Professor']
    assert R.quote_of('Professor Professor Emeriti Dept of Artificial Intelligence Ada Able', row, html)
    assert F.korea_professor_cards(html.replace('class="active"', 'class="inactive"'))[0]['titles'] == []
    assert F.korea_professor_cards(html.replace('/en_info/about/fulltime_computer.do', '/en_info/about/honor.do'))[0]['titles'] == []


@pytest.mark.parametrize('label,rank', [('Adjunct Professors', 'adjunct'), ('Visiting Professors', 'visiting'),
                                      ('Professor Emeriti', 'emeritus')])
def test_korea_qualified_roster_category_keeps_its_qualifier(label, rank):
    row, = F.korea_professor_cards(korea(label))
    assert row['titles'] == [label] and R.rank_of(row['titles']) == rank
    assert row['quote_parts'] == ['Ada Able', label]


def test_korea_offset_pager_requires_each_continuation():
    html = korea('Dept of Computer science and Engineering', total=5)
    assert F.is_paged(html)
    pages = F.page_links(html, 'https://u.edu/fulltime_computer.do')
    assert set(pages) == {1, 2, 3, 4}
    assert pages[4] == 'https://u.edu/fulltime_computer.do?mode=list&articleLimit=10&article.offset=40'


def test_korea_missing_or_duplicate_page_cannot_prove_completeness():
    category = 'Dept of Computer science and Engineering'
    first = F.korea_professor_page_proof(korea(category, total=2))
    second = F.korea_professor_page_proof(korea(category, page=2, total=2, name='Bob Baker'))
    assert F.korea_professor_pages_complete([first, second], [category], 'CSE')
    assert not F.korea_professor_pages_complete([first], [category], 'CSE')
    assert not F.korea_professor_pages_complete([first, first], [category], 'CSE')
    assert not F.korea_professor_pages_complete([first, second], [category], 'AI')


def test_korea_security_requires_every_published_professor_category():
    categories = ['Full-time Professors', 'Adjunct Professors', 'Visiting Professors']
    proofs = [F.korea_professor_page_proof(korea(c)) for c in categories]
    assert F.korea_professor_pages_complete(proofs, categories, 'SEC')
    assert not F.korea_professor_pages_complete(proofs[:1], categories[:1], 'SEC')


def test_korea_import_rejects_a_first_page_even_if_reviewed_count_matches(tmp_path, monkeypatch):
    category = 'Dept of Computer science and Engineering'
    source = dict(dept='CSE', slot='Faculty', format='korea_professor_cards', complete=True, expected_entries=1, roster_categories=[category])
    with pytest.raises(ValueError, match='unreviewed linked pages|distinct printed category and page'):
        import_live(tmp_path, monkeypatch, source, [korea(category, total=2)])


def test_partial_korea_source_cannot_assign_cs_members_to_ai(tmp_path, monkeypatch):
    source = dict(dept='AI', slot='Faculty', format='korea_professor_cards', complete=False, expected_entries=1)
    with pytest.raises(ValueError, match='belongs to CSE, not AI'):
        import_live(tmp_path, monkeypatch, source, [korea('Dept of Computer science and Engineering')])


def test_data_science_head_preserves_printed_name_and_cannot_prove_full_roster(tmp_path, monkeypatch):
    html = '<div class="major-intro"><p class="prof-tit">Head of the Data Science<br>Prof. yondohn Chung</p></div>'
    row, = F.korea_data_science_head(html)
    assert row['name_listed'] == 'yondohn Chung'
    source = dict(dept='DS', slot='Faculty', format='korea_data_science_head', complete=True, expected_entries=1)
    with pytest.raises(ValueError, match='partial, not a full faculty roster'):
        import_live(tmp_path, monkeypatch, source, [html])
