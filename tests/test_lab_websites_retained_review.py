import copy

import pytest

import lab_websites as W

RR = {'reviewer': 'r', 'reviewed_on': '2026-11-25', 'why': 'accepted in the reviewed register'}


def doc(*labs):
    return {'school': 'x', 'labs': list(labs)}


def test_retained_row_survives_a_refresh():
    prev = doc({'pi': 'A', 'coverage': 'website', 'url': 'http://a/', 'retained_review': RR})
    cur = doc({'pi': 'A', 'coverage': 'pending', 'url': None})
    out = W.preserve_reviewed_entries(prev, cur)
    assert out['labs'][0]['coverage'] == 'website' and out['labs'][0]['preserved_review_on_refresh']


def test_retained_row_under_an_alias_moves_to_the_canonical_key():
    prev = doc({'pi': 'Pascale Fung', 'coverage': 'website', 'url': 'http://p/', 'retained_review': RR})
    cur = doc({'pi': 'Pascale FUNG', 'coverage': 'pending'})
    out = W.preserve_reviewed_entries(prev, cur, aliases={'Pascale FUNG': ['Pascale FUNG', 'Pascale Fung']})
    assert out['labs'][0]['pi'] == 'Pascale FUNG' and out['labs'][0]['alias_of'] == 'Pascale Fung' and out['labs'][0]['url'] == 'http://p/'


def test_row_without_a_complete_retained_review_is_refreshed():
    prev = doc({'pi': 'A', 'coverage': 'website', 'url': 'http://a/', 'retained_review': {'reviewer': 'r'}})
    cur = doc({'pi': 'A', 'coverage': 'pending'})
    assert W.preserve_reviewed_entries(prev, cur)['labs'][0]['coverage'] == 'pending'


def test_verification_never_rejects_a_retained_row(monkeypatch, tmp_path):
    RRR = {'reviewer': 'r', 'reviewed_on': '2026-11-25', 'why': 'accepted'}
    page_less = {'pi': 'Ann Lee', 'coverage': 'website', 'url': 'https://x.example/~al/', 'sha256': 'a' * 64, 'checks': [], 'retained_review': RRR}
    plain = {'pi': 'Bob Ray', 'coverage': 'website', 'url': 'https://x.example/~br/', 'sha256': 'b' * 64, 'checks': []}
    monkeypatch.setattr(W.P, 'data', lambda name, school=None, **k: tmp_path / name)
    monkeypatch.setattr(W, 'capture_stores', lambda school: [])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W, 'school_domains', lambda school: [])
    out = W.verify_websites('x', {'school': 'x', 'labs': [dict(page_less), dict(plain)]})
    kept, other = out['labs']
    assert kept['coverage'] == 'website' and kept['url'] == 'https://x.example/~al/' and 'verified' not in kept
    assert other.get('verified') is False   # an unreviewed row is still checked (no stored capture)


@pytest.fixture
def isolated_verification(monkeypatch, tmp_path):
    monkeypatch.setattr(W.P, 'data', lambda name, school=None, **k: tmp_path / name)
    monkeypatch.setattr(W, 'capture_stores', lambda school: [])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'school_domains', lambda school: ['school.edu'])
    monkeypatch.setattr(W, 'dept_hosts', lambda school: ['school.edu'])
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})


def selected_personal_page():
    url = 'https://unit.school.edu/personen/ann-lee/'
    sha = 'a' * 64
    return {'pi': 'Ann Lee', 'coverage': 'website', 'url': url, 'sha256': sha,
            'kind': 'pi_homepage', 'reason_code': 'pi_homepage_only_no_lab_site',
            'reason': 'Own extended research homepage', 'verified': True, 'checks': [],
            'retained_review': dict(RR, url=url, sha256=sha)}


@pytest.mark.parametrize('decision', ['website_found', 'absence', 'pending'])
def test_retained_exact_source_survives_prior_candidate_reviews(isolated_verification, monkeypatch, decision):
    kept = selected_personal_page()
    prior = copy.deepcopy(kept)
    rv = {'person': 'Ann Lee', 'url': 'https://old.school.edu/other/', 'sha256': 'b' * 64,
          'decision': decision, 'reviewer': 'earlier-reviewer', 'reason': 'Earlier source outcome',
          'reason_code': 'profile_only_no_homepage', 'name_quote': 'Ann Lee', 'tie_quote': 'School'}
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ann Lee', rv['url']): rv})
    result = W.verify_websites('x', doc(kept))['labs'][0]
    assert result == prior
    # Without a valid retained decision, the ordinary candidate outcome still applies.
    plain = copy.deepcopy(prior)
    plain.pop('retained_review')
    result = W.verify_websites('x', doc(plain))['labs'][0]
    assert result['coverage'] == {'website_found': 'website', 'absence': 'reason', 'pending': 'pending'}[decision]
    if decision == 'website_found':
        assert result['url'] == rv['url']
        assert result['verified'] is False  # no original capture was supplied


def test_retained_personal_purpose_is_not_upgraded_by_discovery_heuristic(isolated_verification):
    kept = selected_personal_page()
    assert W.site_kind(kept['url'], '', ['school.edu'], ['school.edu']) == 'lab_site'
    plain = copy.deepcopy(kept)
    plain.pop('retained_review')
    result = W.verify_websites('x', doc(kept, dict(plain, pi='Bob Ray')))['labs']
    assert result[0]['kind'] == 'pi_homepage'
    assert result[1]['kind'] == 'lab_site'
    assert result[1]['verified'] is False


@pytest.mark.parametrize('change', [
    {'url': 'https://unit.school.edu/personen/other/'},
    {'sha256': 'b' * 64},
    {'retained_review': dict(RR, url='https://unit.school.edu/personen/ann-lee/')},
    {'retained_review': dict(RR, sha256='a' * 64)},
    {'retained_review': {'reviewer': 'r'}},
])
def test_changed_or_incomplete_source_binding_requires_verification(isolated_verification, change):
    row = dict(selected_personal_page(), **change)
    assert not W.retained_review(row)
    result = W.verify_websites('x', doc(row))['labs'][0]
    assert result['verified'] is False  # unchanged raw-capture requirement


@pytest.mark.parametrize('url,description', [
    ('https://profiles.stanford.edu/ann-lee', 'institutional profile card'),
    ('https://lab.school.edu/publications/2024', 'research-output page'),
    ('https://ann.example/cv.pdf', 'document, not a lab/home webpage'),
])
def test_retained_decision_does_not_waive_url_eligibility(url, description):
    row = selected_personal_page()
    row.update(url=url, retained_review=dict(RR, url=url, sha256=row['sha256']),
               found_via='source_review', checks=[{'source': 'candidate_site', 'url': url,
                                                 'at': '2026-12-16', 'result': 'ok'}])
    assert W.retained_review(row)
    assert any(description in issue for issue in W.gate({'labs': [row]}, ['Ann Lee'], require_official=False))


@pytest.mark.parametrize('code,expected', [
    ('host_access_blocked', 'access_blocked'),
    ('host_blocked_by_robots', 'access_blocked'),
    ('host_challenge_no_wayback', 'access_blocked'),
    ('pi_left_school_site_moved', 'other_institution'),
    ('site_at_other_institution', 'other_institution'),
    ('site_dead_no_wayback', 'site_unavailable'),
    ('site_retired_archive_redirect', 'site_unavailable'),
    ('profile_only_no_homepage', 'search_no_eligible_site'),
    ('no_web_presence_found', 'search_no_eligible_site'),
])
def test_reviewed_absence_preserves_closed_outcome_taxonomy(isolated_verification, monkeypatch, code, expected):
    rv = {'person': 'Ann Lee', 'url': 'https://old.school.edu/', 'decision': 'absence',
          'reason_code': code, 'reviewer': 'r', 'reason': 'Bounded actual source outcome',
          'reason_type': 'untrusted-arbitrary-type'}
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ann Lee', rv['url']): rv})
    row = {'pi': 'Ann Lee', 'coverage': 'reason', 'checks': [],
           'upstream_audit_reason': 'Historical discovery search metadata'}
    result = W.verify_websites('x', doc(row))
    assert result['labs'][0]['reason_type'] == expected
    assert result['labs'][0]['upstream_audit_reason'] == row['upstream_audit_reason']
    assert W.counts(result)['access_blocked'] == (1 if expected == 'access_blocked' else 0)


@pytest.mark.parametrize('code', ['pending_archive', 'unknown_source_outcome'])
def test_unresolved_review_does_not_become_completed_absence(isolated_verification, monkeypatch, code):
    rv = {'person': 'Ann Lee', 'url': 'https://old.school.edu/', 'decision': 'absence',
          'reason_code': code, 'reviewer': 'r', 'reason': 'Still unresolved'}
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ann Lee', rv['url']): rv})
    row = {'pi': 'Ann Lee', 'coverage': 'pending', 'reason_type': 'pending_archive', 'checks': []}
    result = W.verify_websites('x', doc(row))
    assert result['labs'][0]['coverage'] == 'pending'
    assert result['labs'][0]['reason_type'] == 'pending_archive'
    assert not W.counts(result)['complete']
