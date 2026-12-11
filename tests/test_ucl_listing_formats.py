"""UCL Computer Science listing formats. Fixtures are rows cut from real stored Wayback captures (contact cells removed): www.cs.ucl.ac.uk/people/ 20170620, 20200919, 20240508 and
www.ucl.ac.uk/computer-science/people/computer-science-academic-staff 20200619, 20220706, 20240525."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

L17 = '<a name="academicstaff"></a>\n<ul>\n<li><a href="/people/L.Agapito.html"><strong>Lourdes Agapito,</strong></a>\nRoom GS5.10, Phone 57122</li>\n<li><a href="/people/D.Alexander.html"><strong>Daniel Alexander,</strong></a>\nRoom EFB3.04, Phone 32419</li>\n<li><a href="/people/J.Alglave.html"><strong>Jade Alglave,</strong></a>\nRoom 5.23, Phone 30167</li>\n<li><a href="/people/S.Arridge.html"><strong>Simon Arridge,</strong></a>\nRoom EFB3.05, Phone 33714</li>\n</ul>'

L20 = '<a name="academicstaff"></a>\n<ul>\n<li><a href="D.Adamskiy.html"><strong>Dmitry Adamskiy,</strong></a>\nRoom 90HH1.091D, Phone 57044</li>\n<li><a href="T.Adlam.html"><strong>Tim Adlam,</strong></a>\nRoom GS1.06, Phone TBA</li>\n<li><a href="L.Agapito.html"><strong>Lourdes Agapito,</strong></a>\nRoom GS5.10, Phone 57122</li>\n<li><a href="D.Alexander.html"><strong>Daniel Alexander,</strong></a>\nRoom 90HH1.02B, Phone 65545</li>\n</ul>'

L24 = '<a name="academicstaff"></a>\n<ul>\n<li><a href="S.Abdi.html"><strong>Sarah Abdi,</strong></a>\nRoom TBA, Phone TBA</li>\n<li><a href="S.Abramsky.html"><strong>Samson Abramsky,</strong></a>\nRoom GG3.03, Phone TBA</li>\n<li><a href="D.Adamskiy.html"><strong>Dmitry Adamskiy,</strong></a>\nRoom 90HH1.091D, Phone 57044</li>\n<li><a href="L.Agapito.html"><strong>Lourdes Agapito,</strong></a>\nRoom GS5.10, Phone 57122</li>\n</ul>'

D20 = '<table><thead><tr><th scope="col">Name</th><th scope="col">Role</th><th scope="col">Email</th></tr></thead><tbody><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=TDADL29">Professor\xa0Timothy\xa0Adlam</a></td><td>Senior Lecturer in Global Disability Innovation</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=DALEX06">Professor\xa0Daniel\xa0Alexander</a></td><td>Professor of Imaging Science</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=JALGL32">Professor Jade Alglave</a></td><td>Professor of Computer Science</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=SRARR14">Professor\xa0Simon\xa0Arridge</a></td><td>Professor of Image Processing</td><td></td></tr></tbody></table>'

D22 = '<table><thead><tr><th scope="col">Name</th><th scope="col">Role</th><th scope="col">Email</th></tr></thead><tbody><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=DADAM27">Dr\xa0Dmitry Adamskiy</a></td><td>Teaching Fellow</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=TDADL29" id="back -to-top">Prof Timothy\xa0Adlam</a></td><td>Senior Lecturer in Global Disability Innovation</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=RAHMA97">Dr\xa0Riaz Ahmad</a></td><td><span><span>Lecturer (Teaching)</span></span></td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=KAKSI80">Dr Kaan Aksit</a></td><td>Associate Professor</td><td></td></tr></tbody></table>'

D24 = '<table><thead><tr><th scope="col">Name</th><th scope="col">Role</th><th scope="col">Email</th></tr></thead><tbody><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=DADAM27">Dr\xa0Dmitry Adamskiy</a></td><td>Teaching Fellow</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=TDADL29" id="back -to-top">Prof Timothy\xa0Adlam</a></td><td>Senior Lecturer in Global Disability Innovation</td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=RAHMA97">Dr\xa0Riaz Ahmad</a></td><td><span><span>Lecturer (Teaching)</span></span></td><td></td></tr><tr><td><a href="https://iris.ucl.ac.uk/iris/browse/profile?upi=KAKSI80">Dr Kaan Aksit</a></td><td>Associate Professor</td><td></td></tr></tbody></table>'


def _names(rows):
    return [r['name_listed'] for r in rows]


def test_legacy_eras():
    for h in (L17, L20, L24):
        rows = F.ucl_cs_any(h)
        assert len(rows) == 4 and all(r['titles'] == ['Academic Staff'] for r in rows)
        assert not F.is_paged(h)
        assert 'Room' not in repr(rows) and 'Phone' not in repr(rows)
    assert _names(F.ucl_cs_any(L17))[0] == 'Lourdes Agapito'
    assert F.FORMATS['ucl_cs_any'][1].search(L20)


def test_drupal_eras():
    for h in (D20, D22, D24):
        rows = F.ucl_cs_any(h)
        assert len(rows) == 4 and all(r['titles'] and r['profile'] for r in rows)
        assert not any(n.startswith(('Prof', 'Dr', 'Doctor')) for n in _names(rows))
        assert '@' not in repr(rows) and not F.is_paged(h)
    assert _names(F.ucl_cs_any(D20))[:2] == ['Timothy Adlam', 'Daniel Alexander']
    assert F.ucl_cs_any(D20)[1]['titles'] == ['Professor of Imaging Science']
