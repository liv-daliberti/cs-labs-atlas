import pytest

import role_observations as R


def entry(quote='2022年至今，担任中科院自动化所复杂系统认知与决策重点实验室PI组长'):
    return dict(name='张铁林', role='PI组长', quote=quote, observed='2026-12-15T08:41:00',
        source_role_observation_point='2022', dated_role_observation=dict(kind='explicit_role_start',
            date='2022', precision='year', date_quote='2022年'))


def test_complete_literal_Chinese_year_observes_one_role_endpoint():
    e = entry()
    assert R.validate(e) == e['dated_role_observation']
    assert R._literal_date('2022年', role_endpoint=True) == '2022'
    assert R._literal_date('2022年') is None
    assert not any(k in e['dated_role_observation'] for k in ('start', 'end', 'start_quote', 'end_quote'))


@pytest.mark.parametrize('prefix', ['1', '9'])
def test_no_five_digit_year_substring(prefix):
    with pytest.raises(SystemExit): R.validate(entry(prefix + '2022年，担任PI组长'))


@pytest.mark.parametrize('following', ['1月', '12月', ' 12月', '三月', ' 十二月', '〇三月', '月', '日',
    '３月', ' ３月', '٣月', ' ٣月', '正月', '正 月', '腊月', '臘月', '冬月'])
def test_year_cannot_be_clipped_from_more_precise_source_date(following):
    with pytest.raises(SystemExit): R.validate(entry('2022年' + following + '担任PI组长'))


@pytest.mark.parametrize('change', ['ASCIIclip', 'wrong_year', 'precision', 'publication', 'snapshot',
    'supervision', 'separate_witness', 'interval', 'future', 'outside_window'])
def test_no_other_date_mode_precision_or_interval_inference(change):
    e = entry()
    p = e['dated_role_observation']
    if change == 'ASCIIclip': p['date_quote'] = '2022'
    elif change == 'wrong_year': p['date'] = e['source_role_observation_point'] = '2021'
    elif change == 'precision': p['precision'] = 'month'
    elif change == 'publication': p['kind'] = 'publication'
    elif change == 'snapshot': p['kind'] = 'institutional_snapshot'
    elif change == 'supervision': p['kind'] = 'explicit_research_supervision_record'
    elif change == 'separate_witness': p['date_evidence_quote'] = e['quote']
    elif change == 'interval': e['historical_appointment'] = dict(start='2022', end='2026')
    else:
        year = '2027' if change == 'future' else '2015'
        p['date'] = e['source_role_observation_point'] = year
        p['date_quote'] = year + '年'; e['quote'] = year + '年至今，担任PI组长'
    with pytest.raises(SystemExit): R.validate(e, original_texts=[e['quote']])


def test_end_point_can_follow_Chinese_year_suffix_without_inventing_start():
    e = entry('2022年结束PI组长任职')
    e['dated_role_observation']['kind'] = 'explicit_role_end'
    assert R.validate(e)['date'] == '2022'
    assert R._literal_date('2022年3月', role_endpoint=True) == '2022-03'


@pytest.mark.parametrize('month', ['３', '٣'])
def test_complete_Unicode_month_keeps_its_actual_month_precision(month):
    e = entry('2022年' + month + '月，担任PI组长')
    e['source_role_observation_point'] = '2022-03'
    e['dated_role_observation'].update(date='2022-03', precision='month', date_quote='2022年' + month + '月')
    assert R.validate(e)['date'] == '2022-03'


def test_ordinary_Chinese_role_word_after_year_is_not_a_month():
    assert R.validate(entry('2022年正式担任PI组长'))['date'] == '2022'
