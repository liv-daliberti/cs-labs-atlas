"""Actual legacy profile structure and guards for the implicit head/body edge."""
import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location('legacy_extract_test',
    Path(__file__).parents[1] / 'listings/scripts/extract.py')
E = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(E)


def text(raw):
    return ' '.join(block[1] for block in E.blocks(raw))


def test_actual_kohlenbach_empty_body_and_unclosed_head_structure():
    # Retains the actual source's omitted </head>, early empty body, late title,
    # own h1 outside the second body and the second body containing the profile.
    raw = b'''<html>
<head>
<body bgcolor="White"> </body>
<TITLE>kohlenb</TITLE>
<h1>Ulrich Kohlenbach's homepage</h1>
<body><P><B>Ulrich Kohlenbach</B><P>Professor of Mathematics
<P>computational content of proofs</body></html>'''
    actual = text(raw)
    assert "Ulrich Kohlenbach's homepage" in actual
    assert 'Professor of Mathematics' in actual
    assert 'computational content of proofs' in actual
    assert 'kohlenb' not in actual


@pytest.mark.parametrize('nested', ['script', 'style', 'svg', 'template'])
def test_body_in_nested_skip_context_cannot_clear_head_or_leak(nested):
    raw = ('<html><head><' + nested + '><body>SECRET PAYLOAD</body></' + nested
           + '><body><h1>Visible owner</h1><p>Visible research</p></body></html>').encode()
    actual = text(raw)
    assert 'SECRET' not in actual and 'PAYLOAD' not in actual
    assert actual == 'Visible owner Visible research'


@pytest.mark.parametrize('nested', ['script', 'style', 'svg', 'template'])
def test_body_cannot_clear_nonhead_skip_context(nested):
    raw = ('<html><body><' + nested + '><body>SECRET</body></' + nested
           + '><p>Visible research</p></body></html>').encode()
    assert text(raw) == 'Visible research'


def test_normal_explicit_head_and_omitted_head_end_are_equivalent():
    prefix = b'<html><head><title>Hidden title</title><style>Hidden CSS</style>'
    body = b'<body><h1>Owner</h1><p>Actual research</p></body></html>'
    assert E.blocks(prefix + b'</head>' + body) == E.blocks(prefix + body)
    assert E.blocks(prefix + b'</head>' + body) == [['h1', 'Owner'], ['b', 'Actual research']]


def test_unclosed_head_without_body_does_not_expose_head_content():
    assert E.blocks(b'<html><head><title>Hidden title</title>HEAD DATA') == []
