from listing_formats import parse


def test_snu_cse_drupal_rows_keep_name_rank_and_profile_only():
    html = ('<ul><li class="views-row views-row-1"><div class="views-field views-field-title"><span class="field-content">'
            '<a href="/en/professor/bernhard-egger">Bernhard Egger</a></span></div>'
            '<div class="views-field views-field-field-title"><div class="field-content">Associate Professor</div></div>'
            '<div class="views-field views-field-field-lab"><div class="field-content"><a href="/en/lab/x">Computer Systems and Platforms Lab</a></div></div>'
            '<div class="views-field views-field-field-phone"><div class="field-content">(02) 880-1843</div></div></li></ul>')
    fmt, rows = parse(html)
    assert fmt == 'snu_cse_drupal_rows'
    assert rows == [dict(name_listed='Bernhard Egger', titles=['Associate Professor'], homepage=None, division=None, profile='/en/professor/bernhard-egger')]


def test_snu_cse_next_cards_keep_group_and_drop_contact_lines():
    card = ('<article><a href="/en/people/faculty/17"><img alt="x"/></a><div><a class="w" href="/en/people/faculty/17"><span class="b">{n}</span>'
            '<p class="m"><span>{r}</span></p></a><div><a href="/en/research/labs/43"><p>Software Platform Lab</p></a><p>(02) 880-1928</p>'
            '<a href="mailto:a@snu.ac.kr"><p>a@snu.ac.kr</p></a></div></div></article>')
    html = '<h3>교수진</h3>' + card.format(n='Byung-Gon Chun', r='Professor') + '<h3>객원교수</h3>' + card.format(n='Guest One', r='Adjunct Professor')
    fmt, rows = parse(html)
    assert fmt == 'snu_cse_next_cards'
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Byung-Gon Chun', ['Professor', '교수진']), ('Guest One', ['Adjunct Professor', '객원교수'])]
    assert 'snu.ac.kr' not in str(rows) and '880' not in str(rows)


def test_snu_ee_dl_rows_keep_hangul_name_rank_profile_and_lab_link_only():
    html = ('<dl><dt><a href="/faculty/professor?mode=view&amp;profid=p007"><img alt="x"/></a></dt><dd>'
            '<p><span class="name"><a href="/faculty/professor?mode=view&amp;profid=p007">김용권</a></span> / 교수</p>'
            '<ul><li>880-7440</li><li>yongkkim@snu.ac.kr</li><li><a href="http://misa.snu.ac.kr/">http://misa.snu.ac.kr/</a></li></ul>'
            '<p class="research"> 멤스 </p></dd></dl>'
            '<dl><dd><p><span class="name"><a href="/faculty/professor?mode=view&amp;profid=p071">김재하</a></span> / 부교수</p><ul><li>880-1671</li></ul></dd></dl>')
    fmt, rows = parse(html)
    assert fmt == 'snu_ee_dl_rows'
    assert rows == [dict(name_listed='김용권', titles=['교수'], homepage='http://misa.snu.ac.kr/', division=None, profile='/faculty/professor?mode=view&profid=p007'),
                    dict(name_listed='김재하', titles=['부교수'], homepage=None, division=None, profile='/faculty/professor?mode=view&profid=p071')]
    assert '880' not in str(rows) and 'yongkkim' not in str(rows)


def test_snu_ece_prof_wrap_keeps_rank_role_and_lab_link():
    def wrap(n, r, extra='', home=''):
        return (f'<div class="prof-wrap align-items-center"><div class="pto"><a href="/x?profid=p1"></a></div><div class="cont">'
                f'<h3><a href="/research-faculty/faculty/full-time?md=view&amp;profid=p834">{n}<span class="nocolor">{r}</span></a>{extra}</h3>'
                f'<div class="info"><div class="research">퀀텀닷</div><div class="dept">02-880-1781</div><div class="dept">a@snu.ac.kr</div>{home}</div></div></div>')
    html = (wrap('곽정훈', '부교수', '<span class="nocolor">(연구부학부장)</span>',
                 '<div class="homepage ellipsis"><a href="http://aone.snu.ac.kr">http://aone.snu.ac.kr</a></div>') + wrap('고형석', '교수'))
    fmt, rows = parse(html)
    assert fmt == 'snu_ece_prof_wrap'
    assert rows == [dict(name_listed='곽정훈', titles=['부교수', '(연구부학부장)'], homepage='http://aone.snu.ac.kr', division=None,
                         profile='/research-faculty/faculty/full-time?md=view&profid=p834'),
                    dict(name_listed='고형석', titles=['교수'], homepage=None, division=None, profile='/research-faculty/faculty/full-time?md=view&profid=p834')]
    assert '880' not in str(rows) and 'a@snu' not in str(rows)


def test_snu_any_formats_pick_the_markup_of_each_era():
    drupal = '<li class="views-row"><div class="views-field views-field-title"><a href="/p">A B</a></div><div class="views-field views-field-field-title">Professor</div></li>'
    nxt = '<h3>교수진</h3><article><a href="/en/people/faculty/1"><span>C D</span><p><span>Professor</span></p></a></article>'
    dl = '<dl><dd><p><span class="name"><a href="/q">김</a></span> / 교수</p></dd></dl>'
    wrap = '<div class="prof-wrap"><h3><a href="/r">이<span>교수</span></a></h3></div>'
    assert [r['name_listed'] for r in parse(drupal, 'snu_cse_any')[1]] == ['A B']
    assert [r['name_listed'] for r in parse(nxt, 'snu_cse_any')[1]] == ['C D']
    assert [r['name_listed'] for r in parse(dl, 'snu_ece_any')[1]] == ['김']
    assert [r['name_listed'] for r in parse(wrap, 'snu_ece_any')[1]] == ['이']


def test_snu_gsds_people_uses_the_group_heading_as_the_only_title():
    html = ('<h4>전임 교수</h4><div class="name"><h3><a href="https://gsds.snu.ac.kr/people-post/x/"> 김태섭 </a>'
            '<span class="title_secondary"><a href="https://gsds.snu.ac.kr/people-post/x/">Taesup Kim</a></span></h3></div>'
            '<h3>Footer heading</h3>')
    fmt, rows = parse(html, 'snu_gsds_people')
    assert rows == [dict(name_listed='김태섭 Taesup Kim', titles=['전임 교수'], homepage=None, division='전임 교수', profile='https://gsds.snu.ac.kr/people-post/x/')]


def test_snu_gsai_cards_take_hangul_name_and_title_labels():
    def card(n, t, latin):
        return (f'<article><div><h2 class="jet-headline"><span class="jet-headline__part"><span class="jet-headline__label">{n}</span></span>'
                f'<span class="jet-headline__part"><span class="jet-headline__label">{t}</span></span></h2></div><h4>{latin}</h4><p>연락처 02-880-4111</p></article>')
    fmt, rows = parse(card('강유', '전공주임, 교수', 'Kang, U') + card('최준원', '부교수', 'Choi') + '<article><h2>no labels</h2></article>', 'snu_gsai_cards')
    assert [(r['name_listed'], r['titles']) for r in rows] == [('강유', ['전공주임, 교수']), ('최준원', ['부교수'])]
    assert '880' not in str(rows)


def test_snu_gsds_ko_h3_reads_name_slash_rank_and_the_homepage_link():
    html = ('<div><h3>차상균 <span style="font-size: 14px;">/ 교수 (원장) </span></h3><table><tr><td><p><a href="http://kdb.snu.ac.kr/chask/">Homepage</a></p>'
            '<p>942동 413호 / <a href="mailto:chask@snu.ac.kr">chask@snu.ac.kr</a></p></td></tr></table>'
            '<h3>Wen-Syan Li <span>/ 교수 </span></h3><h3>수정요청</h3></div>')
    fmt, rows = parse(html, 'snu_gsds_any')
    assert rows == [dict(name_listed='차상균', titles=['교수 (원장)'], homepage='http://kdb.snu.ac.kr/chask/', division=None),
                    dict(name_listed='Wen-Syan Li', titles=['교수'], homepage=None, division=None)]


def test_snu_ee_emeritus_keeps_rank_and_service_years():
    html = ('<ul class="img-list-col5"><li><div class="box"><img alt="이승원"/><p class="name">이승원 <span>명예교수</span></p>'
            '<p class="tit">재직기간 <span>1948.9~1988.8</span></p></div></li></ul>')
    fmt, rows = parse(html, 'snu_ece_any')
    assert rows == [dict(name_listed='이승원', titles=['명예교수', '재직기간 1948.9~1988.8'], homepage=None, division=None)]


def test_snu_ece_emeritus_cards_keep_deceased_marker_in_the_quote_only():
    html = ('<div class="portfolio-desc ece"><h3> 故 양흥석 <em>명예교수</em></h3><span>1948.09 ~ 1989.02</span></div>'
            '<div class="portfolio-desc ece"><h3> 박영문 <em>명예교수</em></h3><span>1963.08 ~ 1998.02</span></div>')
    rows = parse(html, 'snu_ece_any')[1]
    assert rows == [dict(name_listed='양흥석', titles=['명예교수', '1948.09 ~ 1989.02'], homepage=None, division=None, quote_name='故 양흥석'),
                    dict(name_listed='박영문', titles=['명예교수', '1963.08 ~ 1998.02'], homepage=None, division=None)]
