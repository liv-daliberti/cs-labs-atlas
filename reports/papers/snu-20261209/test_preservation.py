"""Source correction guards must reject real changes to source and scope."""
import copy
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('snu_guard', Path(__file__).with_name('preservation.py'))
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def listing_pair():
    before = dict(pi='권가진', listing=dict(url='https://example.edu/roster', sha256='a' * 64,
                  quote='권가진 연구 부주임, 교수', kind='dept_listing:AIP', year=2025,
                  rank='연구 부주임, 교수', emeritus=False, visiting=False))
    after = copy.deepcopy(before)
    after['listing']['rank'] = 'ladder'
    del after['listing']['emeritus'], after['listing']['visiting']
    return before, after


def test_literal_rank_normalization_keeps_source_calendar_and_quote():
    before, after = listing_pair()
    assert guard.listing_normalization(before, after)


@pytest.mark.parametrize('field,value', [('sha256', 'b' * 64), ('year', 2026),
                                      ('quote', '권가진 교수'), ('emeritus', True), ('visiting', True)])
def test_changed_fact_is_never_rank_normalization(field, value):
    before, after = listing_pair()
    after['listing'][field] = value
    assert not guard.listing_normalization(before, after)


def test_nonladder_rank_cannot_be_promoted():
    before, after = listing_pair()
    before['listing'].update(rank='명예교수', quote='권가진 명예교수')
    after['listing']['quote'] = before['listing']['quote']
    assert not guard.listing_normalization(before, after)


def test_pre_window_exclusion_needs_both_original_publication_records():
    decision = guard._module().read(Path(__file__).with_name('source-corrections.json'))['papers'][0]
    assert decision['reason'] == 'venue_before_window'
    original, pid = decision['original'], decision['pid']
    records = [dict(key=k, type=ty, title=original['title'], year=2014, dois=['10.1109/icdm.2014.78'])
               for k, ty in zip(decision['keys'], ('inproceedings', 'article'))]
    persons, native = {pid: dict(pubs=records)}, {original['pi']: dict(dblp=[pid])}
    assert guard.paper_correction(original, decision, persons, native, {}, {})
    records[1]['year'] = 2016
    assert guard.paper_correction(original, decision, persons, native, {}, {}) is None
    records[1]['year'] = 2014
    records.pop()
    assert guard.paper_correction(original, decision, persons, native, {}, {}) is None


def test_short_abstract_exclusion_needs_exact_doi_length_and_build_classification():
    decision = guard._module().read(Path(__file__).with_name('source-corrections.json'))['papers'][1]
    original, pid = decision['original'], decision['pid']
    key = decision['keys'][0]
    pub = dict(key=key, title=original['title'], year=2024, dois=[original['doi']])
    persons, native = {pid: dict(pubs=[pub])}, {original['pi']: dict(dblp=[pid])}
    sample = dict(pi=original['pi'], oa=original['oa'], doi=original['doi'], type='conference-abstract')
    report = dict(notPaperSamples=dict(conference_abstract=[sample]))
    assert guard.paper_correction(original, decision, persons, native, {key: '614'}, report)
    assert guard.paper_correction(original, decision, persons, native, {key: '614-627'}, report) is None
    assert guard.paper_correction(original, decision, persons, native, {key: '614'}, {}) is None
    pub['dois'] = ['10.1234/another-paper']
    assert guard.paper_correction(original, decision, persons, native, {key: '614'}, report) is None
