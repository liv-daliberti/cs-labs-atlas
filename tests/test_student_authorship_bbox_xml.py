"""Illegal bbox XML controls never erase an author or account discrepancy."""
import hashlib
from html import escape
from types import SimpleNamespace

import pytest

from pihier import student_authorship_reviews as R


RAW = b'%PDF-original-hash-bound-test-source'
SHA = hashlib.sha256(RAW).hexdigest()


def bbox_xml(*, footer='Copyright\x012021', given='Jane', account='js123@cam.ac.uk',
             second_author_top=10, swap_accounts=False):
    words = [
        (10, 10, 30, 20, given), (34, 10, 65, 20, 'Student'),
        (160, second_author_top, 210, second_author_top + 10, 'Example'),
        (214, second_author_top, 225, second_author_top + 10, 'PI'),
        (10, 25, 50, 35, 'University'), (54, 25, 61, 35, 'of'),
        (65, 25, 106, 35, 'Cambridge'),
        (160, 25, 200, 35, 'University'), (204, 25, 211, 35, 'of'),
        (215, 25, 256, 35, 'Cambridge'),
        (160 if swap_accounts else 10, 40, 240 if swap_accounts else 90, 50, account),
        (10 if swap_accounts else 160, 40, 90 if swap_accounts else 240, 50, 'pi123@cam.ac.uk'),
        (10, 70, 55, 80, 'Abstract'),
        (10, 800, 100, 810, footer),
    ]
    tags = ''.join(
        f'<word xMin="{x0}" yMin="{y0}" xMax="{x1}" yMax="{y1}">{escape(text)}</word>'
        for x0, y0, x1, y1, text in words
    )
    return ('<?xml version="1.0" encoding="UTF-8"?><html><body><doc>'
            f'<page width="300" height="850">{tags}</page>'
            '</doc></body></html>').encode()


def parse(monkeypatch, xml, *, returncode=0, raw=RAW, expected_sha=SHA):
    monkeypatch.setattr(R, '_PDF_BOXES', {})
    monkeypatch.setattr(R, 'evidence_bytes', lambda *a, **kw: raw)
    calls = []

    def run(argv, **kw):
        calls.append((argv, kw['input']))
        return SimpleNamespace(returncode=returncode, stdout=xml)

    monkeypatch.setattr(R.subprocess, 'run', run)
    result = R.original_pdf_boxes('cambridge', {'sha256': expected_sha})
    return result, calls


@pytest.mark.parametrize('control', [*range(9), 11, 12, *range(14, 32)])
def test_illegal_footer_controls_preserve_visible_replacement_and_original(monkeypatch, control):
    boxes, calls = parse(monkeypatch, bbox_xml(footer='Copyright' + chr(control) + '2021'))
    assert calls == [(['pdftotext', '-bbox', '-', '-'], RAW)]
    assert boxes[0][-1] == dict(text='Copyright\ufffd2021', xMin=10.0, yMin=800.0,
                              xMax=100.0, yMax=810.0)
    cols = R.coordinate_columns(boxes[0], ['Jane Student', 'Example PI'])
    assert R.all_mailboxes(cols[0]) == ['js123@cam.ac.uk']
    assert R.all_mailboxes(cols[1]) == ['pi123@cam.ac.uk']


def test_legal_unicode_and_whitespace_are_preserved(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(footer='©\t2021\nPietro Liò\r'))
    # XML's standard newline normalization is retained; legal text is not scrubbed.
    assert boxes[0][-1]['text'] == '©\t2021\nPietro Liò\n'


def test_control_inside_author_cannot_be_deleted_to_make_a_name(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(given='Ja\x01ne'))
    assert boxes[0][0]['text'] == 'Ja\ufffdne'
    assert R.coordinate_columns(boxes[0], ['Jane Student', 'Example PI']) is None


def test_control_inside_mailbox_cannot_be_deleted_to_make_an_account(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(account='js\x01123@cam.ac.uk'))
    cols = R.coordinate_columns(boxes[0], ['Jane Student', 'Example PI'])
    assert 'js\ufffd123@cam.ac.uk' in cols[0]
    assert R.all_mailboxes(cols[0]) != ['js123@cam.ac.uk']


def test_distinct_author_rows_are_still_rejected(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(second_author_top=20))
    assert R.coordinate_columns(boxes[0], ['Jane Student', 'Example PI']) is None


def test_wrong_column_account_is_still_the_wrong_account(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(swap_accounts=True))
    cols = R.coordinate_columns(boxes[0], ['Jane Student', 'Example PI'])
    assert R.all_mailboxes(cols[0]) == ['pi123@cam.ac.uk']
    assert R.all_mailboxes(cols[0]) != ['js123@cam.ac.uk']


@pytest.mark.parametrize('xml', [b'<html><page>', b'<html>\xff</html>',
                                 b'<html><page><word xMin="broken" xMax="1" yMin="1" yMax="2">x</word></page></html>'])
def test_unrelated_malformed_xml_stays_closed(monkeypatch, xml):
    boxes, _ = parse(monkeypatch, xml)
    assert boxes is None


def test_original_hash_mismatch_never_runs_extractor(monkeypatch):
    boxes, calls = parse(monkeypatch, bbox_xml(), expected_sha='f' * 64)
    assert boxes is None and not calls


def test_extractor_error_never_uses_xml(monkeypatch):
    boxes, _ = parse(monkeypatch, bbox_xml(), returncode=1)
    assert boxes is None
