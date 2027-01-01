"""R-PAP-26 for lab-page additions (2026-12-31): a preprint row the PI's page lists at a venue is dated by the listed venue year."""
import labpage_audit as L


def row(year, doi, venue, listed_year, quote, title='A Study of Things'):
    return {'pi': 'P', 'title': title, 'year': year, 'doi': doi, 'venue': venue,
            'evidence': {'labpage': {'url': 'https://x.edu/pubs', 'sha256': 'ab', 'listed_title': title, 'listed_year': listed_year, 'quote': quote}}}


def test_arxiv_row_listed_at_a_later_venue_takes_the_venue_year():
    a = row(2023, '10.48550/arxiv.2310.16825', 'arXiv', 2024, 'A Study of Things. A, B, P Computer Vision and Pattern Recognition, 2024')
    assert L.date_by_listed_venue([a], today='2026-12-31') == 1
    assert a['year'] == 2024 and a['dated_by']['preprint_year'] == 2023 and a['dated_by']['source'] == 'labpage_listing'


def test_medrxiv_row_and_bracketed_preprint_link_label():
    a = row(2025, '10.1101/2025.09.29.25336926', 'medRxiv', 2026, 'A Study of Things. JAMA Network Open. 2026. [ Link ]')
    b = row(2025, '10.48550/arxiv.2511.06218', 'AAAI Publications', 2026, 'A Study of Things. P, Q. AAAI 2026 Oral presentation. [ Preprint ]')
    assert L.date_by_listed_venue([a, b], today='2026-12-31') == 2 and a['year'] == b['year'] == 2026


def test_venue_year_before_the_deposit_year():
    a = row(2022, '10.48550/arxiv.2108.11775', 'Conference on Robot Learning', 2021, '"A Study of Things"; P and Q; Conference on Robot Learning (CoRL), 2021.')
    assert L.date_by_listed_venue([a], today='2026-12-31') == 1 and a['year'] == 2021


def test_unpublished_forthcoming_far_or_published_rows_keep_their_year():
    rows = [row(2025, '10.48550/arxiv.1', 'arXiv', 2026, 'A Study of Things. IN REVIEW arXiv:2609.02959'),
            row(2025, '10.48550/arxiv.2', 'arXiv', 2026, 'A Study of Things. arXiv preprint, 2026'),
            row(2026, '10.48550/arxiv.3', 'arXiv', 2027, 'A Study of Things. SODA 2027'),
            row(2019, '10.48550/arxiv.4', 'arXiv', 2023, 'A Study of Things. NeurIPS 2023'),
            row(2023, '10.1145/1', 'CHI', 2024, 'A Study of Things. CHI 2024')]
    assert L.date_by_listed_venue(rows, today='2026-12-31') == 0
    assert [r['year'] for r in rows] == [2025, 2025, 2026, 2019, 2023] and not any('dated_by' in r for r in rows)


def test_a_reviewed_crossref_date_wins():
    a = row(2023, '10.48550/arxiv.5', 'arXiv', 2024, 'A Study of Things. ICML 2024')
    a['evidence']['publication_date_source'] = {'reviewed_by': 'r'}
    assert L.date_by_listed_venue([a], today='2026-12-31') == 0 and a['year'] == 2023


def test_the_year_must_be_in_the_listing_text():
    a = row(2023, '10.48550/arxiv.2301.02878', 'arXiv', 2022, 'A Study of Things. In this paper we exploit the monadic structure of prefix codes.')
    b = row(2023, '10.48550/arxiv.2312.09841', 'arXiv', 2024, "A Study of Things. Kenny Peng and P. Neural Information Processing Systems (NeurIPS\u201924)")
    assert L.date_by_listed_venue([a, b], today='2026-12-31') == 1 and a['year'] == 2023 and b['year'] == 2024


def test_a_listing_that_also_carries_the_row_year_is_ambiguous():
    a = row(2023, '10.48550/arxiv.2301.02878', 'arXiv', 2022, "A Study of Things. In Data Compression Conference (DCC '23), March 2023. (Mohan et al. 2022) are similar")
    assert L.date_by_listed_venue([a], today='2026-12-31') == 0 and a['year'] == 2023
