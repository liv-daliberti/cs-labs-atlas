"""Literal rule precedence: RFC9309 section2.2.2, with strict policy controls.

https://www.rfc-editor.org/rfc/rfc9309.html#section-2.2.2
The captured Scholar rules allowed an exact user page after a shorter Disallow;
urllib's first-rule matching incorrectly rejected it. Tests never use network.
"""
import itertools

import pytest

import school_web as W


# Exact robots body retained by the strict HIT source collector on 2026-12-10.
SCHOLAR = """User-agent: *
Disallow: /search
Disallow: /index.html
Disallow: /scholar
Disallow: /citations?
Allow: /citations?user=
Disallow: /citations?*cstart=
Disallow: /citations?user=*%40
Disallow: /citations?user=*@
Allow: /citations?view_op=list_classic_articles
Allow: /citations?view_op=mandates_leaderboard
Allow: /citations?view_op=metrics_intro
Allow: /citations?view_op=new_profile
Allow: /citations?view_op=sitemap
Allow: /citations?view_op=top_venues

User-agent: Twitterbot
Disallow:

User-agent: facebookexternalhit
Disallow:

User-agent: PetalBot
Disallow: /
"""


def test_retained_scholar_user_rule_overrides_shorter_query_denial():
    url = 'https://scholar.google.com/citations?user=fixture&hl=zh-CN'
    assert W.robots_decision(200, SCHOLAR, url)[:2] == (True, True)


@pytest.mark.parametrize('path', [
    '/search?q=fixture', '/scholar?q=fixture', '/citations?view_op=search_authors',
    '/citations?user=fixture&cstart=20', '/citations?user=fixture%40example.edu',
    '/citations?user=fixture@example.edu',
])
def test_retained_scholar_disallowed_paths_stay_closed(path):
    assert W.robots_decision(200, SCHOLAR, 'https://scholar.google.com' + path)[:2] == (False, False)


@pytest.mark.parametrize('rules', list(itertools.permutations([
    'Allow: /', 'Disallow: /people/', 'Allow: /people/public/',
])))
def test_nested_prefix_rules_use_specificity_in_either_direction(rules):
    body = 'User-agent: *\n' + '\n'.join(rules)
    assert W.robots_decision(200, body, '/people/public/cv')[:2] == (True, True)
    assert W.robots_decision(200, body, '/people/private/cv')[:2] == (False, False)
    assert W.robots_decision(200, body, '/research/')[:2] == (True, True)


@pytest.mark.parametrize('rules', [
    'Disallow: /people/\nAllow: /people/',
    'Allow: /people/\nDisallow: /people/',
])
def test_allow_wins_equivalent_prefix_tie_regardless_of_file_order(rules):
    assert W.robots_decision(200, 'User-agent: *\n' + rules, '/people/person')[:2] == (True, True)


@pytest.mark.parametrize('agent', W.AI_AGENTS)
def test_wildcard_group_allow_cannot_override_named_ai_optout(agent):
    body = SCHOLAR + f'\nUser-agent: {agent}\nDisallow: /\n'
    ours, ai, _ = W.robots_decision(200, body, 'https://scholar.google.com/citations?user=fixture')
    assert ours and not ai


def test_named_ai_specific_denial_wins_over_its_own_shorter_allow():
    body = 'User-agent: *\nAllow: /\n\nUser-agent: claudebot\nAllow: /\nDisallow: /people/\nCrawl-delay: 13\n'
    assert W.robots_decision(200, body, '/people/person') == (True, False, 13.0)


def test_literal_precedence_keeps_existing_uri_normalization_and_case():
    body = 'User-agent: *\nAllow: /\nDisallow: /private/\n'
    assert W.robots_decision(200, body, 'https://x.edu/%70rivate/person')[:2] == (False, False)
    assert W.robots_decision(200, body, 'https://x.edu/Private/person')[:2] == (True, True)


def test_wildcard_pdf_guard_still_applies_after_literal_rule_ordering():
    body = 'User-agent: *\nAllow: /\nDisallow: /*.pdf$\n'
    assert W.robots_decision(200, body, 'https://x.edu/people/cv.pdf')[:2] == (False, False)
    assert W.robots_decision(200, body, 'https://x.edu/people/profile')[:2] == (True, True)
