"""Native faculty grouping respects the whole given name and ambiguous initials."""
from collections import Counter
from itertools import permutations

import pytest

from pihier.census import merge_census_rows


def groups(names, **fields):
    rows = [dict(name=name, is_pi=True, **fields) for name in names]
    return merge_census_rows(rows, {}, Counter())[0]


@pytest.mark.parametrize('names', [
    ('Hyun-Sik Kim', 'Hyun Uk Kim'),
    ('Chang-Ock Lee', 'Chang Hee Lee'),
    ('Chang Hee Lee', 'Chang Hun Lee'),
    ('Hyun Woo Kim', 'Hyun Wook Kim'),
    ('John Robert Smith', 'John Richard Smith'),
    ('Min H. Kim', 'Min-Soo Kim'),
    ('Chang Lee', 'Chang Hee Lee'),
])
def test_conflicting_given_names_stay_distinct_in_either_order(names):
    for order in permutations(names):
        assert len(groups(order)) == 2


@pytest.mark.parametrize('names', [
    ('Hyun-Uk Kim', 'Hyun Uk Kim', 'Hyunuk Kim'),
    ('Chang-Hee Lee', 'Chang Hee Lee', 'Changhee Lee'),
    ('Dan Klein', 'Daniel Klein'),
    ('Robert Michael Smith', 'Bob Michael Smith'),
    ('Robert M. Smith', 'Bob Michael Smith'),
    ('John Smith', 'John Robert Smith'),
])
def test_compatible_spelling_and_nickname_variants_are_preserved(names):
    for order in permutations(names):
        assert len(groups(order)) == 1


@pytest.mark.parametrize('names', [
    ('Chang H. Lee', 'Chang Hee Lee', 'Chang Hun Lee'),
    ('John R. Smith', 'John Robert Smith', 'John Richard Smith'),
    ('John Smith', 'John Robert Smith', 'John Richard Smith'),
    ('Hyun Kim', 'Hyun-Sik Kim', 'Hyun Uk Kim'),
    ('Chang Lee', 'Chang-Ock Lee', 'Chang Hee Lee'),
    ('H. Kim', 'H. S. Kim', 'H. U. Kim'),
    ('Robert Jones', 'Robert Jones Jr.', 'Robert Jones Sr.'),
])
def test_ambiguous_initial_or_omission_cannot_bridge_two_full_names(names):
    for order in permutations(names):
        assert len(groups(order)) == 3


def test_reviewed_strong_identifier_still_joins_owned_name_variants():
    for order in permutations(['John Robert Smith', 'A Different Name']):
        assert len(groups(order, dblp=['source-reviewed-person'])) == 1


def test_explicit_source_review_still_has_authority_over_name_only_matching():
    rows = [dict(name=n, is_pi=True) for n in ['Chang-Ock Lee', 'Chang Hee Lee']]
    review = dict(canonical='Chang Hee Lee', aliases=['Chang-Ock Lee'],
                  reviewed_by='independent-reviewer', why='Synthetic explicit owned alias fixture.',
                  evidence=[dict(url='https://university.example/person', sha256='a' * 64,
                                 quote='The source explicitly identifies both names.')])
    for order in permutations(rows):
        assert len(merge_census_rows(order, {}, Counter(), [review])[0]) == 1
