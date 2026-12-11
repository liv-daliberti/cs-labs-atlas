"""TU Wien institute team page (TYPO3 'wp' template) format fixtures. Each fixture is cut from the real live page of 2026-12-10 (headers and their title lines,
copied verbatim; no contact lines): www.tuwien.at/en/etit/mpei/team, etit/bme/team, etit/photonik/team and mg/asc/asc-staff."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

MPEI = '<h2>Head of Institute</h2> <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof. Dipl.-Ing. Dr.sc.techn.</span><span class="wpName"><strong>Georg Schitter</strong></span><span class="wpPostTitle">Dipl.NDS ETHZ</span></h3> <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof. Dipl.-Ing. Dr.sc.techn.</span><span class="wpName"><strong>Georg Schitter</strong></span><span class="wpPostTitle">Dipl.NDS ETHZ</span></h3> <h2>Secretary</h2> <h3 class="wpTissPersonNameHeader"><span class="wpName"><strong>Monika Reisner</strong></span></h3> <p><em>Secretariat</em>, Services of the Institute </p> <h2>Professors</h2> <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof. Dr.sc.</span><span class="wpName"><strong>Spasoje Miric</strong></span><span class="wpPostTitle">PhD</span></h3> <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Em.O.Univ.Prof. Projektass. Dipl.-Ing. Dr.</span><span class="wpName"><strong>Manfred Schrödl</strong></span></h3> <h3 class="wpTissPersonNameHeader"><span class="wpName"><strong>Tamara Reisner</strong></span></h3> <p><em>Project Employee</em>, Research Unit of Mechatronic Systems </p>'

BME = '<h2>Head of Institute</h2> <h2 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_452516_35606"><a href="/en/etit/bme/team/guenther-michael-zeck">Günther Michael Zeck</a></h2> <p>Univ.Prof. Dipl.-Phys. Univ. Dr.rer.nat.</p> <h2>Professors</h2> <h2 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_452780_35627"><a href="/en/etit/bme/team/eugenijus-kaniusas">Eugenijus Kaniusas</a></h2> <p>Univ.Prof. Dipl.-Ing. Dr.techn.</p> <h2>Post-Docs</h2> <h2 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_452867_35645"><a href="/en/etit/bme/team/andrea-corna">Andrea Corna</a></h2> <p>Univ.Ass. Dr.rer.nat.</p>'

PHOTONIK = '<h2>Univ. Prof.</h2> <h2 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof.</span><span class="wpName"><strong>Andrius Baltuska</strong></span><span class="wpPostTitle">PhD</span></h2> <h2 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.-Prof. i.R. Univ.Prof. Mag.rer.nat. Dr.rer.nat.</span><span class="wpName"><strong>Karl Unterrainer</strong></span></h2> <h2>Assistant Prof./Senior Scientist</h2> <h2 class="wpTissPersonNameHeader"><span class="wpTitle">Assistant Prof.</span><span class="wpName"><strong>Paolo Antonio Carpeggiani</strong></span><span class="wpPostTitle">PhD</span></h2> <h2>Scientific Staff</h2> <h2 class="wpTissPersonNameHeader"><span class="wpTitle">Projektass. Dipl.-Ing.in Dr.in techn.</span><span class="wpName"><strong>Claudia Gollner</strong></span></h2> <h2>Former Univ.Prof./Univ.Doz./Privatdoz.</h2> <h2 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof. Dipl.-Ing. Dr.techn.</span><span class="wpName"><strong>Ferenc Krausz</strong></span></h2>'

ASC = '<h2>Faculty Members</h2> <h3 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_638783_67934"><a href="/en/mg/asc/mana">Prof. Anton ARNOLD</a></h3> <p>Professor of Mathematical Analysis</p> <h3 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_638783_67937"><a href="/en/mg/asc/numodes">Prof. (retired) Winfried AUZINGER</a></h3> <p>Associate Professor of Numerics of Evolution Equations</p> <h3 class="wpContentElementTeaserHeader" id="wpContentElementTeaserHeader_638783_118475"><a href="/en/mg/asc/neuro">Prof. (pensioniert) Frank RATTAY</a></h3> <p>Associate Professor für Computational Neuroscience</p>'



def _by(rows):
    return {r['name_listed']: r for r in rows}


def test_mpei_tiss_headers_keep_faculty_once_and_drop_emeritus_and_staff():
    rows = F.tuwien_wp_team(MPEI)
    assert [r['name_listed'] for r in rows] == ['Georg Schitter', 'Spasoje Miric']
    assert rows[0]['titles'] == ['Univ.Prof. Dipl.-Ing. Dr.sc.techn.'] and rows[0]['division'] == 'Head of Institute'
    assert F.parse(MPEI)[0] == 'tuwien_wp_team'


def test_bme_teaser_headers_take_the_title_from_the_next_paragraph():
    rows = _by(F.tuwien_wp_team(BME))
    assert set(rows) == {'Günther Michael Zeck', 'Eugenijus Kaniusas'}
    assert rows['Eugenijus Kaniusas']['titles'] == ['Univ.Prof. Dipl.-Ing. Dr.techn.']
    assert rows['Eugenijus Kaniusas']['profile'] == '/en/etit/bme/team/eugenijus-kaniusas'


def test_photonik_drops_emeritus_former_assistants_and_staff():
    rows = _by(F.tuwien_wp_team(PHOTONIK))
    assert set(rows) == {'Andrius Baltuska', 'Paolo Antonio Carpeggiani'}


def test_asc_role_line_is_the_title_and_retired_professors_are_dropped():
    rows = _by(F.tuwien_wp_team(ASC))
    assert list(rows) == ['Anton ARNOLD']
    assert rows['Anton ARNOLD']['titles'] == ['Professor of Mathematical Analysis']
