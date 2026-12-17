"""Fixture tests for the TU Delft section People-page format (cut from real Wayback captures of 2021: wis.ewi.tudelft.nl/people, .../intelligent-systems/multimedia-computing/people,
.../software-technology/embedded-and-networked-systems/people; e-mail addresses replaced)."""
import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1] / 'tools' / 'listing_formats.py')
F = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(F)

WIS_2021 = '<div class="col-md-4"> <a href="/people/geert-jan.html"> <div class="blockquote-box blockquote-people animated fadeInLeft clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Geert-Jan Houben.jpg" alt="Feature-img" class="person-image"> </div> <h4> Geert-Jan Houben </h4> <p> Full Professor </p> <a class="pr-2" href="https://www.twitter.com/gjhouben" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/gjhouben/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/alessandro.html"> <div class="blockquote-box blockquote-people animated zoomIn clearfix"> <div class="square pull-left"> <img src="/assets/img/people/alessandro.jpg" alt="Feature-img" class="person-image"> </div> <h4> Alessandro Bozzon </h4> <p> (Affiliated) Full Professor </p> <a class="pr-2" href="https://www.twitter.com/aleboz" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/alessandrobozzon" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/marcus.html"> <div class="blockquote-box blockquote-people animated fadeInRight clearfix"> <div class="square pull-left"> <img src="/assets/img/people/marcus.specht.jpg" alt="Feature-img" class="person-image"> </div> <h4> Marcus Specht </h4> <p> (Affiliated) Full Professor @ CEL </p> </div> </div> </div> <div class="row row-margin-bottom"> <div class="col-md-4"> <a href="/people/Nava.html"> <div class="blockquote-box blockquote-people animated fadeInLeft clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Nava Tintarev.jpg" alt="Feature-img" class="person-image"> </div> <h4> Nava Tintarev </h4> <p> (Affiliated) Full Professor </p> <a class="pr-2" href="https://twitter.com/home" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/navatintarev/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/claudia.html"> <div class="blockquote-box blockquote-people animated zoomIn clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Claudia Hauff.jpg" alt="Feature-img" class="person-image"> </div> <h4> Claudia Hauff </h4> <p> Associate Professor </p> <a class="pr-2" href="https://twitter.com/CharlotteHase" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/claudia-hauff-b02347198" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> <a class="" href="https://github.com/chauff" target="_blank" title="GitHub"> <i class="fa fa-lg fa-github"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/asterios.html"> <div class="blockquote-box blockquote-people animated fadeInRight clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Asterios Katsifodimos.jpg" alt="Feature-img" class="person-image"> </div> <h4> Asterios Katsifodimos </h4> <p> Assistant Professor </p> <a class="pr-2" href="https://twitter.com/kasterios" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/asteriosk/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> <a class="" href="https://github.com/asteriosk" target="_blank" title="GitHub"> <i class="fa fa-lg fa-github"></i> </a> </div> </div> </div> <div class="row row-margin-bottom"> <div class="col-md-4"> <a href="/people/christoph.html"> <div class="blockquote-box blockquote-people animated fadeInLeft clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Christoph Lofi (WIS).jpg" alt="Feature-img" class="person-image"> </div> <h4> Christoph Lofi </h4> <p> Assistant Professor </p> <a class="pr-2" href="https://www.linkedin.com/in/christoph-lofi-298009145/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/jie.html"> <div class="blockquote-box blockquote-people animated zoomIn clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Jie Yang.jpg" alt="Feature-img" class="person-image"> </div> <h4> Jie Yang </h4> <p> Assistant Professor </p> <a class="pr-2" href="https://twitter.com/yangjiera" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/jiy/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> <a class="" href="https://github.com/yangjiera" target="_blank" title="GitHub"> <i class="fa fa-lg fa-github"></i> </a> </div> </div> <div class="col-md-4"> <a href="/people/ujwal.html"> <div class="blockquote-box blockquote-people animated fadeInRight clearfix"> <div class="square pull-left"> <img src="/assets/img/people/Ujwal Gadiraju.jpg" alt="Feature-img" class="person-image"> </div> <h4> Ujwal Gadiraju </h4> <p> Assistant Professor </p> <a class="pr-2" href="https://twitter.com/ujlaw" target="_blank" title="Twitter"> <i class="fa fa-lg fa-twitter"></i> </a> <a class="pr-2" href="https://www.linkedin.com/in/ujwalgadiraju/" target="_blank" title="LinkedIn"> <i class="fa fa-lg fa-linkedin"></i> </a> <a class="" href="https://github.com/ujwalgadiraju" target="_blank" title="GitHub"> <i class="fa fa-lg fa-github"></i> </a> </div> </div> </div> <div class="row row-margin-bottom"> '

MMC_2021 = '<a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/alan-hanjalic" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--213506\' style=\'background-position: 44% 33%;\'></div> <section class=\'card__content\'> <h3>Alan Hanjalic</h3> Professor </section> </a> </div> </div> </div> </div> <div class="xs-12 sm-6 lg-3"> </div> <div class="xs-12 sm-6 lg-3"> </div> <div class="xs-12 sm-6 lg-3"> </div> </div> </div> <div id="c225206" class="t3ce frame-type-header element-layout-pull pull-right noFloatCarousel "> <header> <h3 class=""> Faculty </h3> </header> </div> <div id="c213422" class="t3ce frame-type-div element-layout-pull pull-right noFloatCarousel frame-space-before--25 negative-top-margin "> <hr class="ce-div" /> </div> <div id="c213429" class="t3ce frame-type-gridelements_pi1 element-layout-pull pull-right noFloatCarousel "> <div class="row grid layout-1468313074"> <div class="xs-12 sm-6 lg-3"> <div id="c385167" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/pablo-cesar" target="_blank" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--385167\' style=\'background-position: 50% 50%;\'></div> <section class=\'card__content\'> <h3>Pablo Cesar</h3> Professor </section> </a> </div> </div> </div> <div id="c213513" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/elvin-isufi" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--213513\' style=\'background-position: 54% 35%;\'></div> <section class=\'card__content\'> <h3>Elvin Isufi</h3> Assistant Professor </section> </a> </div> </div> </div> </div> <div class="xs-12 sm-6 lg-3"> <div id="c704787" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/martha-larson" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--704787\' style=\'background-position: 49% 31%;\'></div> <section class=\'card__content\'> <h3>Martha Larson</h3> Professor </section> </a> </div> </div> </div> <div id="c472565" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/cynthia-liem" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--472565\' style=\'background-position: 50% 50%;\'></div> <section class=\'card__content\'> <h3>Cynthia Liem</h3> Assistant Professor </section> </a> </div> </div> </div> </div> <div class="xs-12 sm-6 lg-3"> <div id="c213508" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/odette-scharenborg" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--213508\' style=\'background-position: 50% 37%;\'></div> <section class=\'card__content\'> <h3>Odette Scharenborg</h3> Associate Professor </section> </a> </div> </div> </div> <div id="c213516" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/julian-urbano" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--213516\' style=\'background-position: 49% 38%;\'></div> <section class=\'card__content\'> <h3>Julián Urbano</h3> Assistant Professor </section> </a> </div> </div> </div> </div> <div class="xs-12 sm-6 lg-3"> <div id="c213512" class="t3ce frame-type-sitetud_card "> <div class="grid-row grid-row--horizontalHalfHeight"> <div class="sm-12"> <a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/multimedia-computing/people/huijuan-wang" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--213512\' style=\'background-position: 50% 50%;\'></div> <section class=\'card__content\'> <h3>Huijuan Wang</h3> Associate Professor </section> </a> </div> </div> </div> </div> </div> </div> <div id="c213415" class="t3ce frame-type-header element-layout-pull pull-right noFloatCarousel "> <header> <h3 class="">  <h2>Senior staff</h2> <section class="card__content"><h3>Siyuan Feng</h3> Postdoctoral researcher </section>'

ENS_2021 = '<ul class="flex-container wrap"> <li class="flex-item"> <img src="https://d1rkab7tlqy5f1.cloudfront.net/EWI/Over de faculteit/Afdelingen/Software Technology/Embedded Software/People/Georgios Iosifidis.jpg" style="" alt="" /> <h3>Georgios Iosifidis</h3> <section> <p><strong>assistant professor</strong></p> <p>Office: B36 20.___</p> <p><a href="mailto:person@tudelft.nl">person@tudelft.nl</a></p> <p><a href="https://www.futurenetworkstrinity.net/">personal website</a></p> </section> </li> <li class="flex-item"> <img src="https://d1rkab7tlqy5f1.cloudfront.net/EWI/Over de faculteit/Afdelingen/Software Technology/Embedded Software/People/Fernando Kuipers.jpg" style="" alt="" /> <h3>Fernando Kuipers</h3> <section> <p><strong>associate professor</strong></p> <p>Office: B36 20.___</p> <p><a href="mailto:person@tudelft.nl">person@tudelft.nl</a></p> <p><a href="https://fernandokuipers.nl/">personal website</a></p> </section> </li> <li class="flex-item"> <img src="https://d1rkab7tlqy5f1.cloudfront.net/EWI/Over de faculteit/Afdelingen/Software Technology/Embedded Software/People/Koen Langendoen.jpg" style="" alt="" /> <h3>Koen Langendoen</h3> <section> <p><strong>full professor and group chair</strong></p> <p>Office: B36 20.___</p> <p><a href="mailto:person@tudelft.nl">person@tudelft.nl</a></p> <p><a href="https://www.st.ewi.tudelft.nl/koen/">personal website</a></p> </section> </li> <li class="flex-item"> <img src="https://d1rkab7tlqy5f1.cloudfront.net/EWI/Over de faculteit/Afdelingen/Software Technology/Embedded Software/People/Przemyslaw Pawelczak.jpg" style="" alt="" /> <h3>Przemysław Pawełczak</h3> <section> <p><strong>assistant professor</strong></p> <p>Office: B36 20.___</p> <p><a href="mailto:person@tudelft.nl">person@tudelft.nl</a></p> <p><a href="https://www.st.ewi.tudelft.nl/pawelczak/">personal website</a></p> </section> </li> </ul>'


def _rows(html):
    return [(e['name_listed'], e['titles'][0]) for e in F.tudelft_people_lines(html)]


def test_wis_2021_cards_keep_professors_only():
    rows = _rows(WIS_2021)
    assert rows[0] == ('Geert-Jan Houben', 'Full Professor')
    assert ('Alessandro Bozzon', '(Affiliated) Full Professor') in rows
    assert all('Professor' in t for _, t in rows)


def test_mmc_2021_cards_skip_postdoc():
    rows = _rows(MMC_2021)
    assert rows[0] == ('Alan Hanjalic', 'Professor')
    assert 'Siyuan Feng' not in [n for n, _ in rows]


def test_ens_2021_list_keeps_rank_not_contact_lines():
    rows = _rows(ENS_2021)
    assert rows[0] == ('Georgios Iosifidis', 'assistant professor')
    assert ('Fernando Kuipers', 'associate professor') in rows
    es = F.tudelft_people_lines(ENS_2021)
    assert all('@' not in str(e) and 'Office' not in str(e) for e in es)
    assert es[0]['quote_parts'] == ['Georgios Iosifidis', 'assistant professor']


ALG_2017 = '<h3>Faculty</h3><ul><li><a href="witteveen/" title="Opens internal link in current window" class="internal-link"><strong>Cees Witteveen</strong></a>, full professor, chair</li><li><span><a href="tonino/" title="Opens internal link in current window" class="internal-link"><strong>Hans Tonino</strong></a></span><span>, associate professor</span></li><li><a href="weerdt/" title="Opens internal link in current window" class="internal-link"><strong>Mathijs de Weerdt</strong></a>, associate professor</li><li><a href="spaan/" title="Opens internal link in current window" class="internal-link"><strong>Matthijs Spaan</strong></a>, associate professor</li><li><a href="http://homepages.cwi.nl/~bosman/" title="Opens external link in new window" target="_top" class="external-link-new-window"><strong>Peter Bosman</strong></a>, guest lecturer (CWI)</li></ul><h3>Postdocs</h3><ul><li>Germán Morales-España</li></ul><h3>Guests</h3><ul><li>Leon Planken</li><li>Tuomas Välimäki</li></ul></ul>'


def test_alg_staff_list_2017_keeps_faculty_titles_only():
    es = F.tudelft_alg_staff_list(ALG_2017)
    assert [(e['name_listed'], e['titles'][0]) for e in es] == [
        ('Cees Witteveen', 'full professor, chair'), ('Hans Tonino', 'associate professor'), ('Mathijs de Weerdt', 'associate professor'),
        ('Matthijs Spaan', 'associate professor'), ('Peter Bosman', 'guest lecturer (CWI)')]
    assert es[0]['quote_parts'] == ['Cees Witteveen, full professor, chair']


CYBER_CARDS = '<h1>People</h1><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/cybersecurity/people/george-smaragdakis" class="card card--blue card--colored card--horizontalHalfHeight"> <div class="card__contentWrapper"> <section class=\'card__content\'> <h3>George Smaragdakis</h3> </section> </div> </a><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/cybersecurity/people/harm-griffioen" class="card card--blue card--colored card--horizontalHalfHeight"> <div class="card__contentWrapper"> <section class=\'card__content\'> <h3>Harm Griffioen</h3> </section> </div> </a><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/cybersecurity/people/alexios-voulimeneas" class="card card--blue card--colored card--horizontalHalfHeight"> <div class="card__contentWrapper"> <section class=\'card__content\'> <h3>Alexios Voulimeneas</h3> </section> </div> </a><a href="https://www.tudelft.nl/ewi/over-de-faculteit/afdelingen/intelligent-systems/people/profdrir-rl-inald-lagendijk/" class="card card--blue card--colored card--horizontalHalfHeight"> <div class="card__contentWrapper"> <section class=\'card__content\'> <h3>Inald Lagendijk</h3> </section> </div> </a>'

II_CARDS = '<h1>Current Group Members</h1><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/interactive-intelligence/people/current-group-members/catholijn-m-jonker/" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--220531\' style=\'background-position: 50% 50%;\'></div> <section class=\'card__content\'> <h3>Catholijn M. Jonker</h3> </section> </a><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/interactive-intelligence/people/current-group-members/myrthe-tielman/" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--223544\' style=\'background-position: 48% 44%;\'></div> <section class=\'card__content\'> <h3>Myrthe Tielman</h3> </section> </a><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/interactive-intelligence/people/current-group-members/mark-a-neerincx/" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--220529\' style=\'background-position: 50% 50%;\'></div> <section class=\'card__content\'> <h3>Mark A. Neerincx</h3> </section> </a><a href="/ewi/over-de-faculteit/afdelingen/intelligent-systems/interactive-intelligence/people/current-group-members/catharine-oertel/" class="card card--blue card--colored card--horizontalHalfHeight"> <div class=\'card__img card__img--467173\' style=\'background-position: 40% 35%;\'></div> <section class=\'card__content\'> <h3>Catharine Oertel</h3> </section> </a>'

WIS_TABLE_2016 = '<h2>People @ Web Information Systems</h2><table><tr><td><a href="http://www.wis.ewi.tudelft.nl/houben/" title="Geert-Jan Houben"><img src="" height="150px" alt="" /></a></td><td><a href="http://www.wis.ewi.tudelft.nl/hidders/" title="Jan Hidders"><img src="" height="150px" alt="" /></a></td><td><a href="http://www.wis.ewi.tudelft.nl/hauff/" title="Claudia Hauff"><img src="" height="150px" alt="" /></a></td><td><a href="http://www.wis.ewi.tudelft.nl/bozzon/" title="Alessandro Bozzon"><img src="" height="150px" alt="" /></a></td></tr></table>'


def _names(h):
    return [(e['name_listed'], e['titles'], e['division']) for e in F.tudelft_people_any(h)]


def test_cyber_cards_names_only_no_titles():
    rows = _names(CYBER_CARDS)
    assert len(rows) == 4 and all(r[1] == [] and r[2] == 'People' for r in rows)
    assert rows[0][0]


def test_ii_cards_names_only_division_is_page_heading():
    rows = _names(II_CARDS)
    assert len(rows) == 4 and rows[0][2] == 'Current Group Members'


def test_wis_picture_table_names_from_cell_titles():
    rows = _names(WIS_TABLE_2016)
    assert [r[0] for r in rows][:2] == ['Geert-Jan Houben', 'Jan Hidders'] and rows[0][2] == 'People @ Web Information Systems'


def test_names_only_skips_lab_cards_and_rank_pages_keep_ranks():
    assert F.tudelft_names_only('<h1>People</h1><a class="card" href="x"><h3>The Delft Bioinformatics Lab</h3></a>') == []


GRAPHICS_2017 = (
    '<html><body><nav>Home</nav><h1>People</h1><p>Professor</p><p>Elmar Eisemann</p><p>Faculty</p><p>Rafael Bidarra</p><p>Klaus Hildebrandt</p>'
    '<p>Anna Vilanova</p><p>Post Docs</p><p>Bert Buchholz</p><p>PhD Candidates</p><p>Niels de Hoon</p><p>MSc students</p><p>Rick Baksteen</p></body></html>'
)


def test_graphics_people_keeps_professor_and_faculty_blocks_only():
    from tools.listing_formats import tudelft_graphics_people

    rows = tudelft_graphics_people(GRAPHICS_2017)
    assert [r['name_listed'] for r in rows] == ['Elmar Eisemann', 'Rafael Bidarra', 'Klaus Hildebrandt', 'Anna Vilanova']
    assert {r['division'] for r in rows} == {'Professor', 'Faculty'}


SERG_2025 = ('<h1>People </h1><h3 id="faculty">Faculty</h3><div class="card-deck"><div class="card"><div class="card-body"><div class="card-title"><a href="https://x.example/">Carolin Brandt</a></div>'
             '<p class="card-text">Human- and Developer-centered Software Engineering</p></div></div><div class="card"><div class="card-body"><div class="card-title">Andy Zaidman</div>'
             '<p class="card-text">Software Testing, Software Evolution. Head of</p><p>Department of Software Technology</p></div></div></div><p><!-- deck --></p>'
             '<div class="card-deck"><div class="card"><div class="card-body"><div class="card-title">Burcu Kulahcioglu Ozkan</div><p class="card-text">Software Testing</p></div></div></div>'
             '<h3>Part Time Faculty</h3><div class="card"><div class="card-title">Luís Cruz</div><p class="card-text">Green SE, AI Engineering</p></div>'
             '<h3>Postdocs</h3><div class="card"><div class="card-title">Xutong Liu</div><p class="card-text">Software testing</p></div>'
             '<h3>Alumni</h3><div class="card"><div class="card-title">Fabio Palomba</div><p class="card-text">Associate professor</p></div>')


def test_serg_blocks_keep_faculty_blocks_only():
    rows = F.tudelft_people_blocks(SERG_2025)
    names = [(e['name_listed'], e['division']) for e in rows]
    assert names == [('Carolin Brandt', 'Faculty'), ('Andy Zaidman', 'Faculty'), ('Burcu Kulahcioglu Ozkan', 'Faculty'), ('Luís Cruz', 'Part Time Faculty')]
    assert all(e['titles'] == [] for e in rows)   # no rank printed: membership evidence, rank 'other'


def test_blocks_rank_heading_and_printed_rank():
    html = '<h3>Associate professors</h3><p>Jérémie Decouchant</p><p>Resilient systems</p><h3>Faculty</h3><p>Stefanie Roos</p><p>Assistant Professor</p>'
    rows = [(e['name_listed'], e['titles']) for e in F.tudelft_people_blocks(html)]
    assert rows == [('Jérémie Decouchant', ['Associate professors']), ('Stefanie Roos', ['Assistant Professor'])]


def test_union_keeps_both_readers_once():
    html = ('<h3>Associate Professors</h3><p>Marco Zuniga</p><p>IoT</p><h3>Faculty</h3><p>Koen Langendoen</p><p>full professor and group chair</p>'
            '<p>Marco Zuniga</p><p>associate professor</p>')
    rows = [(e['name_listed'], e['titles']) for e in F.tudelft_people_union(html)]
    assert ('Koen Langendoen', ['full professor and group chair']) in rows
    assert sum(n == 'Marco Zuniga' for n, _ in rows) == 1


CVLAB_2022 = ('<h1>People</h1><h3>Faculty</h3><a class="card card--blue" href="/x/jan"><section class="card__content"><h3>Jan van Gemert</h3> Heads the Computer Vision Lab</section></a>'
              '<a class="card card--blue" href="/x/hayley"><section class="card__content"><h3>Hayley Hung</h3></section></a>'
              '<h3>Senior research staff</h3><a class="card"><section class="card__content"><h3>Hamdi Dibeklioglu</h3></section></a>'
              '<h3>Junior research staff</h3><a class="card"><section class="card__content"><h3>Hesam Araghi</h3></section></a>')


def test_card_h3_names_are_people_not_headings_and_junior_staff_is_dropped():
    rows = [(e['name_listed'], e['division']) for e in F.tudelft_people_blocks(CVLAB_2022)]
    assert rows == [('Jan van Gemert', 'Faculty'), ('Hayley Hung', 'Faculty'), ('Hamdi Dibeklioglu', 'Senior research staff')]


def test_page_chrome_close_search_is_not_a_name():
    html = '<p>Close search</p><p>Professor</p><p>Alan Hanjalic</p><p>Professor</p>'
    assert [e['name_listed'] for e in F.tudelft_people_lines(html)] == ['Alan Hanjalic']


ES_2016 = ('<h2>Full professors</h2><p>prof.dr. Koen Langendoen</p><p>HB 09.310</p><p>Room:</p><p>+31 15 278 7666</p><p>Telephone:</p><p>person@tudelft.nl</p><p>E-mail:</p><p>Personal home page</p><p>Publications</p>'
           '<p>prof.dr.ir. Ignas Niemegeers (retired)</p><p>HB 09.140</p><p>Publications</p><h2>Assistant Professors</h2><p>Marco Zuniga, PhD.</p><p>HB 09.300</p><p>Publications</p>'
           '<h2>Postdocs</h2><p>dr. Jeroen Keiren (1 day/week)</p><p>HB 09.300</p>')


def test_es_room_lines_keep_faculty_headings_only_and_no_contact():
    rows = F.tudelft_room_lines(ES_2016)
    assert [(e['name_listed'], e['titles']) for e in rows] == [('Koen Langendoen', ['Full professors']), ('Ignas Niemegeers', ['Full professors']), ('Marco Zuniga', ['Assistant Professors'])]
    assert all('@' not in str(e) and 'HB 09' not in str(e) for e in rows)


SWERL_2018 = ('<h2>People</h2><h3>Faculty</h3><ul><li>prof. dr. Arie van Deursen</li><li>dr. Mauricio Aniche</li><li>dr. ir. Felienne Hermans</li><li>prof. dr. ir. Rini van Solingen</li>'
              '<li>(0.2 fte)</li></ul><h3>Postdocs</h3><ul><li>dr. Xavier Devroey</li></ul><h3>Former Group Members</h3><ul><li>prof. dr. Eelco Visser</li></ul>')


def test_swerl_faculty_titled_lines_stop_at_next_heading_and_skip_fte():
    rows = F.tudelft_faculty_titled_lines(SWERL_2018)
    assert [e['name_listed'] for e in rows] == ['Arie van Deursen', 'Mauricio Aniche', 'Felienne Hermans', 'Rini van Solingen']
    assert rows[0]['quote_parts'] == ['prof. dr. Arie van Deursen']
