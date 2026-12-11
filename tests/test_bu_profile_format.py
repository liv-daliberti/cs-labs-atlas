"""BU profile format: fixture cut from the stored live page www.bu.edu/cds-faculty/profile/xuezhou-jack-zhang/ (2026-12-10); contact items removed."""
import importlib.util
import pathlib

_spec = importlib.util.spec_from_file_location('profile_formats', pathlib.Path(__file__).resolve().parents[1] / 'tools' / 'profile_formats.py')
PF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PF)

PAGE = ('<article class="content-area profile type-profile"><h1 class="page-title">Xuezhou (Jack) Zhang</h1>'
        '<h2 class="profile-single-title">Assistant Professor of Computing &#038; Data Sciences</h2>'
        '<ul class="profile-details-list"><li class="profile-details-item profile-details-title"><span class="label">Title </span>'
        'Assistant Professor of Computing &#038; Data Sciences</li><li class="profile-details-item profile-details-office"><span class="label">Office </span>CDS 1421</li></ul></article>')
NO_H2 = PAGE.replace('<h2 class="profile-single-title">Assistant Professor of Computing &#038; Data Sciences</h2>', '')


def test_name_and_title_and_registration():
    out = PF.parse(PAGE, 'bu_profile_single')
    assert out == dict(name_listed='Xuezhou (Jack) Zhang', titles=['Assistant Professor of Computing & Data Sciences'])
    assert 'CDS 1421' not in str(out)


def test_title_falls_back_to_details_item_and_navigation_page_is_none():
    assert PF.parse(NO_H2, 'bu_profile_single')['titles'] == ['Assistant Professor of Computing & Data Sciences']
    assert PF.parse('<html><body><p>nothing</p></body></html>', 'bu_profile_single') is None


def test_cs_site_h2_profile_title():
    page = '<article class="profile"><h1 class="page-title">Abraham Matta</h1><h2 class="profile-title">Professor &amp; Chair</h2></article>'
    assert PF.parse(page, 'bu_profile_single') == dict(name_listed='Abraham Matta', titles=['Professor & Chair'])
