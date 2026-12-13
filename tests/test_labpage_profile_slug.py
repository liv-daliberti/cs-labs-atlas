"""R-LAB-01: a directory card's link ('Learn more about <name>') is the PI's profile when its path ends in the PI's name slug."""
import labpage_audit as L


def test_slug_matches_the_ece_card_link():
    assert L.profile_slug_hit('https://ece.gatech.edu/directory/arijit-raychowdhury', ['Arijit Raychowdhury'])
    assert L.profile_slug_hit('https://ic.gatech.edu/people/gregory-abowd-0', ['Gregory Abowd'])


def test_slug_needs_given_and_family_name():
    assert not L.profile_slug_hit('https://ece.gatech.edu/directory/raychowdhury', ['Arijit Raychowdhury'])
    assert not L.profile_slug_hit('https://ece.gatech.edu/directory/arijit-chowdhury', ['Arijit Raychowdhury'])
    assert not L.profile_slug_hit('https://ece.gatech.edu/directory/', ['Arijit Raychowdhury'])


def test_pure_institutional_profile_is_not_a_lab_website():
    assert L.is_profile('https://profiles.wustl.edu/en/persons/fuhai-li', r'wustl\.edu')
    assert not L.is_profile('https://www.cse.wustl.edu/~kunal/', r'wustl\.edu')


def test_a_dotted_first_dot_last_slug_is_a_profile_card():
    # Oxford Computer Science: '/people/Samson.Abramsky' (2026-11-10: 34 PIs had no school_profile check)
    assert L.profile_slug_hit('https://www.cs.ox.ac.uk/people/Samson.Abramsky', ['Samson Abramsky'])
    assert not L.profile_slug_hit('https://www.cs.ox.ac.uk/people/Abramsky', ['Samson Abramsky'])


def test_lab_profile_url_makes_the_census_profile_absolute():
    p = dict(lab=dict(url='/people/Samson.Abramsky'), listings=[dict(year=2016, url='https://web.archive.org/web/20160330003018id_/http://www.cs.ox.ac.uk/people/faculty.html'),
                                                             dict(year=2020, url='https://web.archive.org/web/20200330003018id_/https://www.cs.ox.ac.uk/people/faculty.html')])
    assert L.lab_profile_url(p) == 'https://www.cs.ox.ac.uk/people/Samson.Abramsky'
    assert L.lab_profile_url(dict(lab=dict(url='https://example.org/home'), listings=[])) is None
    assert L.lab_profile_url(dict(lab=dict(url='/people/X.Y'), listings=[])) is None


def test_webword_accepts_the_plural_personal_web_pages_anchor():
    assert L.WEBWORD.search('Personal web pages with links') and L.WEBWORD.search('Homepage') and not L.WEBWORD.search('Publications')


def test_own_host_personal_link_is_a_site_but_a_publication_list_is_not():
    ph = 'www.cs.ox.ac.uk'
    assert L.own_host_personal_link('http://www.cs.ox.ac.uk/people/samson.abramsky/home.html', 'Personal web pages with links', ph, ['abramsky'])
    assert not L.own_host_personal_link('https://www.cs.ox.ac.uk/people/publications/date/Samson.Abramsky.html', 'Personal web pages', ph, ['abramsky'])
    assert not L.own_host_personal_link('https://www.cs.ox.ac.uk/research/', 'Research group', ph, ['abramsky'])


def test_numeric_cms_profile_uses_only_the_census_url_on_its_listing_host():
    page = 'https://scse.example.edu/info/1131/3256.htm'
    p = dict(lab=dict(url=page), listings=[dict(year=2026, url='https://scse.example.edu/szdw/qtjs.htm')])
    assert L.lab_profile_url(p) == page
    assert L.lab_profile_url(dict(p, lab=dict(url='https://other.example.edu/info/1131/3256.htm'))) is None
    assert L.lab_profile_url(dict(p, listings=[])) is None
    assert L.lab_profile_url(dict(p, lab=dict(url='https://scse.example.edu/info/1131/3256.htm?redirect=1'))) is None
    assert L.lab_profile_url(dict(p, lab=dict(url='https://scse.example.edu/news/1131/3256.htm'))) is None
    assert L.lab_profile_url(dict(p, lab=dict(url='https://scse.example.edu/info/1131/3256.htm#someone-else'))) is None


def test_numeric_cms_profile_can_use_an_archived_listing_origin():
    p = dict(lab=dict(url='https://scse.example.edu/info/1131/3256.htm'),
             listings=[dict(year=2026, url='https://web.archive.org/web/20260301000000id_/https://scse.example.edu/szdw/qtjs.htm')])
    assert L.lab_profile_url(p) == 'https://scse.example.edu/info/1131/3256.htm'


def test_explicit_lab_host_adviser_page_remains_eligible(monkeypatch):
    import labpage_audit as L
    monkeypatch.setattr(L, 'PROFILE_PAGES', [])
    assert not L.is_profile('https://ics-lab.postech.ac.kr/people/advisor', r'postech\.ac\.kr')
    assert L.is_profile('https://cse.postech.ac.kr/people/advisor', r'postech\.ac\.kr')


def test_labelled_plaintext_homepage_is_a_source_lead():
    content = '<p>个人主页： https://lucassheng.github.io/</p><p>Publications https://example.edu/paper</p>'.encode()
    assert L.printed_profile_homepages(content) == [('https://lucassheng.github.io/', 'Homepage (printed URL)')]
    assert L.printed_profile_homepages(b'<p>Student Jane Homepage: https://student.example/</p>') == []


def test_native_faculty_basis_cms_profile_does_not_need_name_slug_or_listing():
    source = dict(url='https://welcom.example.edu/info/1019/7082.htm', sha256='a' * 64, kind='ladder_faculty', quote='Associate Professor, Example University')
    assert L.faculty_basis_cms_profile(dict(piBasis=source), r'example\.edu') == source['url']
    assert L.faculty_basis_cms_profile(dict(piBasis=source), r'other\.edu') is None
    assert L.faculty_basis_cms_profile(dict(piBasis=dict(source, sha256=None)), r'example\.edu') is None
    assert L.faculty_basis_cms_profile(dict(piBasis=dict(source, url=source['url'] + '?redirect=1')), r'example\.edu') is None
    assert L.faculty_basis_cms_profile(dict(piBasis=dict(source, kind='unreviewed_name')), r'example\.edu') is None


def test_embedded_roster_uses_literal_homepage_field_of_exact_card():
    import json
    cards = [dict(showTitle='马帅', url='javascript::', fields=dict(grzy=' https://mashuai-ms.github.io/ ')),
             dict(showTitle='刘磊', url='javascript::', fields=dict(grzy='https://liulei-sys-inventor.github.io'))]
    body = ('<script>var ret = ' + json.dumps(cards) + ';</script>').encode()
    assert L.embedded_roster_homepages(body, ['马帅']) == [('https://mashuai-ms.github.io/', 'Homepage (native fields.grzy)')]
    assert L.embedded_roster_homepages(body, ['Different Person']) == []
    ambiguous = ('var ret = ' + json.dumps([cards[0], cards[0]])).encode()
    assert L.embedded_roster_homepages(ambiguous, ['马帅']) == []


def test_fallback_roster_links_are_scoped_to_the_named_modal():
    from types import SimpleNamespace
    kit = SimpleNamespace(names=SimpleNamespace(match_one=lambda text, name: text == name))
    html = b'<a data-reveal-id="172"><img alt="Ulas Bagci"><span>Ulas Bagci</span><span>Ulas Bagci</span></a><a data-reveal-id="2">Mostafa Bassiouni</a><div id="172"><h4>Ulas Bagci</h4><a href="/~bagci">Faculty Homepage</a></div><div id="2"><a href="/csdept/faculty/bassi.html">Faculty Homepage</a></div>'
    row = dict(content=html)
    assert L.profile_outgoing_links(kit, row, 'https://www.cs.ucf.edu/people/index.php', ['Ulas Bagci']) == [('https://www.cs.ucf.edu/~bagci', 'Faculty Homepage')]
    assert L.profile_outgoing_links(kit, row, 'https://www.cs.ucf.edu/people/index.php', ['Unknown Person']) == []
    duplicate = html + b'<a data-reveal-id="3">Ulas Bagci</a><div id="3"><a href="https://other.example/">Homepage</a></div>'
    assert L.profile_outgoing_links(kit, dict(content=duplicate), 'https://www.cs.ucf.edu/people/index.php', ['Ulas Bagci']) == []


def test_website_field_reads_only_its_direct_sibling_links():
    page = b'<div><p><label>Web Site</label></p><a href="https://ntzia.github.io">Personal</a><br/></div><div><p><label>Email</label></p><a href="https://neighbor.example/">Neighbor</a></div>'
    assert L.profile_website_links(page, 'https://directory.example/nikos') == [('https://ntzia.github.io', 'Personal')]
    ambiguous = b'<div><p><label>Web Site</label></p><p><label>Other person</label></p><a href="https://neighbor.example/">Homepage</a></div>'
    assert L.profile_website_links(ambiguous, 'https://directory.example/nikos') == []
