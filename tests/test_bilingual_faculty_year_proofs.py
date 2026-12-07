"""Real directory typography must preserve complete names and single-year evidence."""
from collections import Counter

import pytest

from pihier.periods import pi_listings


@pytest.mark.parametrize('name, quote', [
    ('沈锋', '沈\u3000锋'),
    ('李勇', '李\u3000勇'),
])
def test_canonical_chinese_name_matches_literal_directory_spacing(name, quote):
    source = dict(url='https://faculty.example/directory', sha256='a' * 64,
                  observed='2026-12-07', quote=quote, kind='official_department_faculty_listing')
    row = dict(name=name, aliases=[], sources=[source])
    found = pi_listings(row, {}, Counter())
    assert set(found) == {2026}
    assert found[2026]['quote'] == quote
    source['observed'] = '2024-06'
    assert set(pi_listings(row, {}, Counter())) == {2024}
    for unsupported in [name[0], name[-1], name[0] + '某' + name[-1], quote + ' PhD student']:
        source['quote'] = unsupported
        assert pi_listings(row, {}, Counter()) == {}
