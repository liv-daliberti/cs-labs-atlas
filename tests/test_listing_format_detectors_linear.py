"""Format detectors must not be quadratic: parse() with no format tries every detector on every capture, and a lookahead-led
pattern without \\A re-scans the page from each start position (uw_stat_people hung on a 370 KB SNU page, 2026-12-02)."""
import re
import time

from tools import listing_formats as L


def test_no_detector_starts_with_an_unanchored_lookahead():
    bad = [n for n, (_, det) in L.FORMATS.items() if re.match(r'(\(\?[a-z]+\))?\(\?=', det.pattern)]
    assert not bad, f'anchor these detectors with \\A: {bad}'


def test_uw_stat_detector_is_linear_on_a_large_non_matching_page():
    page = 'stat.uw.edu ' + 'x' * 400_000
    t = time.monotonic()
    assert L.FORMATS['uw_stat_people'][1].search(page) is None
    assert time.monotonic() - t < 2


def test_uw_stat_detector_still_matches_its_page():
    page = '<a href="https://stat.uw.edu/">x</a><span class="field-content person-name">A</span><div class="views-field-field-position">'
    assert L.FORMATS['uw_stat_people'][1].search(page)
