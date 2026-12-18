"""PKU websites audit 2026-11-25: labelled homepage links on official unit profiles (classes a, c) and their access outcome handling."""
from official_profile_links import homepage_anchors

BASE = 'https://sai.pku.edu.cn/info/1362/2264.htm'


def urls(html, base=BASE):
    return [u for u, _ in homepage_anchors(html, base)]


def test_label_then_plain_text_url_in_the_next_paragraph():   # ai.pku 周嘉欢
    html = '<p>电子邮件：x@pku.edu.cn</p><p>个人主页：</p><p>https://zhoujiahuan1991.github.io/ </p>'
    assert urls(html, 'https://www.ai.pku.edu.cn/info/1312/2839.htm') == ['https://zhoujiahuan1991.github.io/']   # the address as written (main's TEXT_LINK keeps the slash)


def test_label_then_anchor_on_another_host():   # sai 王奕森, 方聪
    html = '<p>个人主页：<a href="https://yisenwang.github.io/">https://yisenwang.github.io/</a></p>'
    assert urls(html) == ['https://yisenwang.github.io/']


def test_scheme_relative_and_bare_host_links():   # cs 詹乃军: 个人主页：//lcs.ios.ac.cn/~znj/
    assert urls('<div>个人主页：//lcs.ios.ac.cn/~znj/</div>', 'https://cs.pku.edu.cn/info/1086/2961.htm') == ['https://lcs.ios.ac.cn/~znj']
    html = '<p>个人主页：<a href="lcs.ios.ac.cn/~znj/">主页</a></p>'
    assert urls(html, 'https://cs.pku.edu.cn/info/1086/2961.htm') == ['http://lcs.ios.ac.cn/~znj/']


def test_college_hosted_personal_page_is_a_link_too():   # ai.pku 谢广明 -> www2.coe.pku.edu.cn
    html = '<p>个人主页：http://www2.coe.pku.edu.cn/subpaget.asp?id=58</p>'
    assert urls(html) == ['http://www2.coe.pku.edu.cn/subpaget.asp?id=58']


def test_next_field_label_ends_the_address_and_identity_hosts_are_skipped():
    html = '<p>个人主页：https://shaofengjiang.cn招生须知：https://x.example</p><p>个人主页：https://scholar.google.com/citations?user=1</p>'
    assert urls(html) == ['https://shaofengjiang.cn']


def test_a_profile_without_the_label_yields_nothing():   # the generic unit profile is not a homepage (class c)
    assert urls('<p>研究领域：计算机视觉</p><a href="https://orcid.org/0000">ORCID</a>') == []


def test_han_name_on_a_han_page_verifies_gbk_and_utf8():   # 彭宇新 (utf-8 page with only 'pengyuxin' in Latin), 谢广明 (GBK college site)
    from person_fetch import names_person
    ok, q = names_person('<title>北京大学多媒体信息处理研究室：彭宇新</title>'.encode(), '彭宇新')
    assert ok and '彭宇新' in q
    ok, q = names_person('<h1>基本信息 谢广明 教授</h1>'.encode('gb18030'), '谢广明')
    assert ok
    assert not names_person('<p>其他人</p>'.encode(), '彭宇新')[0]


def test_pku_unit_profile_pages_are_profile_cards_not_websites():   # class (c): 姜少峰's CFCS faculty card was recorded as his lab site
    import labpage_audit as LA
    import lab_websites as LW
    LA.set_profile_pages('pku')
    try:
        for u in ('https://cfcs.pku.edu.cn/english/people/faculty/shaofengjiang/index.htm', 'https://cs.pku.edu.cn/info/1069/1630.htm',
                  'https://idm.pku.edu.cn/en/info/1009/1017.htm', 'https://cfcs.pku.edu.cn/english/'):
            assert 'selected_url_is_profile_card' in LW.selection_gaps(u), u
        for u in ('https://cfcs.pku.edu.cn/yuqkong/', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=58', 'https://yisenwang.github.io/'):
            assert 'selected_url_is_profile_card' not in LW.selection_gaps(u), u
    finally:
        LA.PROFILE_PAGES[:] = []


def test_an_unreadable_linked_host_is_an_access_outcome_not_no_web_presence():   # class (b): 李胜 (graphics.pku), 袁晓如 (vis.pku)
    import lab_websites as LW
    row = dict(pi='李胜', coverage='reason', reason_code='host_access_blocked', reason='reviewed: the profile prints the address; two live attempts failed',
               checks=[dict(source='reviewed_absence_source', url='https://cs.pku.edu.cn/info/1071/3089.htm', at='2026-11-25T12:00:00+00:00', result='reviewed_host_access_blocked')])
    assert LW.gate(dict(school='', labs=[row]), ['李胜']) == []
    assert 'host_access_blocked' in LW.ABSENCE_REASONS


def test_names_person_parenthesised_short_form_is_two_spellings():
    # Northwestern 2026-12-13: the registry name 'Thrasyvoulos (Thrasos) Pappas'; his own page says 'Thrasyvoulos N. Pappas'
    from person_fetch import names_person
    pi = 'Thrasyvoulos (Thrasos) Pappas'
    assert names_person(b'<h1>Thrasyvoulos N. Pappas</h1> Professor, ECE', pi)[0]
    assert names_person(b'<h1>Thrasos Pappas</h1>', pi)[0]
    assert not names_person(b'<p>T. N. Pappas, texture similarity</p>', pi)[0]
    assert not names_person(b'<p>Thrasyvoulos Smith and Jane Pappas</p>', pi)[0]


def test_names_person_page_parenthesised_nickname_between_name_parts():
    # NC State 2026-12-14: own sites print 'Vincent (Vince) W. Freeh', 'Matthias F. (Matt) Stallmann', 'Kathryn (Katie) T. Stolee, PhD'
    from person_fetch import names_person
    assert names_person(b'<h2>About Vincent (Vince) W. Freeh</h2> Associate Professor', 'Vincent Freeh')[0]
    assert names_person(b'<h1>Matthias F. (Matt) Stallmann</h1>', 'Matthias Stallmann')[0]
    assert names_person(b'<p>Kathryn (Katie) T. Stolee, PhD</p>', 'Kathryn Stolee')[0]
    assert not names_person(b'<p>Vincent (and his long-time colleague) Freeh</p>', 'Vincent Freeh')[0]
    assert not names_person(b'<p>Vincent Smith and (see) Ann Freeh</p>', 'Vincent Freeh')[0]


def test_reviewed_name_form_must_stand_on_the_page_with_the_surname():
    # TAMU 2026-12-18: registered 'J. M. Landsberg' (initials only) prints 'Joseph (JM) Landsberg'; 'Steven M. Wright' is 'Steve Wright' on his lab page
    from lab_websites import name_form_on_page
    why = 'same initials JM, given name Joseph'
    assert name_form_on_page(b'<h1>Joseph (JM) Landsberg</h1> Owen professor', 'Joseph (JM) Landsberg', 'J. M. Landsberg', why)
    assert name_form_on_page(b'<p>Steve Wright</p><p>Professor, lab director</p>', 'Steve Wright', 'Steven M. Wright', 'nickname')
    assert not name_form_on_page(b'<h1>Joseph (JM) Landsberg</h1>', 'Joseph (JM) Landsberg', 'J. M. Landsberg', '')   # no reason recorded
    assert not name_form_on_page(b'<p>Steve Wrighton</p>', 'Steve Wright', 'Steven M. Wright', 'nickname')             # not the whole word
    assert not name_form_on_page(b'<p>Steve Jobs</p>', 'Steve Jobs', 'Steven M. Wright', 'nickname')                     # not the PI's surname
    assert not name_form_on_page(b'<p>Professor Wright</p>', 'Wright', 'Steven M. Wright', 'surname only')               # one word is not a name form
