"""Typed numeric affiliation suffixes never change general name matching."""
import copy

import pytest

from pihier import student_authorship_reviews as R
from test_student_authorship_reviews import check, indexed_fixture


def attached_fixture(contact='Correspondence: Jane Student (js123@cam.ac.uk)'):
    m, p, pi, d, text = indexed_fixture()
    text = text.replace('Jane Student 1, Example PI 2', 'Jane Student1, Example PI2')
    text = text.replace('*Correspondence: Jane Student js123@cam.ac.uk Example PI pi@example.org', contact)
    pdf = d['proof']['pdf']
    pdf.update(byline_quote='Jane Student1, Example PI2', author_binding_quote=contact,
               correspondence_quote=contact)
    for a in d['proof']['authors']:
        a.update(marker_quote=a['printed'] + a['affiliation_markers'][0],
                 source_quote=a['printed'] + a['affiliation_markers'][0])
    return m, p, pi, d, text


@pytest.mark.parametrize('contact', [
    'Correspondence: Jane Student (js123@cam.ac.uk)',
    'Corresponding author: Jane Student; Email: js123@cam.ac.uk',
])
def test_complete_attached_numeric_author_mapping_and_personal_contact(contact):
    m, p, pi, d, text = attached_fixture(contact)
    assert check(d, m, p, pi, pdf_text=text) is None
    assert not R.has_name('Jane Student1', 'Jane Student')
    assert not R.starts_name('Jane Student1', 'Jane Student')


@pytest.mark.parametrize('original', [
    'Jane Student1,2', 'Jane Student12', 'Jane Student1,2x',
    'Jane Student1,-2', 'Jane Student1,+2', 'Jane Student1abc',
    'Jane Student1-2', 'Jane Student1\'s', 'OtherJane Student1',
    'Jane Student1 and Jane Student1', 'Jane Student0',
])
def test_attached_suffix_cannot_clip_or_invent_original_markers(original):
    a = dict(printed='Jane Student', marker_quote='Jane Student1', affiliation_markers=['1'])
    assert not R.indexed_marker_name(a, original)


def test_complete_multiple_markers_and_footnote_replay():
    a = dict(printed='Jane Student', marker_quote='Jane Student1,2*',
             affiliation_markers=['1', '2'])
    assert R.indexed_marker_name(a, 'Jane Student1,2*, Example PI2\nAbstract')
    assert not R.indexed_marker_name(a, 'Abstract\nJane Student1,2*')
    a['affiliation_markers'] = ['2', '1']
    assert not R.indexed_marker_name(a, 'Jane Student1,2*')


def test_contact_name_beside_numbered_body_section_is_not_another_byline():
    # Real multi-column extraction can put a section number after a repeated
    # correspondence name. Only the complete publication author header counts.
    a = dict(printed='Jane Student', marker_quote='Jane Student1*',
             affiliation_markers=['1'])
    original = ('Jane Student1*, Example PI2\n1 University of Cambridge\n'
                '*Correspondence: Jane Student 1. Introduction\njs123@cam.ac.uk')
    assert R.indexed_marker_name(a, original)


@pytest.mark.parametrize('mutation', [
    lambda d: d['proof']['authors'][0].update(affiliation_markers=['2']),
    lambda d: d['proof']['authors'][0].update(marker_quote='Jane Student12'),
    lambda d: d['proof']['authors'][0].update(affiliations=['Other University']),
    lambda d: d['proof']['authors'][0].update(source_quote='Jane Student1 Other University'),
    lambda d: d['proof']['authors'][0].update(printed='Jane Studen'),
    lambda d: d['proof']['affiliation_blocks'].pop(),
    lambda d: d['proof']['pdf'].update(mapping='named_author_address'),
    lambda d: d['proof']['pdf'].update(byline_quote='Example PI2, Jane Student1'),
    lambda d: d['proof']['pdf'].update(author_index=1),
])
def test_attached_marker_keeps_full_author_affiliation_and_slot_guards(mutation):
    m, p, pi, d, text = attached_fixture()
    mutation(d)
    assert check(d, m, p, pi, pdf_text=text) is not None


@pytest.mark.parametrize('contact', [
    'Corresponding authors: Jane Student; Email: js123@cam.ac.uk',
    'CoCorresponding author: Jane Student; Email: js123@cam.ac.uk',
    'Corresponding author: Jane Student; Email: other@cam.ac.uk',
    'Corresponding author: Example PI; Email: js123@cam.ac.uk',
    'Corresponding author: Jane Student Example PI; Email: js123@cam.ac.uk',
    'Corresponding author: Jane Student; Email: js123@cam.ac.uk other@example.org',
    'Corresponding author: Jane Student; Email: js123@cam.ac.uk; Example PI pi@example.org',
    'Corresponding author: Jane Student; Phone: js123@cam.ac.uk',
    'Corresponding author: Jane Student1; Email: js123@cam.ac.uk',
])
def test_new_contact_label_is_only_one_complete_named_author_email_clause(contact):
    m, p, pi, d, text = attached_fixture(contact)
    assert check(d, m, p, pi, pdf_text=text) is not None


def test_contact_block_cannot_be_clipped_or_unbounded():
    contact = 'Corresponding author: Jane Student; Email: js123@cam.ac.uk'
    m, p, pi, d, text = attached_fixture(contact)
    clipped = copy.deepcopy(d)
    clipped['proof']['pdf']['correspondence_quote'] = 'Jane Student; Email: js123@cam.ac.uk'
    assert check(clipped, m, p, pi, pdf_text=text) == 'different_complete_correspondence_block'
    assert check(d, m, p, pi, pdf_text=text.replace('Specialty section:', 'Unlabelled')) is not None


def test_contact_email_cannot_be_borrowed_from_following_body_or_reference():
    contact = 'Corresponding author: Jane Student; Email: missing@example.org'
    m, p, pi, d, text = attached_fixture(contact)
    text += '\nReferences\nJane Student js123@cam.ac.uk'
    assert check(d, m, p, pi, pdf_text=text) is not None


def test_literal_real_headers_replay_complete_marker_sequences():
    header = ('Raghul Parthipan1,2 , Hannah M. Christensen3 , '
              'J. Scott Hosking2,4 , and Damon J. Wischik1\nAbstract')
    for name, marks in [('Raghul Parthipan', ['1', '2']),
                        ('Hannah M. Christensen', ['3']),
                        ('J. Scott Hosking', ['2', '4']),
                        ('Damon J. Wischik', ['1'])]:
        assert R.indexed_marker_name(dict(printed=name, marker_quote=name + ','.join(marks),
                                          affiliation_markers=marks), header)
    header = ('Omer Nivron1, Damon J. Wischik1, Mathieu Vrac2, '
              'Emily Shuckburgh1 and Alex T. Archibald3\nAbstract')
    for name, marker in [('Omer Nivron', '1'), ('Damon J. Wischik', '1'),
                         ('Mathieu Vrac', '2'), ('Emily Shuckburgh', '1'),
                         ('Alex T. Archibald', '3')]:
        assert R.indexed_marker_name(dict(printed=name, marker_quote=name + marker,
                                          affiliation_markers=[marker]), header)
