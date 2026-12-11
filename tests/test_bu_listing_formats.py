"""Boston University listing format fixtures. Each fixture is cut from a real stored Wayback capture (items copied verbatim, section headings kept):
CS 20160610, 20200626 and 20240604 (www.bu.edu/cs/people/faculty/), CS 20250407 (www.bu.edu/cs/about/people/faculty/), CDS 20230323
(www.bu.edu/cds-faculty/culture-community/faculty/). No contact lines occur on these pages."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

CS_2016 = '<h1>Faculty</h1>\n<ul class="profile-list">\n<li><a href="http://www.bu.edu/cs/jonathan-appavoo/"><img class="aligncenter size-half wp-image-34" title="Professor" alt="Jonathan Appavoo" src="/cs/files/2011/10/Appavoo2.jpg" height="225" width="150" /></a><a class="name" href="http://www.bu.edu/cs/jonathan-appavoo/">Jonathan Appavoo</a><span class="title">Associate Professor</span><span class="education">PhD, U Toronto</span><span class="research">Operating Systems, Parallel Architecture and Software, Cloud Computing, and Exploratory Hybrid Systems</span></li>\n<li><a href="http://www.bu.edu/cs/azer-bestavros/"><img class="aligncenter size-half wp-image-36" alt="Azer Bestavros" src="/cs/files/2011/10/Bestavros.jpg" height="225" width="150" /></a><a class="name" href="http://www.bu.edu/cs/azer-bestavros/">Azer Bestavros</a><span class="title">Professor</span><span class="education">PhD, Harvard U</span><span class="research">Networking; Distributed/Cloud Computing; Safety Certification of Systems and Networks</span></li>\n</ul>\n<h1><br style="clear: both;" />Affiliated Faculty</h1>\n<ul class="profile-list">\n<li><a href="http://people.bu.edu/zg/"><img class="aligncenter" alt="Giorgos Zervas" src="/cs/files/2016/02/zervas.jpg" height="225" width="150" /></a><a class="name" href="http://people.bu.edu/zg/">Giorgos Zervas</a><span class="title">Assistant Professor of Marketing, Boston University Questrom School of Business</span><span class="education">PhD, Boston University</span><span class="research">Marketing, computer science, and economics</span></li>\n</ul>'

CS_2020 = '<h1>Department Faculty</h1>\n<div class="profile-listing"><ul class="advanced">\n<li class="has-title">\n\t<a href="http://www.bu.edu/cs/profiles/jappavoo/">\n\t\t\t\t\t<figure><img width="100" height="150" src="/cs/files/2011/10/Appavoo.jpg" alt="" /></figure>\t\t\t\t<p class="profile-name">Jonathan Appavoo</p>\n\t\t<p class="profile-title">Associate Professor</p>\t</a>\n</li>\n<li class="has-title">\n\t<a href="http://www.bu.edu/cs/profiles/mathan/">\n\t\t\t\t\t<figure><img width="134" height="150" src="/cs/files/2018/08/manos-portrait-568x636.jpg" alt="" /></figure>\t\t\t\t<p class="profile-name">Manos Athanassoulis</p>\n\t\t<p class="profile-title">Assistant Professor</p>\t</a>\n</li>\n</ul></div>\n<h1>Affiliated Faculty</h1>\n<div class="profile-listing"><ul class="advanced">\n<li class="has-title">\n\t<a href="http://www.bu.edu/cs/profiles/georgios-zervas/">\n\t\t\t\t\t<figure><img width="100" height="150" src="/cs/files/2016/02/zervas-e1478187099670.jpg" alt="" /></figure>\t\t\t\t<p class="profile-name">Georgios Zervas</p>\n\t\t<p class="profile-title">Assistant Professor of Marketing &#8211; Questrom School of Business</p>\t</a>\n</li>\n</ul></div>'

CS_2024 = '<h2>Department Faculty</h2>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-8826 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cs/profiles/jappavoo/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2011/10/Appavoo-150x150.jpg" class="attachment-thumbnail size-thumbnail" alt="" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Jonathan Appavoo</h6>\n\t\t<p class="profile-title profile-title-advanced">Associate Professor</p>\t</a>\n\n\t\n</li>\n<li class="profile-item profile-item-advanced has-title post-11781 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cs/profiles/mathan/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2018/08/manos-portrait-e1664481432897-150x150.jpg" class="attachment-thumbnail size-thumbnail" alt="" srcset="https://www.bu.edu/cs/files/2018/08/manos-portrait-e1664481432897-150x150.jpg 150w, https://www.bu.edu/cs/files/2018/08/manos-portrait-e1664481432897-550x550.jpg 550w, https://www.bu.edu/cs/files/2018/08/manos-portrait-e1664481432897-300x300.jpg 300w, https://www.bu.edu/cs/files/2018/08/manos-portrait-e1664481432897-100x100.jpg 100w, https://www.bu.edu/cs/files/2018/08/manos-portrait-e1664481432897.jpg 599w" sizes="(max-width: 150px) 100vw, 150px" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Manos Athanassoulis</h6>\n\t\t<p class="profile-title profile-title-advanced">Assistant Professor</p>\t</a>\n\n\t\n</li>\n</ul>\n<h2>Affiliated Faculty</h2>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-10009 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cs/profiles/zg/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2016/02/zervas-e1478187099670-150x150.jpg" class="attachment-thumbnail size-thumbnail" alt="" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Georgios Zervas</h6>\n\t\t<p class="profile-title profile-title-advanced">Associate Professor &#8211; Questrom School of Business</p>\t</a>\n\n\t\n</li>\n</ul>'

CS_2025 = '<h3><em>Professors</em></h3>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-8891 profile type-profile status-publish hentry affiliation-full-prof">\n\t<a href="https://www.bu.edu/cs/profiles/best/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2017/02/square-azer-150x150.jpg" class="attachment-thumbnail size-thumbnail" alt="" srcset="https://www.bu.edu/cs/files/2017/02/square-azer-150x150.jpg 150w, https://www.bu.edu/cs/files/2017/02/square-azer-300x300.jpg 300w, https://www.bu.edu/cs/files/2017/02/square-azer-100x100.jpg 100w, https://www.bu.edu/cs/files/2017/02/square-azer.jpg 302w" sizes="(max-width: 150px) 100vw, 150px" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Azer Bestavros</h6>\n\t\t<p class="profile-title profile-title-advanced">Professor &#038; Associate Provost for Computing &#038; Data Sciences</p>\t</a>\n\n\t\n</li>\n<li class="profile-item profile-item-advanced has-title post-9026 profile type-profile status-publish hentry affiliation-fact-lead affiliation-full-prof">\n\t<a href="https://www.bu.edu/cs/profiles/betke/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2021/03/betke-square-150x150.jpg" class="attachment-thumbnail size-thumbnail" alt="" srcset="https://www.bu.edu/cs/files/2021/03/betke-square-150x150.jpg 150w, https://www.bu.edu/cs/files/2021/03/betke-square-300x300.jpg 300w, https://www.bu.edu/cs/files/2021/03/betke-square-100x100.jpg 100w, https://www.bu.edu/cs/files/2021/03/betke-square.jpg 420w" sizes="(max-width: 150px) 100vw, 150px" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Margrit Betke</h6>\n\t\t<p class="profile-title profile-title-advanced">Professor, Director of the Masters Admissions and Director of the Masters in AI Program</p>\t</a>\n\n\t\n</li>\n</ul>\n<h3><em>Lecturers</em></h3>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-10009 profile type-profile status-publish hentry affiliation-aff-faculty">\n\t<a href="https://www.bu.edu/cs/profiles/zg/" class="profile-link profile-link-advanced">\n\t\t<figure class="profile-photo profile-photo-advanced">\n\t\t\t<img width="150" height="150" src="/cs/files/2017/05/zg-150x150.jpeg" class="attachment-thumbnail size-thumbnail" alt="" srcset="https://www.bu.edu/cs/files/2017/05/zg-150x150.jpeg 150w, https://www.bu.edu/cs/files/2017/05/zg-100x100.jpeg 100w, https://www.bu.edu/cs/files/2017/05/zg.jpeg 252w" sizes="(max-width: 150px) 100vw, 150px" />\t\t</figure>\n\n\t\t<h6 class="profile-name profile-name-advanced">Georgios Zervas</h6>\n\t\t<p class="profile-title profile-title-advanced">Associate Professor &#8211; Questrom School of Business</p>\t</a>\n\n\t\n</li>\n</ul>'

CDS_2023 = '<h1 class="page-title u-visually-hidden">Faculty Members</h1>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-795 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cds-faculty/profile/yves-atchade/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2021/02/atchade_pic-300x300.jpg" alt="" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Aguêmon Yves Atchadé</h6>\n\t\t<p class="profile-title profile-title-advanced">Professor of Mathematics &#038; Statistics <br />\n+ Computing &#038; Data Sciences</p>\t</a>\n\n\t\n</li>\n<li class="profile-item profile-item-advanced has-title post-2797 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cds-faculty/profile/azer-bestavros/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2022/07/azer-300x300.jpeg" alt="" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Azer Bestavros</h6>\n\t\t<p class="profile-title profile-title-advanced">Warren Distinguished Professor of Computer Science<br />\n+ Associate Provost for Computing &#038; Data Sciences</p>\t</a>\n\n\t\n</li>\n</ul>'

CDS_2020 = '<ul class="founders">\n<li><a href="http://math.bu.edu/people/atchade/">Yves Atchadé</a></li>\n<li><a href="http://www.cs.bu.edu/fac/betke/">Margrit Betke</a></li>\n<li><a href="http://www.cs.bu.edu/fac/byers/">John Byers</a></li>\n</ul>'

CDS_2021 = '<h1 class="page-title u-visually-hidden">Faculty Members</h1>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-795 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cds-faculty/profile/yves-atchade/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2021/02/atchade_pic-300x300.jpg" alt="" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Aguêmon Yves Atchadé</h6>\n\t\t<p class="profile-title profile-title-advanced">Professor<br />\nFounding Faculty<br />\nMathematics &#038; Statistics, CAS</p>\t</a>\n\n\t\n</li>\n<li class="profile-item profile-item-advanced has-title post-797 profile type-profile status-publish hentry">\n\t<a href="https://www.bu.edu/cds-faculty/profile/margrit-betke/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2021/02/Betke-2-636x636-1-300x300.jpg" alt="" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Margrit Betke</h6>\n\t\t<p class="profile-title profile-title-advanced">Professor<br />\nFounding Faculty<br />\nComputer Science, CAS</p>\t</a>\n\n\t\n</li>\n</ul>'

CDS_2025 = '<h1 class="page-title u-visually-hidden">Faculty Members</h1>\n<ul class="profile-listing profile-format-advanced">\n<li class="profile-item profile-item-advanced has-title post-828 profile type-profile status-publish hentry affiliation-affiliated-faculty affiliation-faculty affiliation-faculty-director affiliation-faculty-leadership affiliation-omds affiliation-research-stream profile_tax-georgios-zervas">\n\t<a href="https://www.bu.edu/cds-faculty/profile/georgios-zervas/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2021/02/zg.jpeg" alt="Headshot of Giorgos Zervas, Associate Professor of Marketing and Computing &amp; Data Science at BU Faculty of Computing &amp; Data Sciences" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Georgios Zervas</h6>\n\t\t<p class="profile-title profile-title-advanced">Associate Professor of Marketing + Computing &#038; Data Sciences<br />\nDirector of CDS Online Programs</p>\t</a>\n\n\t\n</li>\n<li class="profile-item profile-item-advanced has-title post-8793 profile type-profile status-publish hentry affiliation-faculty affiliation-primary-faculty affiliation-research-stream profile_tax-xuezhou-jack-zhang">\n\t<a href="https://www.bu.edu/cds-faculty/profile/xuezhou-jack-zhang/" class="profile-link profile-link-advanced">\n\t\t\t\t\t<figure class="profile-photo profile-photo-advanced"><img width="150" height="150" src="/cds-faculty/files/2023/06/Jack-Zhang-300x300.jpg" alt="Xuezhou (Jack) Zhang" /></figure>\t\t\t\t<h6 class="profile-name profile-name-advanced">Xuezhou (Jack) Zhang</h6>\n\t\t<p class="profile-title profile-title-advanced">Assistant Professor of Computing &#038; Data Sciences</p>\t</a>\n\n\t\n</li>\n</ul>'


def _names(rows):
    return [r['name_listed'] for r in rows]


def test_cs_2016_span_items_and_sections():
    rows = F.bu_profile_list(CS_2016)
    assert len(rows) == 3
    assert rows[0]['name_listed'] == 'Jonathan Appavoo' and rows[0]['titles'] == ['Associate Professor'] and rows[0]['division'] == 'Faculty'
    assert rows[-1]['division'] == 'Affiliated Faculty' and 'Marketing' in rows[-1]['titles'][0]
    assert 'PhD' not in str(rows)
    assert not F.is_paged(CS_2016)


def test_cs_2020_has_title_items():
    rows = F.bu_profile_list(CS_2020)
    assert len(rows) == 3
    assert rows[0]['name_listed'] == 'Jonathan Appavoo' and rows[0]['division'] == 'Department Faculty'
    assert rows[-1]['division'] == 'Affiliated Faculty' and rows[-1]['profile'].endswith('/cs/profiles/georgios-zervas/')
    assert not F.is_paged(CS_2020)


def test_cs_2024_advanced_items():
    rows = F.bu_profile_list(CS_2024)
    assert len(rows) == 3
    assert rows[1]['name_listed'] == 'Manos Athanassoulis' and rows[1]['titles'] == ['Assistant Professor']
    assert rows[-1]['division'] == 'Affiliated Faculty' and rows[-1]['titles'] == ['Associate Professor \u2013 Questrom School of Business']


def test_cs_2025_rank_sections():
    rows = F.bu_profile_list(CS_2025)
    assert [r['division'] for r in rows] == ['Professors', 'Professors', 'Lecturers']
    assert rows[0]['name_listed'] == 'Azer Bestavros' and rows[0]['titles'] == ['Professor & Associate Provost for Computing & Data Sciences']


def test_cds_two_line_titles():
    rows = F.bu_profile_list(CDS_2023)
    assert _names(rows) == ['Aguêmon Yves Atchadé', 'Azer Bestavros']
    assert rows[0]['titles'] == ['Professor of Mathematics & Statistics', '+ Computing & Data Sciences']
    assert rows[0]['division'] == 'Faculty Members'


def test_registered_with_detector_for_every_era():
    fn, det = F.FORMATS['bu_profile_list']
    for html in (CS_2016, CS_2020, CS_2024, CS_2025, CDS_2023):
        assert det.search(html)


def test_cds_founders_names_only():
    rows = F.bu_cds_founders(CDS_2020)
    assert _names(rows) == ['Yves Atchad\u00e9', 'Margrit Betke', 'John Byers']
    assert all(r['titles'] == ['Founding Members'] for r in rows)
    assert rows[0]["quote_parts"] == ["Yves Atchad\u00e9", "Founding Members"]
    assert F.bu_cds_any(CDS_2020) == rows
    assert not F.is_paged(CDS_2020)


def test_cds_dispatch_covers_profile_eras():
    for html in (CDS_2021, CDS_2025):
        rows = F.bu_cds_any(html)
        assert rows and rows == F.bu_profile_list(html) and not F.is_paged(html)
    assert F.bu_cds_any(CDS_2021)[0]['titles'] == ['Professor', 'Founding Faculty', 'Mathematics & Statistics, CAS']
    assert F.bu_cds_any(CDS_2025)[-1]['name_listed'] == 'Xuezhou (Jack) Zhang'
    assert F.FORMATS['bu_cds_any'][1].search(CDS_2020) and F.FORMATS['bu_cds_any'][1].search(CDS_2025)
