import importlib.util
import re
from pathlib import Path

_TOOLS = Path(__file__).resolve().parents[1] / 'tools'
_spec = importlib.util.spec_from_file_location('listing_formats_imperial_test', _TOOLS / 'listing_formats.py')
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

CONTACT = '<p class="contact"><a class="email" href="mailto:person@imperial.ac.uk">Send email</a><span class="tel">+44 (0)20 0000 0000</span></p>'

# Excerpts of stored Wayback captures of www.imperial.ac.uk/computing/people/academic-staff/ (2019-06-07, 2025-06-21); e-mail and telephone replaced.
LIST_2019 = '''<div class="page-heading"><h6>Staff are displayed alphabetically by last name.</h6></div>
<h2 class="sr-only">All Academics</h2>
      <ul class="people list">
<li>
<h3 class="sr-only">Dr Dalal Alrajeh</h3>
<div class="person-wrapper"><img src="/ImageCropToolT4/imageTool/uploaded-images/x.jpg" alt="Dr Dalal Alrajeh" class="thumbnail"></div>
<div class="name-wrapper">
<h4>Personal details</h4>
<a class="name-link" target="_blank" href="https://www.doc.ic.ac.uk/~da04/"><span class="person-name">Dr Dalal Alrajeh</span></a>
<span class="job-title">Lecturer</span>
CONTACT
</div>
<div class="dept-wrapper"><h4>Research interests</h4><p><span>Formal methods, software engineering.</span></p></div>
<div class="address-wrapper"><h4>Location</h4><p>557, Huxley Building</p></div>
</li>
<li>
<h3 class="sr-only">Prof. Pantelis J Beaghton</h3>
<div class="name-wrapper">
<h4>Personal details</h4>
<a class="name-link" target="_blank" href="http://www.imperial.ac.uk/people/p.beaghton"><span class="person-name">Prof. Pantelis J Beaghton</span></a>
<span class="job-title">Professor of Practice</span>
CONTACT
</div>
</li>
</ul>
'''.replace('CONTACT', CONTACT)

LIST_2025 = '''<h2 class="sr-only">All Academics</h2>
      <ul class="people list wysiwyg">
<li>
<h3 class="sr-only">Dr Wenjia Bai</h3>
<div class="name-wrapper">
<h4>Personal details</h4>
<a class="name-link" target="_blank" href="https://www.doc.ic.ac.uk/~wbai/"><span class="person-name">Dr Wenjia Bai</span></a>
<span class="job-title">Senior Lecturer in Artificial Intelligence in Medicine</span>
CONTACT
</div>
<div class="address-wrapper"><h4>Location</h4><p>Huxley Building</p></div>
</li>
</ul>
'''.replace('CONTACT', CONTACT)


def test_2019_list_keeps_name_title_and_page_link_and_drops_contacts():
    fmt, rows = F.parse(LIST_2019, 'imperial_computing_people_list')
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Dalal Alrajeh', ['Lecturer']), ('Pantelis J Beaghton', ['Professor of Practice'])]
    assert rows[0]['homepage'] == 'https://www.doc.ic.ac.uk/~da04/'
    assert rows[1]['quote_parts'] == ['Prof. Pantelis J Beaghton', 'Professor of Practice']
    assert 'mailto' not in str(rows) and '0000' not in str(rows) and 'Huxley' not in str(rows)


def test_2025_list_reads_the_same_markup_and_the_long_title_whole():
    rows = F.parse(LIST_2025, 'imperial_computing_people_list')[1]
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Wenjia Bai', ['Senior Lecturer in Artificial Intelligence in Medicine'])]
    assert not F.is_paged(LIST_2019) and not F.is_paged(LIST_2025)


def test_detector_matches_and_other_markup_yields_nothing():
    assert F.FORMATS['imperial_computing_people_list'][1].search(LIST_2025)
    assert F.parse(re.sub('people list', 'other', LIST_2019), 'imperial_computing_people_list')[1] == []


# Excerpt of the stored capture of www.imperial.ac.uk/computing/people/photos/academic/ (2017-06-05); e-mail and telephone replaced.
PHOTOS_2017 = '''<h2 class="sr-only">Academic Staff</h2>
            <div class="panel-group" data-group-type="tabs">
              <div class="item">
                <h3 class="fake-h4 item-header">Professors</h3>
                <div class='item-content'><div class="fill">
<table style="width: 100%;"><caption>Professors in the Department</caption>
<thead><tr><th id="A0">Image</th><th id="A1">Name</th><th id="A2">Contact details</th><th id="A3">Role</th></tr></thead>
<tbody>
<tr>
<td><a href="http://www.doc.ic.ac.uk/~ajd/"> <img alt="Image of  Prof Andrew Davison" class="thumb" src="/x.jpg"/></a></td>
<td><a href="http://www.doc.ic.ac.uk/~ajd/"><strong>Prof Andrew Davison</strong></a></td>
<td><a href="mailto:person@imperial.ac.uk" target="_blank">person@imperial.ac.uk</a><br/>William Penney 303 3rd Floor<br/>+44 (0)20 0000 0000</td>
<td>Head of the <a href="http://wp.doc.ic.ac.uk/robotvision">Robot Vision Research Group</a></td>
</tr>
</tbody></table></div></div>
              </div>
              <div class="item">
                <h3 class="fake-h4 item-header">Senior Lecturers</h3>
                <div class='item-content'><div class="fill">
<table style="width: 100%;"><caption>Senior lecturers in the Department</caption>
<tbody>
<tr><td><a href="http://www.doc.ic.ac.uk/~da04/"><img alt="Image of Dr Dalal Alrajeh" src="/y.jpg"/></a></td>
<td><a href="http://www.doc.ic.ac.uk/~da04/"><strong>Dr Dalal Alrajeh</strong></a></td><td>person@imperial.ac.uk</td><td></td></tr>
</tbody></table></div></div>
              </div>
            </div>
'''


def test_2017_photo_tabs_take_the_tab_heading_as_title():
    fmt, rows = F.parse(PHOTOS_2017, 'imperial_computing_photos_tabs')
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Andrew Davison', ['Professors']), ('Dalal Alrajeh', ['Senior Lecturers'])]
    assert rows[0]['homepage'] == 'http://www.doc.ic.ac.uk/~ajd/'
    assert rows[0]['quote_parts'] == ['Prof Andrew Davison', 'Professors']
    assert 'Penney' not in str(rows) and '0000' not in str(rows) and 'Robot Vision' not in str(rows)
    assert not F.is_paged(PHOTOS_2017)


def test_one_slot_format_reads_both_eras():
    assert F.FORMATS['imperial_computing_any'][1].search(PHOTOS_2017) and F.FORMATS['imperial_computing_any'][1].search(LIST_2025)
    assert [r['name_listed'] for r in F.parse(PHOTOS_2017, 'imperial_computing_any')[1]] == ['Andrew Davison', 'Dalal Alrajeh']
    assert [r['name_listed'] for r in F.parse(LIST_2019, 'imperial_computing_any')[1]] == ['Dalal Alrajeh', 'Pantelis J Beaghton']


def test_plural_headings_rank_with_the_charter_rank_words():
    _rows = importlib.util.spec_from_file_location('listing_rows_imperial_test', _TOOLS / 'listing_rows.py')
    L = importlib.util.module_from_spec(_rows)
    _rows.loader.exec_module(L)
    rw = {'ladder': r'\b(?:professors?|associate professor|assistant professor|senior lecturers?|lecturers?|readers?)\b'}
    assert [L.rank_of([t], rw) for t in ('Professors', 'Readers', 'Senior Lecturers', 'Lecturers')] == ['ladder'] * 4
    assert L.rank_of(['Emeritus Professors'], rw) == 'emeritus' and L.rank_of(['Fellows'], rw) == 'other'
