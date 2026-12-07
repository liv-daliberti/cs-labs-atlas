"""A UTF-16 byte-order mark settles a page's encoding (Rutgers 2026-12-07: pages saved from Word declare charset=unicode and were read as NUL-laced text)."""
import importlib.util
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / 'listings' / 'scripts' / 'extract.py'
spec = importlib.util.spec_from_file_location('listing_extract_utf16', SRC)
X = importlib.util.module_from_spec(spec)
spec.loader.exec_module(X)
PAGE = '<html><head><meta charset=unicode></head><body>Shubhangi Saraf, Professor</body></html>'


@pytest.mark.parametrize('bom,codec', [(b'\xff\xfe', 'utf-16-le'), (b'\xfe\xff', 'utf-16-be')])
def test_byte_order_mark_wins_over_the_declared_charset(bom, codec):
    for content_type in (None, 'text/html', 'text/html; charset=utf-8'):
        assert X.decode(bom + PAGE.encode(codec), content_type) == PAGE


def test_pages_without_the_mark_read_as_before():
    assert X.decode('<p>Ångström</p>'.encode('utf-8')) == '<p>Ångström</p>'
    assert X.decode('<meta charset="gb2312">朱镕基'.encode('gb18030')) == '<meta charset="gb2312">朱镕基'
