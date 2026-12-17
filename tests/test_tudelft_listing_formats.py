"""Fixture tests for the TU Delft EEMCS professors-page formats (rows cut from real Wayback captures of tudelft.nl/en/eemcs/the-faculty/professors
and /ewi/over-de-faculteit/hoogleraren; phone cells removed, a few rows kept per era)."""
import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1] / 'tools' / 'listing_formats.py')
F = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(F)

EN_2019 = '<article><h1>\n\t\t\t\t\t\t\t\tProfessors\n\t\t\t\t\t\t\t</h1><table class="contenttable"><tbody><tr> <td><a href="http://staff.tudelft.nl/en/Arie.vanDeursen/" target="_blank">Prof.dr. A. van Deursen</a></td> <td><a href="http://www.se.ewi.tudelft.nl/" target="_blank">Software Engineering</a></td> <td></td> </tr><tr> <td><a href="http://staff.tudelft.nl/en/A.Hanjalic/" target="_blank">Prof.dr. A. Hanjalic</a></td> <td><a href="http://msp.ewi.tudelft.nl/" target="_blank">Multimedia Computing</a></td> <td></td> </tr><tr> <td><a href="http://staff.tudelft.nl/en/K.I.Aardal/" target="_blank">Prof.dr.ir. K.I. Aardal</a></td> <td><a href="/en/eemcs/the-faculty/departments/applied-mathematics/optimization/">Optimization</a></td> <td></td> </tr></tbody></table></article>'

NL_2019 = '<article><h1>\n\t\t\t\t\t\t\t\tHoogleraren\n\t\t\t\t\t\t\t</h1><table class="contenttable"><tbody><tr> <td><a href="http://staff.tudelft.nl/en/G.J.P.M.Houben/" target="_blank">Prof.dr.ir. G.J.P.M. Houben</a></td> <td><a href="http://www.wis.ewi.tudelft.nl/" target="_blank">Web Information Systems</a></td> <td></td> </tr><tr><td><a href="http://staff.tudelft.nl/en/J.L.G.Dietz/" target="_blank">Prof.dr.ir. J.L.G. Dietz</a></td><td><a href="http://www.wis.ewi.tudelft.nl/" target="_blank">Web Information Systems</a></td><td>&nbsp;</td> </tr></tbody></table><h2>Emeritus Professors</h2><table class="contenttable"><tbody><tr><td><a href="http://staff.tudelft.nl/en/J.L.G.Dietz/" target="_blank">Prof.dr.ir. J.L.G. Dietz</a></td><td><a href="http://www.wis.ewi.tudelft.nl/" target="_blank">Web Information Systems</a></td><td>&nbsp;</td> </tr></tbody></table></article>'

GRID_2023 = '<h1>Professors</h1><h1 class="vakgebied">Electrical Engineering</h1><div class="profile theme-blue hoverableBlock hoverableBlock--green hoverableBlock--hasLink"> <a href="https://www.tudelft.nl/staff/P.Bauer" class="hoverableBlock-imageWrap"> <div class="placeholder placeholder--square xxx"> <picture> <source type="image/webp" srcset="https://filelist.tudelft.nl/_processed_/2/9/csm_03w49_3af9c00ece.webp, https://filelist.tudelft.nl/_processed_/2/9/csm_03w49_ea0a65e409.webp 1.5x" /> <img class="hoverableBlock-image placeholder-image" src="https://filelist.tudelft.nl/_processed_/2/9/csm_03w49_abe7b001dc.jpg" width="300" height="300" alt="" /> </picture> </div> </a> <div class="box"> <h3>Prof.dr.ir. P. Bauer</h3> <ul class="profile__contactdata"> </ul> <p>DC systems, Energy conversion &amp; Storage</p></div></div><h1 class="vakgebied">Computer Science</h1><h2 class="afdeling">Intelligent Systems</h2><div class="profile theme-blue hoverableBlock hoverableBlock--green hoverableBlock--hasLink"> <a href="https://www.tudelft.nl/staff/a.hanjalic" class="hoverableBlock-imageWrap"> <div class="placeholder placeholder--square xxx"> <picture> <source type="image/webp" srcset="https://filelist.tudelft.nl/_processed_/6/6/csm_tu-delft-vlam_1c7cbdeba1.webp, https://filelist.tudelft.nl/_processed_/6/6/csm_tu-delft-vlam_02ad3fdfc4.webp 1.5x" /> <img class="hoverableBlock-image placeholder-image" src="https://filelist.tudelft.nl/_processed_/6/6/csm_tu-delft-vlam_cd694293a7.jpg" width="269" height="275" alt="" /> </picture> </div> </a> <div class="box"> <h3>Prof.dr. A. Hanjalic</h3> <ul class="profile__contactdata"> </ul> <p>Multimedia Computing</p></div></div><h2 class="afdeling">Software Technology</h2><div class="profile theme-blue hoverableBlock hoverableBlock--green hoverableBlock--hasLink"> <a href="https://www.tudelft.nl/en/staff/arie.vandeursen" class="hoverableBlock-imageWrap"> <div class="placeholder placeholder--square xxx"> <picture> <source type="image/webp" srcset="https://filelist.tudelft.nl/_processed_/1/2/csm_u4z63_ae75128f68.webp, https://filelist.tudelft.nl/_processed_/1/2/csm_u4z63_c967423a92.webp 1.5x" /> <img class="hoverableBlock-image placeholder-image" src="https://filelist.tudelft.nl/_processed_/1/2/csm_u4z63_7532cf7c96.jpg" width="300" height="300" alt="" /> </picture> </div> </a> <div class="box"> <h3>Prof.dr. A. van Deursen</h3> <ul class="profile__contactdata"> </ul> <p>Software Engineering</p></div></div>'


def test_table_era_en_2019_rows_and_chairs():
    es = F.tudelft_professors_any(EN_2019)
    assert [e['name_listed'] for e in es] == ['A. van Deursen', 'A. Hanjalic', 'K.I. Aardal']
    assert es[0]['titles'] == ['Professors', 'Software Engineering']
    assert es[1]['titles'] == ['Professors', 'Multimedia Computing']
    assert es[0]['profile'].startswith('http://staff.tudelft.nl/')
    assert all('+31' not in str(e) and '@' not in str(e) for e in es)


def test_table_era_nl_2019_emeritus_heading_and_dutch_page_heading():
    es = F.tudelft_professors_any(NL_2019)
    assert [(e['name_listed'], e['titles'][0]) for e in es] == [
        ('G.J.P.M. Houben', 'Hoogleraren'), ('J.L.G. Dietz', 'Hoogleraren'), ('J.L.G. Dietz', 'Emeritus Professors')]
    assert es[2]['titles'][1] == 'Web Information Systems'


def test_grid_era_2023_department_heading_and_dropped_field_without_department():
    es = F.tudelft_professors_any(GRID_2023)
    assert [(e['name_listed'], e['titles']) for e in es] == [
        ('A. Hanjalic', ['Professors', 'Multimedia Computing', 'Intelligent Systems']),
        ('A. van Deursen', ['Professors', 'Software Engineering', 'Software Technology'])]
    assert es[0]['profile'] == 'https://www.tudelft.nl/staff/a.hanjalic'
    assert es[0]['quote_parts'] == ['Prof.dr. A. Hanjalic', 'Multimedia Computing', 'Intelligent Systems', 'Professors']


def test_registered_formats_and_no_pager():
    for name in ('tudelft_professors_table', 'tudelft_professors_grid', 'tudelft_professors_any'):
        assert name in F.FORMATS
    assert not F.is_paged(EN_2019) and not F.is_paged(GRID_2023)


TABLE_2020 = '<h1>\n\t\t\t\t\t\t\t\tProfessors\n\t\t\t\t\t\t\t</h1><table><tr><td colspan="3"><h2 class="afdeling">Intelligent Systems</h2></td></tr><tr> <td><a href="https://www.tudelft.nl/staff/R.C.H.J.vanHam">Prof.dr. R.C.H.J. van Ham</a></td> <td><a href="https://www.tudelft.nl/?id=24104">Pattern Recognition & Bioinformatics</a></td> <td></td> </tr></table><table><tr><td colspan="3"><h2 class="afdeling">Software Technology</h2></td></tr><tr> <td><a href="https://www.tudelft.nl/staff/Arie.vanDeursen">Prof.dr. A. van Deursen</a></td> <td><a href="http://se.ewi.tudelft.nl/">Software Engineering</a></td> <td></td> </tr></table><table><tr><td colspan="3"><h2 class="afdeling">Electrical Sustainable Energy</h2></td></tr><tr> <td><a href="https://www.tudelft.nl/staff/P.Bauer">Prof.dr.ir. P. Bauer</a></td> <td><a href="https://www.tudelft.nl/?id=18164">DC systems, Energy Conversion & Storage</a></td> <td></td> </tr></table>'


def test_afdeling_table_era_2019h2_2022_keeps_department_headings():
    es = F.tudelft_professors_any(TABLE_2020)
    got = {e['name_listed']: (e['titles'][1], e['titles'][-1]) for e in es}
    assert got['A. van Deursen'] == ('Software Engineering', 'Software Technology')
    assert got['P. Bauer'][1] == 'Electrical Sustainable Energy'
    assert any(v[1] == 'Intelligent Systems' for v in got.values())
    assert all(e['titles'][0] == 'Professors' for e in es)
    assert all('+31' not in str(e) for e in es)


def test_printed_titles_are_not_part_of_the_name_but_stay_in_the_quote():
    """2026-12-16: 'Prof.dr. A. Hanjalic' and 'Alan Hanjalic' were two census persons; the census initials rule joins them once the title is gone."""
    es = F.tudelft_professors_any(GRID_2023)
    assert es[0]['quote_name'] == 'Prof.dr. A. Hanjalic' and es[0]['quote_parts'][0] == 'Prof.dr. A. Hanjalic'
    assert F._tudelft_bare_name('Prof. dr. F.A.Oliehoek') == 'F.A. Oliehoek'
    assert F._tudelft_bare_name('Dr. ir. Rafael Bidarra') == 'Rafael Bidarra'
    for given in ('Ingrid Mulder', 'Emir Demirović', 'Irene Smith', 'Drs Name'):
        assert F._tudelft_bare_name(given) == given


def test_people_lines_skip_page_chrome_before_a_heading():
    """2023-2026 CGV people page: 'Sluit zoek' (close search) sits on the line before the 'Professor' heading."""
    html = '<div>Sluit zoek</div><h2>Professor</h2><p>Elmar Eisemann</p><p>Full Professor</p><h2>Faculty</h2><p>Rafael Bidarra</p><p>Associate Professor</p>'
    assert [e['name_listed'] for e in F.tudelft_people_lines(html)] == ['Elmar Eisemann', 'Rafael Bidarra']


def test_people_lines_read_lists_inside_an_unclosed_header():
    html = '<header><nav>Menu</nav><h2>Faculty</h2><p>Mathijs de Weerdt</p><p>Full Professor, Chair</p><p>Matthijs Spaan</p><p>Associate Professor</p>'
    assert [e['name_listed'] for e in F.tudelft_people_lines(html)] == ['Mathijs de Weerdt', 'Matthijs Spaan']
