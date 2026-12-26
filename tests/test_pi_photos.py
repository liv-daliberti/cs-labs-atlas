"""Stage 13: a photo is tied to a PI by the page's words, reviewed as exact bytes, and never shown after an opt-out."""
import hashlib
import json
import shutil
import subprocess

import pytest

import pi_photos as H

KEYS = H.name_keys(['Seny Kamara'])
COLLEAGUES = {('brenda', 'rubenstein')}


@pytest.mark.parametrize('text, filename, kind, why', [
    ('Headshot of Seny Kamara', 'x.jpg', 'department_listing', 'full_name_in_text'),
    ('', 'SenyKamara_2024.jpg', 'lab_site', 'full_name_in_file_name'),
    ('', 'kamara.jpg', 'pi_homepage', 'surname'),
    ('me', 'img1.jpg', 'pi_homepage', 'portrait_word_on_own_page'),
    ('', 'seny.jpeg', 'school_profile', 'first_name_on_own_page'),
    ('Ana B. Roe and Seny Kamara pose with their framed award', 'x.jpg', 'school_profile', 'full_name_in_long_text'),
])
def test_page_words_tie_an_image_to_the_pi(text, filename, kind, why):
    points, got = H.score(text, filename, KEYS, kind, COLLEAGUES)
    assert points > 0 and got == why


@pytest.mark.parametrize('text, filename, kind', [
    ('Headshot of Brenda Rubenstein', 'brenda%20rubenstein_0.jpg', 'school_profile'),   # Brown pilot: a colleague's photo on the PI's profile
    ('', 'brenda-rubenstein-headshot.jpg', 'school_profile'),
    ('Headshots of Brenda Rubenstein and Seny Kamara.', '2-people.jpg', 'school_profile'),   # JHU: one strip on several profiles
    ('Portrait of Somebody Unlisted', 'photo.jpg', 'pi_homepage'),
    ('', 'headshot.jpg', 'lab_site'),            # whose headshot? the whole group is on this page
    ('', 'kamara.jpg', 'department_listing'),    # a listing needs the full name
])
def test_somebody_else_or_nobody_is_not_proposed(text, filename, kind):
    assert H.score(text, filename, KEYS, kind, COLLEAGUES)[0] == 0


def test_images_resolve_through_wayback_and_skip_furniture():
    html = '<img src="logo.png" alt="Seny Kamara"><img src="/a/kamara.jpg"><img src="data:x" data-src="me.jpg">'
    url = 'https://web.archive.org/web/20220101id_/https:/cs.x.edu/~seny/'
    found = H.candidates([(html, url, 'pi_homepage', 's')], KEYS)
    assert [c['url'] for c in found] == ['https://cs.x.edu/a/kamara.jpg', 'https://cs.x.edu/~seny/me.jpg']
    assert found[0]['archive_ts'] == '20220101'


def test_unnamed_lead_image_only_on_own_homepage():
    html = '<img src="https://lh3.example.com/abc"><img src="https://lh3.example.com/def">'
    got = H.candidates([(html, 'https://sites.x.edu/seny', 'pi_homepage', 's')], KEYS)
    assert [(c['url'][-3:], c['why']) for c in got] == [('abc', 'lead_image_on_own_homepage')]
    assert not H.candidates([(html, 'https://sites.x.edu/lab', 'lab_site', 's')], KEYS)


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(H.P, 'data', lambda name, school: tmp_path / name)
    monkeypatch.setattr(H.P, 'store', lambda school: tmp_path / 'store')
    monkeypatch.setattr(H.P, 'school_part', lambda school, part: tmp_path / part)
    (tmp_path / 'pis.json').write_text(json.dumps([{'pi': 'Seny Kamara'}, {'pi': 'No Photo'}]))
    c = H.connect('u')
    body = b'bytes'
    sha = hashlib.sha256(body).hexdigest()
    c.execute('insert into images values (?,?,?,?,?,?)', (sha, 'jpeg', 200, 200, 5, body))
    photo = dict(url='https://x.edu/k.jpg', page='https://x.edu/kamara', page_kind='school_profile', sha256=sha, format='jpeg', why='surname', text='')
    c.execute('insert into outcomes values (?,?,?,?)', ('Seny Kamara', 'proposed', 'now', json.dumps(dict(photo=photo))))
    c.execute('insert into outcomes values (?,?,?,?)', ('No Photo', 'no_photo_on_checked_pages', 'now', '{}'))
    c.commit()
    c.close()
    return sha


def decide(sha, decision, **kw):
    H.record('u', [dict(pi='Seny Kamara', sha256=sha, decision=decision, reviewer='t', **kw)])


def test_gate_waits_for_review_then_passes(case):
    assert H.gate_findings('u')[0]
    with pytest.raises(ValueError, match='not the current proposal'):
        decide('0' * 64, 'accept')
    decide(case, 'accept')
    bad, info = H.gate_findings('u')
    assert not bad and info['pi_photos']['photos'] == 1


def test_rejection_needs_a_note_and_reopens(case):
    with pytest.raises(ValueError, match='note'):
        decide(case, 'reject')
    decide(case, 'reject', note='group photo')
    assert H.compute('u')['by_status']['rejected'] == 1 and H.gate_findings('u')[0]


def test_opt_out_removes_the_bytes_and_is_permanent(case, tmp_path):
    decide(case, 'accept')
    decide(None, 'opt_out')
    c = H.connect('u')
    assert not c.execute('select * from images').fetchall()
    c.execute("update outcomes set status='proposed'")
    c.commit()
    assert H.compute('u')['by_status']['opted_out'] == 1
    assert H.export(['u'], 'link', tmp_path / 'site') == 0


def test_link_export_carries_no_image(case, tmp_path):
    assert H.export(['u'], 'link', tmp_path / 'a') == 0   # a proposal is never exported
    decide(case, 'accept')
    assert H.export(['u'], 'link', tmp_path / 'b') == 1
    (row,) = json.loads((tmp_path / 'b/data/pi-photos/u.json').read_text())['labs'].values()
    assert row == dict(name='Seny Kamara', page='https://x.edu/kamara', credit='x.edu')


@pytest.mark.parametrize('result, status', [('http_403', 'fetch_failed'), ('http_404', 'fetch_failed'), ('robots_or_host_refusal', 'robots_or_host_refusal')])
def test_an_image_nobody_could_open_is_not_an_absence(case, monkeypatch, result, status):
    class Stored:
        def get(self, sha):
            return '<img src="kamara.jpg">'
    monkeypatch.setattr(H, 'get_live', lambda *a: (None, result))
    site = dict(url='https://x.edu/kamara', sha256='s', kind='pi_homepage')
    assert H.collect_one(H.connect('u'), object(), {'pi': 'Seny Kamara'}, site, Stored(), ())[0] == status


def test_an_unstored_site_is_read_live_and_an_unreadable_one_stays_open(case, monkeypatch):
    class Nothing:
        def get(self, sha):
            return None
    site = dict(url='https://x.edu/kamara', kind='pi_homepage')
    pi = {'pi': 'Seny Kamara', 'listings': [dict(sha256='l', url='https://x.edu/people', year=2026)]}
    monkeypatch.setattr(H, 'get_live', lambda W, c, url, retry=False: (b'<p>no picture</p>', 'ok'))
    assert H.collect_one(H.connect('u'), object(), pi, site, Nothing(), ())[0] == 'no_photo_on_checked_pages'
    monkeypatch.setattr(H, 'get_live', lambda W, c, url, retry=False: (None, 'http_403'))
    assert H.collect_one(H.connect('u'), object(), pi, site, Nothing(), ())[0] == 'no_stored_page'
    listing = type('L', (), {'get': lambda self, sha: b'<p>list</p>'})()
    assert H.collect_one(H.connect('u'), object(), pi, site, listing, ())[0] == 'fetch_failed'


def test_a_silent_host_is_asked_once_per_run(case, monkeypatch):
    c = H.connect('u')
    c.execute('create table robots (host text primary key, fetched_at text, status int, body text)')
    c.execute("insert into robots values ('dead.edu', '', -1, '')")
    asked = []

    class Web:
        @staticmethod
        def live(c, url, refresh=False):
            asked.append(url)
    monkeypatch.setattr(H, 'DEAD', set())
    assert [H.get_live(Web, c, f'https://dead.edu/{i}.jpg') for i in range(3)] == [(None, 'http_-1')] * 3 and len(asked) == 1


def test_a_placeholder_is_refused_for_everybody(case):
    decide(case, 'reject', note='wrong person')
    c = H.connect('u')
    assert H.rejected(c, 'Seny Kamara') == {case} and not H.rejected(c, 'No Photo')
    decide(case, 'reject', note='placeholder silhouette')
    assert H.rejected(c, 'No Photo') == {case}
    assert not H.candidates([('<img src="profile-default.jpg" alt="Profile Image">', 'https://x.edu/kamara', 'school_profile', 's')], KEYS)


def test_a_directory_served_as_data_gives_the_photo_and_the_page():
    data = json.dumps({'people': [{'name': 'Seny Kamara', 'link': '/p/kamara.html', 'image': '/i/kamara-1.jpg'}, {'name': 'Brenda Rubenstein', 'link': '/p/br.html', 'image': '/i/br.jpg'}]}).encode()
    assert [c['url'] for c in H.candidates([(data, 'https://x.edu/data.json', 'department_listing', 's')], KEYS, COLLEAGUES)] == ['https://x.edu/i/kamara-1.jpg']
    assert H.name_links(data, 'https://x.edu/data.json', KEYS) == [('https://x.edu/p/kamara.html', None)]


def test_name_links_skip_ambiguous_and_profile_hosts():
    url = 'https://x.edu/people'
    assert not H.name_links('<a href="/a">Seny Kamara</a><a href="/b">Seny Kamara</a>', url, KEYS)
    assert not H.name_links('<a href="https://orcid.org/1">Seny Kamara</a><a href="mailto:x">Seny Kamara</a>', url, KEYS)


@pytest.mark.parametrize('page, status', [((b'<img src="kamara.jpg">', 'ok'), 'proposed'), ((b'<p>none</p>', 'ok'), 'no_photo_on_checked_pages'), ((None, 'http_404'), 'no_stored_page')])
def test_the_link_under_the_name_is_followed_and_a_listing_alone_never_closes(case, monkeypatch, page, status):
    listing = type('L', (), {'get': lambda self, sha: b'<a href="/~seny/">Seny Kamara</a>'})()
    c = H.connect('u')
    c.execute('create table live (url text, sha256 text, raw_zlib blob)')
    monkeypatch.setattr(H, 'get_live', lambda W, c, url, retry=False: page if url.endswith('/~seny/') else (b'img', 'ok'))
    monkeypatch.setattr(H, 'measure', lambda b: ('jpeg', 300, 300))
    pi = {'pi': 'Seny Kamara', 'listings': [dict(sha256='l', url='https://x.edu/people', year=2026)]}
    assert H.collect_one(c, object(), pi, None, listing, ())[0] == status


def test_an_unnamed_picture_shown_for_a_colleague_too_is_not_proposed(case, monkeypatch):
    page = type('L', (), {'get': lambda self, sha: b'<img src="campus.jpg">'})()
    c = H.connect('u')
    c.execute('create table live (url text, sha256 text, raw_zlib blob)')
    monkeypatch.setattr(H, 'get_live', lambda *a: (b'img', 'ok'))
    monkeypatch.setattr(H, 'measure', lambda b: ('jpeg', 300, 300))
    site = dict(url='https://x.edu/a', sha256='s', kind='school_profile')
    first, detail = H.collect_one(c, object(), {'pi': 'No Photo'}, site, page, ())
    c.execute('insert or replace into outcomes values (?,?,?,?)', ('No Photo', first, 'now', json.dumps(detail)))
    assert first == 'proposed' and detail['photo']['why'] == 'lead_image_on_own_profile'
    assert H.collect_one(c, object(), {'pi': 'Seny Kamara'}, site, page, ())[0] == 'no_photo_on_checked_pages'


def test_initials_do_not_make_a_full_name():
    keys = H.name_keys(['Katie K H Chan', 'K H Chan'])
    assert H.score('Prof. CHAN, C H', 'chchan_1.jpg', keys, 'department_listing')[0] == 0
    assert H.score('Prof. Katie Chan', 'x.jpg', keys, 'department_listing')[1] == 'full_name_in_text'


def test_the_pis_own_words_are_not_a_colleague_and_initials_only_names_still_work():
    # surname first with initials last: the surname plus one shared initial is not a name (CityU)
    assert H.name_keys(['CHAN, Katie K H', 'CHAN, C H']) == [('katie', 'chan'), ('c', 'chan')]
    assert H.score('Prof. CHAN, Rosa H M', 'rosachan.jpg', H.name_keys(['Katie K H Chan', 'CHAN, Katie K H']), 'department_listing')[0] == 0
    assert H.score('Prof. WONG, Alex M H', 'wong-alex.jpg', H.name_keys(['WONG, Eric W M']), 'department_listing')[0] == 0
    assert H.score('Leong Wei Lin', 'x.png', H.name_keys(['Wei Lin LEONG']), 'department_listing', {('wei', 'lin')})[0] == 100
    keys = H.name_keys(['R. Sekar'])
    assert H.score('R. Sekar portrait', 'x.jpg', keys, 'department_listing', COLLEAGUES)[0] == 100
    assert H.score('R. Sekar portrait', 'x.jpg', keys, 'department_listing', {('uma', 'sekar')})[0] == 0


def test_images_drawn_by_a_page_script_carry_their_name():
    page = """<script>var ret = [{"title":"李波","url":"../info/1.htm","picUrl":"/__local/a.jpg","fields":{"zc":"x"}},{"title":"刘祥龙","url":"../info/2.htm","picUrl":"/__local/b.jpg"},
      {"title":"王磊","url":"../info/3.htm","picUrl":"/__local/c.jpg"},{"title":"王磊","url":"../info/4.htm","picUrl":"/__local/d.jpg"}];</script>
      <script>u.addimg("/_resources/e.jpg?randomid=1","","曹忠升","17576");</script>"""
    url = 'https://x.edu.cn/szdw/list.htm'
    found = lambda name: [c['url'] for c in H.candidates([(page, url, 'department_listing', 's')], H.name_keys([name]))]
    assert found('刘祥龙') == ['https://x.edu.cn/__local/b.jpg']
    assert found('曹忠升') == ['https://x.edu.cn/_resources/e.jpg?randomid=1']
    assert found('王磊') == []   # two people of one name
    assert H.name_links(page, url, H.name_keys(['刘祥龙']))[0][0] == 'https://x.edu.cn/info/2.htm'
    assert H.name_links(page, url, H.name_keys(['王磊'])) == []


def test_a_lab_site_at_the_pis_own_address_is_their_page():
    find = lambda url, name, img: [c['why'] for c in H.candidates([(img, url, 'lab_site', 's')], H.name_keys([name]))]
    assert find('https://ylmao.github.io/', 'Yunlong Mao [NJU primary c87]', '<img src="portrait.jpg">') == ['portrait_word_on_own_page']
    assert find('https://personal.ntu.edu.sg/anwitaman/', 'Anwitaman Datta', '<img src="images/anwitaman.jpg">') == ['first_name_on_own_page']
    assert find('https://maolab.org/', 'Yunlong Mao', '<img src="portrait.jpg">') == []
    assert find('https://ylmao.github.io/', 'Yunlong Mao', '<img src="https://s01.flagcounter.com/mini/a.png">') == []


def test_a_chinese_portrait_label_is_not_a_name():
    page = '<img src="/DFS/file/2020/x.jpg" alt="头像">'
    assert H.candidates([(page, 'https://x.edu.cn/fuxiao/', 'school_profile', 's')], H.name_keys(['伏晓']))[0]['why'] == 'portrait_word_on_own_page'


def test_an_alt_text_that_repeats_the_file_name_is_not_another_person():
    page = '<img src="/people/faculty/images/jfcai.jpg" alt="jfcai">'
    assert H.candidates([(page, 'https://x.edu/profile/jfcai', 'school_profile', 's')], H.name_keys(['Jian-Feng Cai']))[0]['why'] == 'lead_image_on_own_profile'


def test_a_name_inside_another_name_is_not_a_match():
    s = lambda f, n: H.score('', f, H.name_keys([n]), 'department_listing')[1]
    assert s('zhangjingzhao.jpg', 'Zhao Hang') == 'listing_image_without_full_name'
    for f, n in (('zhangjingzhao.jpg', 'Zhang Jingzhao'), ('jeffhuang.png', 'Jeff Huang'), ('smithjohn2.jpg', 'John Smith'), ('john-smithphoto.jpg', 'John Smith'), ('li_wei.jpg', 'Wei Li'), ('정재웅교수.jpg', '정재웅')):
        assert s(f, n) == 'full_name_in_file_name', f


def test_gone_takes_only_the_pis_with_a_dead_image_link(case, tmp_path, monkeypatch):
    names = ['Dead Link', 'Refused Site', 'Host Down', 'Seny Kamara']
    (tmp_path / 'pis.json').write_text(json.dumps([{'pi': n} for n in names]))
    c = H.connect('u')
    for n, result in zip(names, ('http_404', 'robots_or_host_refusal', 'http_-1')):
        c.execute('insert into outcomes values (?,?,?,?)', (n, 'fetch_failed', 'now', json.dumps(dict(tried=[dict(url='u', result=result)]))))
    c.commit()
    seen = []
    monkeypatch.setattr(H, 'websites', lambda s: {})
    monkeypatch.setattr(H, 'Pages', lambda s: None)
    monkeypatch.setattr(H, 'collect_one', lambda c, W, p, *a: (seen.append(p['pi']), ('fetch_failed', {}))[1])
    H.collect('u', offline=True, gone=True)
    assert seen == ['Dead Link', 'Host Down']


def test_a_plain_portrait_beats_a_news_picture():
    html = '<img src="news.jpg" alt="Seny Kamara receiving an award certificate from Marco Livesu"><img src="kamara.jpg">'
    assert [c['url'][-10:] for c in H.candidates([(html, 'https://x.edu/kamara', 'school_profile', 's')], KEYS)] == ['kamara.jpg', '.edu/news.jpg'[-10:]]


def test_an_expired_image_link_is_read_again_from_the_live_page(case, monkeypatch):
    class Stored:
        def get(self, sha):
            return '<img src="/signed/old/kamara.jpg">'
    asked = []

    def live(W, c, url, retry=False):
        asked.append(url)
        return {'https://x.edu/kamara': (b'<img src="/signed/new/kamara.jpg">', 'ok'), 'https://x.edu/signed/new/kamara.jpg': (b'img', 'ok')}.get(url, (None, 'http_404'))
    monkeypatch.setattr(H, 'get_live', live)
    monkeypatch.setattr(H, 'measure', lambda b: ('jpeg', 300, 300))
    site = dict(url='https://x.edu/kamara', sha256='s', kind='school_profile')
    c = H.connect('u')
    c.execute('create table live (url text, sha256 text, raw_zlib blob)')
    status, detail = H.collect_one(c, type('W', (), {})(), {'pi': 'Seny Kamara'}, site, Stored(), ())
    assert status == 'proposed' and detail['photo']['url'].endswith('/new/kamara.jpg') and asked.count('https://x.edu/kamara') == 1


@pytest.mark.skipif(not shutil.which('convert'), reason='ImageMagick not installed')
def test_measure_and_thumbnail():
    png = subprocess.run(['convert', '-size', '640x800', 'xc:red', 'png:-'], capture_output=True, check=True).stdout
    assert H.measure(png) == ('png', 640, 800)
    assert H.measure(H.thumbnail(png, 'png')) == ('jpeg', 256, 320)
    assert H.measure(b'<html>not an image</html>') is None
    assert H.shape_problem(1200, 300) and H.shape_problem(40, 40) and not H.shape_problem(300, 400)


def test_archive_addresses_are_ascii():
    asked = []
    W = type('W', (), dict(wb=type('B', (), dict(raw_get=staticmethod(lambda url: (asked.append(url), (url, 200, {}, b'x'))[1])))))
    assert H.get_archived(W, dict(url='http://x.edu.cn/jiang_副本7.jpg', archive_ts=None)) == (b'x', 'ok')
    H.get_archived(W, dict(url='http://x.edu/a%20b.jpg?v=1&w=2', archive_ts='2020'))
    assert asked == ['https://web.archive.org/web/2024id_/http://x.edu.cn/jiang_%E5%89%AF%E6%9C%AC7.jpg',
                     'https://web.archive.org/web/2020id_/http://x.edu/a%20b.jpg?v=1&w=2']
