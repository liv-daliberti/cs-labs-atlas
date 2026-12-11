"""CU Boulder CS profile format (tools/profile_formats.py). Fixture cut from the real 20201026 capture (the 20180401 capture of /cs/aaron-clauset has the same body with class page__title) of www.colorado.edu/cs/ken-anderson (contact lines removed)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('profile_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'profile_formats.py'))
PF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PF)

PAGE = ('<h1 class="page-title title " id="page-title">\n                  Ken  Anderson                </h1>'
        '<div class="person-job-titles">Department Chair &bull; Professor</div><div class="person-departments">ECOT 726</div>')

PAGE_2018 = '<h1 class="page__title title " id="page-title">Aaron Clauset</h1><div class="person-job-titles">Assistant Professor </div><div class="person-departments">ECES 118B</div>'


def test_profile_2018_layout():
    assert PF.parse(PAGE_2018, 'cuboulder_cs_profile') == dict(name_listed='Aaron Clauset', titles=['Assistant Professor'])


def test_profile_name_and_titles():
    assert PF.parse(PAGE, 'cuboulder_cs_profile') == dict(name_listed='Ken Anderson', titles=['Department Chair', 'Professor'])
    assert PF.parse('<h1 id="page-title">News</h1>', 'cuboulder_cs_profile') is None
