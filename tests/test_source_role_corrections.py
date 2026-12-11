"""An invalid appointment source cannot re-enter through a second listing route."""
import collections
import copy
import json

import pytest

import census_build as C
import source_role_corrections as SRC
from pihier.periods import pi_listings


@pytest.fixture
def review():
    return dict(source_role_corrections=dict(reviewed_by='worker', independently_reviewed_by='independent',
        why='Own card announces a later start; keep the observation but withdraw its appointment inference.',
        observations=[dict(url='https://example.edu/future', sha256='a' * 64,
            quote='Alex Example Assistant Professor (Fall 2027)', observed='2026-04-02',
            why='The actual source announces a future appointment.', disposition='not_appointment_proof')]))


def test_both_old_census_and_yearly_cache_observations_are_reconciled(review):
    x = dict(name='Alex Example', sources=[dict(url='https://example.edu/future', sha256='a' * 64,
        quote='Alex Example Assistant Professor', observed='2026-04-02')])
    yearly = {'Alex Example': [dict(capture_url='https://example.edu/future', sha256='a' * 64,
        quote='Alex Example Assistant Professor', year=2026)]}
    before = copy.deepcopy((x, yearly))
    assert pi_listings(x, yearly, collections.Counter(), review) == {}
    assert (x, yearly) == before


def test_a_separate_valid_source_in_the_same_year_still_proves_the_role(review):
    x = dict(name='Alex Example', sources=[dict(url='https://example.edu/current', sha256='b' * 64,
        quote='Alex Example Assistant Professor', observed='2026-11-02')])
    yearly = {'Alex Example': [dict(capture_url='https://example.edu/future', sha256='a' * 64,
        quote='Alex Example Assistant Professor', year=2026)]}
    listing, = pi_listings(x, yearly, collections.Counter(), review).values()
    assert listing['url'] == 'https://example.edu/current'


def test_same_page_hash_cannot_revoke_another_capture_or_person(review):
    rejected = SRC.rejected_observations(review)
    assert not SRC.rejected(dict(url='https://example.edu/other', sha256='a' * 64), rejected)
    x = dict(name='Robin Other', sources=[dict(url='https://example.edu/future', sha256='a' * 64,
        quote='Robin Other Professor', observed='2026-04-02')])
    assert 2026 in pi_listings(x, {}, collections.Counter())


def test_qualified_emeritus_source_preserves_a_historical_pis_listing_year(review):
    observation = review['source_role_corrections']['observations'][0]
    observation.update(disposition='qualified_role', rank='emeritus', title='Professor Emeritus',
                       quote='Alex Example Professor Emeritus')
    x = dict(name='Alex Example', sources=[dict(url=observation['url'], sha256='a' * 64,
        quote='Alex Example Professor', observed='2026-04-02')])
    listing, = pi_listings(x, {}, collections.Counter(), review).values()
    assert listing['year'] == 2026 and listing['quote'] == observation['quote']
    assert listing['rank'] == 'emeritus'
    assert SRC.rejected_observations(review) == set()


def test_actual_reviewed_replacement_selects_a_readable_same_year_witness():
    old = dict(url='unavailable', sha256='a' * 64, quote='Alex Example Professor', observed='20160408')
    replacement = dict(url='available', sha256='b' * 64, quote='Alex Example Professor', observed='20161009',
                       appointment_witness_priority='reviewed_replacement')
    unrelated = dict(url='other-year', sha256='c' * 64, quote='Alex Example Professor', observed='20170101')
    x = dict(name='Alex Example', sources=[old, unrelated])
    original = copy.deepcopy(x)
    actual = pi_listings(x, {}, collections.Counter(), dict(year_proofs=[replacement]))
    assert actual[2016]['url'] == 'available' and actual[2017]['url'] == 'other-year'
    assert x == original


@pytest.mark.parametrize('field,value', [('independently_reviewed_by', 'worker'), ('why', ''), ('observations', [])])
def test_incomplete_or_self_signed_correction_fails_closed(review, field, value):
    review['source_role_corrections'][field] = value
    with pytest.raises(ValueError, match='independent review'):
        SRC.rejected_observations(review)


@pytest.mark.parametrize('field,value', [('sha256', ''), ('quote', ''), ('url', ''),
    ('observed', ''), ('disposition', 'exclude_person')])
def test_a_correction_requires_an_exact_source_assertion(review, field, value):
    review['source_role_corrections']['observations'][0][field] = value
    with pytest.raises(ValueError, match='source URL'):
        SRC.rejected_observations(review)


@pytest.mark.parametrize('availability_only,only_future_raw', [(False, False), (True, False), (False, True)])
def test_rebuilding_census_keeps_sources_but_uses_a_valid_later_role(tmp_path, monkeypatch, review, availability_only, only_future_raw):
    def path(name, key=None):
        return tmp_path / (key or 'shared') / name

    def writable(name, key=None):
        result = path(name, key)
        result.parent.mkdir(parents=True, exist_ok=True)
        return result

    monkeypatch.setattr(C.P, 'data', path)
    monkeypatch.setattr(C.P, 'data_w', writable)
    monkeypatch.setattr(C.S, 'get', lambda key: dict(name='Example University', window=[2016, 2026],
        departments=[dict(code='CS', coverage='full')]))
    rows = [dict(name='Alex Example', observed=observed, year=year, half='H1',
        dept='CS', rank='ladder', titles=[title], dept_title=[title], kind='main', slot='regular',
        capture_url=url, sha256=sha, quote='Alex Example ' + title, homepage=None,
        profile='https://example.edu/alex') for observed, year, title, url, sha in [
            ('20250402000000', 2025, 'Assistant Professor (Fall 2027)', 'https://example.edu/future', 'a' * 64),
            ('20261102000000', 2026, 'Assistant Professor', 'https://example.edu/current', 'b' * 64)]]
    if only_future_raw:
        rows = [dict(rows[0], observed='20260402000000', year=2026)]
        proof = dict(url='https://example.edu/current', sha256='b' * 64, quote='Alex Example Assistant Professor',
                     observed='2026-12-02', rank='ladder', appointment_witness_priority='reviewed_replacement')
        review.update(pi_basis=dict(kind='ladder_faculty', **{k: proof[k] for k in ('url', 'sha256', 'quote', 'observed')},
                                   role='Observed current faculty role.'), year_proofs=[proof])
    writable('rows.json', 'test').write_text(json.dumps(rows))
    if availability_only:
        review = dict(pi_basis=dict(kind='ladder_faculty', url='https://example.edu/current', sha256='b' * 64,
            quote='Alex Example Assistant Professor', observed='2026-11-02', role='Observed current faculty role.'))
    writable('census-overrides-school.json', 'test').write_text(json.dumps({'Alex Example': review}))
    C.main('test')
    person, = json.loads(path('census-faculty.json', 'test').read_text())['faculty']
    assert person['is_pi'] and person['years_listed'] == ([2025, 2026] if availability_only else [2026])
    if not only_future_raw:
        assert person['ranks_by_year']['2025'] == (['ladder'] if availability_only else ['other'])
    assert person['ranks_by_year']['2026'] == (['ladder', 'other'] if only_future_raw else ['ladder'])
    assert person['rank'] == 'ladder'
    assert person['pi_basis']['url'] == 'https://example.edu/current'
    assert len(person['sources']) == 2
    if not availability_only:
        assert any(s.get('appointment_role_proven') is False for s in person['sources'])
    yearly = {'Alex Example': json.loads(path('listings.json', 'test').read_text())}
    assert set(pi_listings(person, yearly, collections.Counter(), review)) == ({2025, 2026} if availability_only else {2026})
