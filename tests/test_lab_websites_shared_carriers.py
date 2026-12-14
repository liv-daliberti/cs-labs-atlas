"""Actual UChicago shared carriers do not imply a separately owned school lab."""
import pytest

import lab_websites as W


@pytest.mark.parametrize('url', [
    'https://faculty.chicagobooth.edu/jean-pierre-dube',
    'https://faculty.chicagobooth.edu/levi-devalve',
    'https://voices.uchicago.edu/amyward/',
    'https://voices.uchicago.edu/bradleyshapiro/',
])
def test_shared_faculty_or_blog_host_alone_is_a_homepage(url):
    assert W.site_kind(url, domains=['uchicago.edu', 'chicagobooth.edu']) == 'pi_homepage'


@pytest.mark.parametrize('url', [
    'https://faculty.chicagobooth.edu/jean-pierre-dube',
    'https://voices.uchicago.edu/willett/',
])
def test_shared_carrier_still_recognizes_actual_owned_group_evidence(url):
    domains = ['uchicago.edu', 'chicagobooth.edu']
    assert W.site_kind(url, 'Research Group', domains=domains) == 'lab_site'
    assert W.site_kind(url, domains=domains, lists_members=True) == 'lab_site'


def test_personal_path_precedence_and_dedicated_school_hosts_are_preserved():
    domains = ['uchicago.edu', 'ttic.edu']
    assert W.site_kind('https://people.cs.uchicago.edu/~ftchong/', 'Research Group',
                       domains=domains, lists_members=True) == 'pi_homepage'
    assert W.site_kind('https://shiry.ttic.edu/', domains=domains) == 'lab_site'
    assert W.site_kind('http://rand.cs.uchicago.edu/', domains=domains) == 'lab_site'
