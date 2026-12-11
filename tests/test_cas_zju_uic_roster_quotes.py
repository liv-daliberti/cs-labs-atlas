"""Keep source spelling and bind role excerpts within reviewed roster shapes."""
import pytest

import listing_formats as F
import listing_rows as R


def quote(html, row):
    flat = ' '.join(' '.join(t for _, t in R.html_extract.blocks(html.encode(), 'text/html', 'https://example.edu/')).split())
    return R.quote_of(flat, row)


@pytest.mark.parametrize('fmt,body', [
    ('cas_thumbs', '<div class="thumbnail"><h5><a href="person">常 红星</a></h5></div>'),
    ('cas_sourcedb_cards', '<a href="http://sourcedb.ia.cas.cn/cn/iaexpert/person">常 红星</a>'),
    ('cas_ict_table', '<a href="http://sourcedb.ict.cas.cn/cn/jssrck/person">常 红星</a>'),
    ('cas_ict_avatars', '<li class="avatar-box"><a href="person">常 红星</a></li>'),
    ('cas_name_cards', '<li><a class="db" href="person"><div class="name">常 红星</div></a></li>'),
])
def test_cas_category_before_spaced_card_name(fmt, body):
    html = '<div class="wrap-main"><h2>副研究员（高级工程师）</h2>' + body + '</div>'
    row, = F.FORMATS[fmt][0](html)
    assert row['name_listed'] == '常红星'
    assert row['quote_name'] == '常 红星'
    assert quote(html, row) == '常 红星 [...] 副研究员（高级工程师）'


@pytest.mark.parametrize('fmt,body', [
    ('cas_text_names', '<p>王\xa0 青\xa0李昂生</p>'),
    ('cas_td_names', '<table><tr><td>王\xa0 青</td><td>李昂生</td></tr></table>'),
])
def test_iscas_keeps_literal_spacing_without_changing_name(fmt, body):
    html = ('<title>研究员（正高级工程师）----软件研究所</title>'
            '<div id="xlmain"><div class="text"><p>研究员（正高级工程师）</p>' + body + '</div></div>')
    rows = F.FORMATS[fmt][0](html)
    row = next(r for r in rows if r['name_listed'] == '王青')
    assert row['quote_name'] == '王 青'
    assert quote(html, row) == '王 青 [...] 研究员（正高级工程师）'


def test_cas_missing_visible_role_cannot_make_quote():
    html = '<title>研究员----研究所</title><li><a class="db" href="person"><div class="name">常红星</div></a></li>'
    row, = F.cas_name_cards(html)
    assert quote(html, row) is None


def test_iscas_inline_font_does_not_insert_a_space_inside_name():
    html = ('<div class="wrap-main"><h2>研究员（正高级工程师）</h2></div>'
            '<div id="xlmain"><div class="text"><p>柳<font>欣欣</font>\xa0王\xa0 青</p></div></div>')
    rows = F.cas_text_names(html)
    assert [r['name_listed'] for r in rows] == ['柳欣欣', '王青']
    assert [quote(html, r) for r in rows] == ['柳欣欣 [...] 研究员（正高级工程师）', '王 青 [...] 研究员（正高级工程师）']


def test_cas_supervisor_kind_stays_with_own_paragraph():
    html = '<div id="xlmain"><p><strong>研究室</strong></p><p>博导：陈恺、王青（共2人）</p><p>硕导：李昂生（共1人）</p></div>'
    rows = F.cas_iie_supervisors(html)
    assert [quote(html, r) for r in rows] == ['陈恺 [...] 博导', '王青 [...] 博导', '李昂生 [...] 硕导']
    assert [r['titles'] for r in rows] == [['博导'], ['博导'], ['硕导']]


def test_cas_ucas_role_excerpts_do_not_retain_research_or_contact_tail():
    html = ('<ul class="b-listphoto"><li><a class="bl-link" href="person">HUANG Qingming</a>'
            '<div class="bl-info">Research Area: Computer Vision</div>'
            '<div class="bl-info">Post: Executive Dean, Professor</div><div>contact omitted</div></li></ul>')
    row, = F.cas_ucas_joomla(html)
    assert quote(html, row) == 'HUANG Qingming [...] Executive Dean, Professor'


def test_zju_first_cell_quote_ends_before_other_cells_and_people():
    html = ('<div class="zhuwenn"><table><tr><td>周　昆<br>教授（院士）</td><td>research direction</td><td>contact omitted</td></tr>'
            '<tr><td>邵天甲 博士</td><td>research direction</td></tr></table></div>')
    rows = F.zju_cad_fixed_researchers(html)
    assert rows[0]['name_listed'] == '周昆'
    assert rows[0]['titles'] == ['教授']
    assert quote(html, rows[0]) == '周 昆 教授（院士）'
    assert quote(html, rows[1]) == '邵天甲 博士'


def test_uic_source_name_order_and_role_stay_with_own_card():
    html = ('<article class="profile-teaser"><span class="_name"><a href="bell">Bell, John</a></span>'
            '<div>contact omitted</div><span class="_academic-title">Lecturer</span>'
            '<div class="_department">Department of Computer Science</div></article>'
            '<article class="profile-teaser"><span class="_name"><a href="other">Other, Person</a></span>'
            '<span class="_academic-title">Professor</span></article>')
    row = F.uic_cs_profile_teaser(html)[0]
    assert row['name_listed'] == 'John Bell'
    assert quote(html, row) == 'Bell, John [...] Lecturer [...] Department of Computer Science'
