"""Historical faculty evidence must not acquire the year of its later retrieval."""
import collections

import pytest

from pihier.common import source_year
from pihier.periods import pi_listings


def listing(name, source):
    return pi_listings(dict(name=name, sources=[source]), {}, collections.Counter())


def test_retirement_notice_replayed_later_proves_the_supported_role_year():
    source = dict(url='https://web.archive.org/web/20250410170106id_/https://regents.example/2017-nair.pdf',
                  sha256='a' * 64, observed='20250410170106',
                  quote='Vijayan N. Nair, professor of statistics, will retire on May 31, 2017.',
                  source_document_date='2017-05-18', supported_role_year=2017)
    result = listing('Vijay N. Nair', source)
    assert set(result) == {2017}
    assert result[2017]['url'] == source['url']


def test_obituary_is_historical_evidence_not_a_current_capture_year_appointment():
    source = dict(url='https://web.archive.org/web/20260406201421id_/https://faculty.example/remembering-liu/',
                  sha256='b' * 64, observed='20260406201421',
                  quote='Yili Liu, Arthur F. Thurnau Professor of Industrial and Operations Engineering',
                  source_document_date='2025-12-23', supported_appointment_year=2025)
    assert set(listing('Yili Liu', source)) == {2025}


def test_historical_cv_role_year_does_not_become_document_or_fetch_year():
    source = dict(url='https://faculty.example/cv-nov-2020.pdf', sha256='c' * 64,
                  observed='20261129121005', quote='Harm Derksen, 2009–2020, Full Professor, University of Michigan',
                  source_document_date='2020-11', supported_role_year=2019)
    assert set(listing('Harm Derksen', source)) == {2019}


def test_original_dated_professor_role_is_not_projected_to_its_download_year():
    source = dict(url='https://regents.example/2022-promotion.pdf', sha256='d' * 64,
                  observed='20261129115540', quote='Neda Masoud, assistant professor of civil and environmental engineering',
                  source_document_date='2022-05-19', supported_role_year=2022)
    assert set(listing('Neda Masoud', source)) == {2022}


@pytest.mark.parametrize('value', [None, '', True, '2022-05-19', '2022/2026', 2022.5])
def test_invalid_explicit_role_year_cannot_fall_back_to_a_current_year(value):
    source = dict(url='https://faculty.example/profile', observed='20261129', supported_role_year=value)
    assert source_year(source) is None


def test_conflicting_supported_role_years_are_unresolved():
    assert source_year(dict(observed='20261129', supported_role_year=2022, supported_appointment_year=2023)) is None


def test_undated_source_and_legacy_capture_rules_are_unchanged():
    assert source_year(dict(url='https://faculty.example/2020/paper.pdf')) is None
    assert source_year(dict(url='https://web.archive.org/web/20240508121212id_/https://faculty.example/profile', observed='20261129')) == 2024
    assert source_year(dict(url='https://faculty.example/profile', observed='20261129')) == 2026


def test_supported_year_does_not_bypass_faculty_hash_name_or_window_requirements():
    base = dict(url='https://faculty.example/profile', sha256='e' * 64,
                quote='Alice Smith, Professor', observed='20261129', supported_role_year=2020)
    assert set(listing('Alice Smith', base)) == {2020}
    assert listing('Alice Smith', dict(base, sha256='')) == {}
    assert listing('Alice Smith', dict(base, quote='Alice Smith, PhD student')) == {}
    assert listing('Alice Smith', dict(base, quote='Bob Jones, Professor')) == {}
    assert listing('Alice Smith', dict(base, supported_role_year=2015)) == {}
