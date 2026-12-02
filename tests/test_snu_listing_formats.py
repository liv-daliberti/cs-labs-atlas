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
