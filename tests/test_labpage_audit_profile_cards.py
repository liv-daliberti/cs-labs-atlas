"""Named directory cards remain person-scoped even with long rank text."""
import gzip
from types import SimpleNamespace

import pytest

import labpage_audit as L


def links(body, name):
    kit = SimpleNamespace(names=SimpleNamespace(match_one=lambda a, b: a == b))
    return L.named_card_profile_links(
        kit, {'content': body}, 'https://www.bu.edu/cs/about/people/faculty/', [name])


@pytest.mark.parametrize('compress', [False, True])
def test_profile_heading_owns_its_anchor_despite_long_title(compress):
    body = b'''<a href="/cs/profiles/cutkosky/">
        <h6 class="profile-name">Ashok Cutkosky</h6>
        <p class="profile-title">Assistant Professor - Electrical and Computer Engineering;
        Affiliated Faculty - Computer Science and Systems Engineering</p></a>
        <a href="/cs/profiles/aene/"><h6 class="profile-name">Alina Ene</h6>
        <p class="profile-title">Associate Professor</p></a>'''
    if compress:
        body = gzip.compress(body)
    assert links(body, 'Ashok Cutkosky') == [
        ('https://www.bu.edu/cs/profiles/cutkosky/', 'Ashok Cutkosky')]
    assert links(body, 'Alina Ene') == [('https://www.bu.edu/cs/profiles/aene/', 'Alina Ene')]


def test_neighbour_or_title_name_does_not_own_a_card():
    body = b'''<a href="/cs/profiles/other/">
        <h6 class="profile-name">Another Person</h6>
        <p class="profile-title">Professor, collaborating with Alina Ene</p></a>'''
    assert links(body, 'Alina Ene') == []


def test_duplicate_printed_name_with_different_destinations_stays_pending():
    body = b'''<a href="/cs/profiles/one/"><h6 class="profile-name">Alina Ene</h6></a>
        <a href="/cs/profiles/two/"><h6 class="profile-name">Alina Ene</h6></a>'''
    assert links(body, 'Alina Ene') == []


def test_native_plural_profile_url_is_resolved_against_its_listing():
    pi = {'lab': {'url': '/cs/profiles/aene/'}, 'listings': [
        {'year': 2026, 'url': 'https://www.bu.edu/cs/about/people/faculty/'}]}
    assert L.lab_profile_url(pi) == 'https://www.bu.edu/cs/profiles/aene/'
    assert L.lab_profile_url({'lab': {'url': 'https://www.bu.edu/cs/research/'}}) is None
