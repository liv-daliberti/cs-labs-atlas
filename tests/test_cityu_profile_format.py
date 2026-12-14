"""CityU staff-profile format: fixtures cut from the stored Wayback captures of www6.cityu.edu.hk/stfprofile/csjia.htm (2019-04-02) and
www.cs.cityu.edu.hk/profile/itqli.html (2018-07-30); contact blocks omitted."""
import importlib.util
import pathlib

_spec = importlib.util.spec_from_file_location('profile_formats', pathlib.Path(__file__).resolve().parents[1] / 'tools' / 'profile_formats.py')
PF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PF)

JIA = '<body><div id="cityu-content"><h1> Prof. JIA Xiaohua (賈小華教授)</h1><p>BSc MEng UST of China, DSc Tokyo, FIEEE</p><h2>Head &amp; Chair Professor of CS</h2><h2> Contact Information</h2></div></body>'
LI = '<body><h1>Prof LI, Qing 李青</h1><p>BEng Hunan</p><h2>Professor</h2><h2>Contact Information</h2></body>'


def test_literal_family_first_is_preserved_and_matching_is_opt_in():
    out = PF.parse(JIA, 'cityu_staff_profile')
    assert out == dict(name_listed='JIA Xiaohua', titles=['Head & Chair Professor of CS'])
    assert not PF.same_person(out['name_listed'], 'Xiaohua 賈小華 JIA')
    assert PF.same_person(out['name_listed'], 'Xiaohua 賈小華 JIA', family_first_caps=True)
    assert not PF.same_person(out['name_listed'], 'Xianghua JIA', family_first_caps=True)
    assert not PF.same_person('Jia Xiaohua', 'Xiaohua Jia', family_first_caps=True)
    out = PF.parse(JIA.replace('JIA Xiaohua', 'Gerhard Petrus HANCKE'), 'cityu_staff_profile')
    assert out['name_listed'] == 'Gerhard Petrus HANCKE'
    assert PF.same_person(out['name_listed'], 'Gerhard Petrus HANCKE')


def test_comma_form_and_non_profile():
    out = PF.parse(LI, 'cityu_staff_profile')
    assert out == dict(name_listed='LI, Qing', titles=['Professor'])
    assert PF.same_person(out['name_listed'], 'Qing 李青 LI')
    assert PF.parse('<body><h1>Not Found</h1></body>', 'cityu_staff_profile') is None


def test_actual_cached_lecturer_title_is_not_promoted():
    page = '<h1>Dr. CHAN Mang Tang (陳孟騰博士)</h1><h2>University Lecturer</h2>'
    out = PF.parse(page, 'cityu_staff_profile')
    assert out == dict(name_listed='CHAN Mang Tang', titles=['University Lecturer'])
    assert PF.same_person(out['name_listed'], 'Mang Tang 陳孟騰 CHAN', family_first_caps=True)
