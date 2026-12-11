import importlib.util
from pathlib import Path

_TOOLS = Path(__file__).resolve().parents[1] / 'tools'
_spec = importlib.util.spec_from_file_location('profile_formats_ucsc_test', _TOOLS / 'profile_formats.py')
PF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PF)

# Excerpt of the stored Wayback capture 2019-01-05 of www.soe.ucsc.edu/people/palvaro (Drupal 7); e-mail, office and the research/student blocks dropped.
PAGE = '''<html><head><title>Peter Alvaro | Jack Baskin School of Engineering</title></head><body>
<div id="body-wrapper"><h1>Peter Alvaro</h1><div id="content"><form id="soe-people-profile-view">
<div id="edit-title" class="form-item form-type-item"><label for="edit-title">Title </label>
<ul> <li>Assistant Professor, Computer Science and Engineering</li> </ul></div>
<div id="edit-departmentnumber" class="form-item form-type-item"><label>Department </label><ul> <li>Computer Science and Engineering</li> </ul></div>
</form></div></div></body></html>'''


def test_profile_name_and_title():
    assert PF.parse(PAGE, 'ucsc_soe_profile') == dict(name_listed='Peter Alvaro', titles=['Assistant Professor, Computer Science and Engineering'])


def test_not_a_profile():
    assert PF.parse('<html><body><h1>Page not found</h1></body></html>', 'ucsc_soe_profile') is None
