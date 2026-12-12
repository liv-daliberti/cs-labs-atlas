"""A native claim needs a complete supported witness, not an arbitrary raw version."""
import copy
from pathlib import Path
import re
import runpy

import pytest


ROOT = Path(__file__).resolve().parents[1]
CHECKER = runpy.run_path(str(ROOT / 'reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py'))
runpy.run_path(str(ROOT / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
from pihier import common, papers, periods  # noqa: E402


def work(date='2016-01-01'):
    return dict(id='https://openalex.org/W1', title='A personally authored ordinary research paper',
                doi='https://doi.org/10.1234/example', type='article', publication_date=date,
                publication_year=int(date[:4]), authorships=[
                    dict(author=dict(id='https://openalex.org/A1', display_name='Alex Example', orcid='0000-identity-1'),
                         raw_author_name='Alex Example', author_position='first', is_corresponding=True,
                         institutions=[dict(id='https://openalex.org/' + common.INST['michigan'], display_name='University of Michigan')],
                         raw_affiliation_strings=['University of Michigan']),
                    dict(author=dict(id='https://openalex.org/A2'), raw_author_name='Co Author', author_position='last')])


def own(w, a):
    return papers._authorship_school_via(w, a, 'https://openalex.org/' + common.INST['michigan'],
                                        re.compile(r'University of Michigan', re.I), school='michigan')


def native(w):
    return dict(title=w['title'], date=w['publication_date'], year=w['publication_year'], dated_by=None,
                type=w['type'], doi='10.1234/example',
                byline=[a['raw_author_name'] for a in w['authorships']],
                authorship=dict(**CHECKER['authorship_projection'](w['authorships'][0]), school_via=own(w, w['authorships'][0])))


def reconcile(row, originals, start='2010', asof='2026-11-28', listing_year=None):
    def evaluate(w, pos, author):
        date, proof = papers.venue_version_date(w, {})
        year = int(date[:4]) if proof else w['publication_year']
        supported = (periods.same_year(date) == listing_year if listing_year is not None
                     else periods.contains(start, None, date, asof) == 'supported')
        return dict(school_via=own(w, author),
                    date_check=dict(checked=True, raw_date=w['publication_date'], replayed_date=date,
                                    replayed_year=year, replayed_dated_by=proof,
                                    **{'pass': (date, year, proof) == (row['date'], row['year'], row['dated_by'])}),
                    appointment_check=dict(checked=True, failures=[] if supported else ['date outside exact appointment proof'],
                                           **{'pass': supported}))
    return CHECKER['reconcile_source_witnesses'](row, originals, evaluate)


def sweep(w, ordinal=0):
    return dict(year=w['publication_year'], page=1, ordinal_in_page=ordinal, compressed_sha256='fixed-page'), w


def test_location_only_pi_cache_copy_is_retained_but_stock_sweep_takes_precedence():
    w = work()
    cache = dict(copy.deepcopy(w), locations=[dict(landing_page_url='https://example.com/later-location')])
    originals = [sweep(w), (dict(kind='pi_works', source='explicit-cache', work=w['id']), cache)]
    before = copy.deepcopy(originals)
    result = reconcile(native(w), originals)
    assert not result['failures']
    assert len(result['raw_source_versions']) == len(result['source_records']) == 2
    assert result['source_records'][1]['nonselected_reasons'] == ['stock pi-works source suppressed by an exact sweep hit']
    assert originals == before


@pytest.mark.parametrize('label,old_date,new_date,asof,listing_year', [
    ('Julia2016', '2016-01-01', '2018-02-26', '2026-11-28', 2016),
    ('Izak2018', '2018-01-01', '2024-12-02', '2024-04-30', None),
])
def test_older_supported_claim_is_selected_in_either_source_order(label, old_date, new_date, asof, listing_year):
    older, newer = work(old_date), work(new_date)
    row = native(older)
    for originals in [[sweep(older), sweep(newer, 1)], [sweep(newer, 1), sweep(older)]]:
        result = reconcile(row, originals, asof=asof, listing_year=listing_year)
        assert not result['failures'], label
        rejected = next(r for r in result['source_records'] if r['raw_publication_date'] == new_date)
        assert not rejected['eligible_complete_witness']
        assert any('date/year/dated_by' in r for r in rejected['nonselected_reasons'])
        assert any('appointment' in r for r in rejected['nonselected_reasons'])
        assert len(result['raw_source_versions']) == 2


def test_wrong_date_cannot_be_rescued_by_cache_if_sweep_already_supplied_exact_tuple():
    older, newer = work(), work('2019-01-01')
    result = reconcile(native(newer), [sweep(older), (dict(kind='pi_works'), newer)])
    assert result['failures'] and result['supported_identity_groups'] == 0
    assert len(result['source_records']) == 2


@pytest.mark.parametrize('conflict', ['provider_id', 'orcid', 'full_given_name', 'coauthor_name', 'byline_order'])
def test_conflicting_supported_identity_or_full_byline_never_collapses(conflict):
    original = work()
    other = copy.deepcopy(original)
    if conflict == 'provider_id':
        other['authorships'][0]['author']['id'] = 'https://openalex.org/ANAMESAKE'
    elif conflict == 'orcid':
        other['authorships'][0]['author']['orcid'] = '0000-conflicting-person'
    elif conflict == 'full_given_name':
        other['authorships'][0]['raw_author_name'] = 'Another Example'
    elif conflict == 'coauthor_name':
        other['authorships'][1]['raw_author_name'] = 'Different Coauthor'
    else:
        other['authorships'].reverse()
    result = reconcile(native(original), [sweep(original), sweep(other, 1)])
    assert result['supported_identity_groups'] == 2
    assert result['failures']
    assert len(result['raw_source_versions']) == 2


def test_equivalent_provider_positions_keep_every_annotation_and_position():
    w = work()
    duplicate = copy.deepcopy(w['authorships'][0])
    duplicate.update(author_position='last', is_corresponding=False)
    w['authorships'].append(duplicate)
    result = reconcile(native(w), [sweep(w)])
    assert not result['failures']
    assert result['supported_positions'] == [0, 2]
    assert result['exact_native_projection_positions'] == [0]
    assert len(result['raw_source_versions'][0]['raw_authorship_positions']) == 3


def test_equal_name_positions_without_provider_ids_stay_distinct():
    w = work()
    w['authorships'][0]['author'].pop('id')
    w['authorships'].append(copy.deepcopy(w['authorships'][0]))
    result = reconcile(native(w), [sweep(w)])
    assert result['supported_identity_groups'] == 2
    assert result['failures']
