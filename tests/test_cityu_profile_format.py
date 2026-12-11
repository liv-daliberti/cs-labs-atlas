"""CityU staff-profile format: fixtures cut from the stored Wayback captures of www6.cityu.edu.hk/stfprofile/csjia.htm (2019-04-02) and
www.cs.cityu.edu.hk/profile/itqli.html (2018-07-30); contact blocks omitted."""
import importlib.util
import pathlib

_spec = importlib.util.spec_from_file_location('profile_formats', pathlib.Path(__file__).resolve().parents[1] / 'tools' / 'profile_formats.py')
PF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PF)

JIA = '<body><div id="cityu-content"><h1> Prof. JIA Xiaohua (賈小華教授)</h1><p>BSc MEng UST of China, DSc Tokyo, FIEEE</p><h2>Head &amp; Chair Professor of CS</h2><h2> Contact Information</h2></div></body>'
LI = '<body><h1>Prof LI, Qing 李青</h1><p>BEng Hunan</p><h2>Professor</h2><h2>Contact Information</h2></body>'


def test_family_first_without_comma_is_not_read_and_given_first_is():
    assert PF.parse(JIA, 'cityu_staff_profile') is None
    out = PF.parse(JIA.replace('JIA Xiaohua', 'Gerhard Petrus HANCKE'), 'cityu_staff_profile')
    assert out['name_listed'] == 'Gerhard Petrus HANCKE'
    assert PF.same_person(out['name_listed'], 'Gerhard Petrus HANCKE')


def test_comma_form_and_non_profile():
    out = PF.parse(LI, 'cityu_staff_profile')
    assert out == dict(name_listed='LI, Qing', titles=['Professor'])
    assert PF.same_person(out['name_listed'], 'Qing 李青 LI')
    assert PF.parse('<body><h1>Not Found</h1></body>', 'cityu_staff_profile') is None
