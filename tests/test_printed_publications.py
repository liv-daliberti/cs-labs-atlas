"""Printed publisher statements and physical markers cannot borrow another author."""
import copy
import hashlib

import pymupdf
import pytest

from pihier import primary_publications as R
from test_primary_publications import case, source


@pytest.fixture
def printed(tmp_path):
    ctx, _, original = case(tmp_path)
    ctx.pid0 = {'Ada Lovelace': dict(pi='Ada Lovelace', names=['Ada Lovelace'])}
    header = 'Published in Test Journal (08/2020)'
    doc = pymupdf.open()
    page = doc.new_page()
    for xy, text in [((72, 40), header), ((72, 80), 'A precise paper'),
                     ((72, 120), 'Ada Lovelace 1'), ((250, 120), 'Grace Hopper 2'),
                     ((72, 145), '1 Wuhan University'), ((250, 145), '2 Oxford University'),
                     ((72, 200), 'https: // openreview. net/ forum? id= qwerty123')]:
        page.insert_text(xy, text, fontsize=11)
    path = tmp_path / 'printed.pdf'
    doc.save(path)
    doc.close()
    raw = path.read_bytes()
    pdf = dict(url='https://publisher.example/printed.pdf', source_file=str(path),
               sha256=hashlib.sha256(raw).hexdigest(), format='pdf')
    faculty = source(tmp_path, 'faculty.html', 'Ada Lovelace Professor at Wuhan University')
    block = 'Ada Lovelace 1 Grace Hopper 2 1 Wuhan University 2 Oxford University'
    d = copy.deepcopy(original)
    d.update(id='printed-journal', pi='Ada Lovelace')
    d['publication'] = dict(title='A precise paper', title_quote='A precise paper', year=2020, date='2020-08',
        publication_date_basis='printed_journal_publication_statement', publication_quote=header,
        type='article', kind_quote=header, venue='Test Journal', venue_quote=header, doi=None,
        publisher_url_identifier='https://openreview.net/forum?id=qwerty123',
        identifier_quote='https: // openreview. net/ forum? id= qwerty123',
        byline=['Ada Lovelace', 'Grace Hopper'], byline_quote=block, complete_credited_byline=True, source=pdf)
    d['ownership'] = dict(name='Ada Lovelace', basis='literal_faculty_and_primary_authorship',
                          source=faculty, quote='Ada Lovelace Professor at Wuhan University')
    d['school_authorship'] = dict(name='Ada Lovelace', affiliation='Wuhan University', source=pdf, quote=block,
        assignment='printed_affiliation_marker', marker_review=dict(page=0, marker='1', name_bbox=[70, 107, 160, 124],
        affiliation_bbox=[70, 132, 210, 150], name_quote='Ada Lovelace 1', affiliation_quote='1 Wuhan University'))
    return ctx, d, path


def test_printed_month_and_own_author_marker_keep_a_real_url_identifier(printed):
    ctx, review, _ = printed
    before = copy.deepcopy(review)
    row = R.project(ctx, review, {})
    assert row['date'] == '2020-08' and row['doi'] is None
    assert row['key'] == 'publisher:' + hashlib.sha1(b'url:https://openreview.net/forum?id=qwerty123').hexdigest()
    assert row['byline'] == ['Ada Lovelace', 'Grace Hopper'] and review == before


@pytest.mark.parametrize('fault', ['wrong_marker', 'other_author_box', 'other_institution_box', 'changed_quote',
                                  'overlap', 'oversize', 'nan', 'wrong_page', 'boolean_page', 'borrowed_source',
                                  'wrong_forum', 'nonpublisher_url', 'invent_day', 'wrong_month',
                                  'wrong_venue', 'unpublished_type', 'changed_original'])
def test_printed_source_cannot_grant_an_unproven_mapping_or_precision(printed, fault):
    ctx, d, path = printed
    school, pub = d['school_authorship'], d['publication']
    proof = school['marker_review']
    if fault == 'wrong_marker': proof['marker'] = '2'
    elif fault == 'other_author_box': proof['name_bbox'] = [248, 107, 350, 124]
    elif fault == 'other_institution_box': proof['affiliation_bbox'] = [248, 132, 400, 150]
    elif fault == 'changed_quote': proof['name_quote'] = 'Ada Lovelace 2'
    elif fault == 'overlap': proof['affiliation_bbox'] = proof['name_bbox']
    elif fault == 'oversize': proof['name_bbox'][3] = 160
    elif fault == 'nan': proof['name_bbox'][0] = float('nan')
    elif fault == 'wrong_page': proof['page'] = 1
    elif fault == 'boolean_page': proof['page'] = False
    elif fault == 'borrowed_source': school['source'] = dict(pub['source'], sha256='0' * 64)
    elif fault == 'wrong_forum': pub['publisher_url_identifier'] = 'https://openreview.net/forum?id=other123'
    elif fault == 'nonpublisher_url': pub['publisher_url_identifier'] = 'https://elsewhere.example/forum?id=qwerty123'
    elif fault == 'invent_day': pub['date'] = '2020-08-01'
    elif fault == 'wrong_month': pub['date'] = '2020-09'
    elif fault == 'wrong_venue': pub['venue'] = 'Different Journal'
    elif fault == 'unpublished_type': pub['type'] = 'preprint'
    elif fault == 'changed_original': path.write_bytes(path.read_bytes() + b' ')
    with pytest.raises(ValueError):
        R.project(ctx, d, {})


def test_a_proceedings_year_never_becomes_its_first_conference_day(printed):
    ctx, d, path = printed
    doc = pymupdf.open(path)
    page = doc[0]
    # Retain every author/source proof but use a separate exact printed edition.
    page.add_redact_annot(pymupdf.Rect(70, 25, 400, 45), fill=(1, 1, 1))
    page.apply_redactions()
    page.insert_text((72, 40), 'Example Conference 2020', fontsize=11)
    page.insert_text((72, 230), 'DOI: 10.1/proceedings', fontsize=11)
    raw = doc.tobytes()
    doc.close()
    path.write_bytes(raw)
    d['publication'].update(date='2020', type='conference-paper', venue='Example Conference 2020',
        venue_quote='Example Conference 2020', kind_quote='Example Conference 2020',
        publication_quote='Example Conference 2020', publication_date_basis='printed_proceedings_year',
        printed_header_bbox=[70, 25, 400, 45], doi='10.1/proceedings', identifier_quote='DOI: 10.1/proceedings')
    d['publication']['source']['sha256'] = hashlib.sha256(raw).hexdigest()
    d['school_authorship']['source'] = d['publication']['source']
    # The physical header is valid even though its PDF stream order is later.
    assert R.project(ctx, d, {})['date'] == '2020'
    d['publication']['printed_header_bbox'] = [70, 200, 400, 240]
    with pytest.raises(ValueError, match='invalid_printed_header_region'):
        R.project(ctx, d, {})
