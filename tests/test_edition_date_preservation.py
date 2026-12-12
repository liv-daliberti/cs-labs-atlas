"""Edition folding must retain existing date precision through all three routes."""
import copy
from collections import Counter

import pytest

from pihier import papers, reviewed_claims


def row(oa, date='2018-01-04'):
    value = dict(pi='Ada Lovelace', oa=oa, work=None, doi='10.9/paper',
                 title='A Complete Research Article', year=2018, venue='Research Journal',
                 type='article', byline=['Ada Lovelace'], byline_school=['Ada Lovelace'])
    if date is not None:
        value['date'] = date
    return value


@pytest.mark.parametrize('route', ['eligible_record', 'legacy_duplicate', 'reviewed_join'])
@pytest.mark.parametrize('date', ['2018-01-04', '2018-01', '2018', None])
def test_all_folding_routes_keep_the_existing_date_without_inventing_precision(route, date):
    target, source = row('https://openalex.org/W1', '2018-01-01'), row('https://openalex.org/W2', date)
    before = copy.deepcopy((target, source))
    if route == 'reviewed_join':
        result = reviewed_claims._joined(target, source)
    else:
        inputs = [dict(target, _dups=[source])] if route == 'legacy_duplicate' else [target, source]
        result = papers.merge_editions(inputs, Counter(), preferred=lambda group: group[0])[0]
    assert (target, source) == before
    assert result['date'] == '2018-01-01'
    assert result['editions'][0]['oa'] == source['oa']
    if date is None:
        assert 'date' not in result['editions'][0]
    else:
        assert result['editions'][0]['date'] == date
