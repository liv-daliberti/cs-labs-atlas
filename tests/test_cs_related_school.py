import pytest

import cs_related_school as C


def test_faculty_title_does_not_cross_named_doctor_entry():
    pages = [('DPMMS', 'source', 'sha', '20250101',
              'Imre Leader Dr Kaisey Mandel Dr Stuart Martin Professor of Mathematics '
              'Chao Li Professor of Mathematics')]
    assert C.faculty_evidence(pages, ['Imre Leader']) == []
    assert C.faculty_evidence(pages, ['Chao Li'])[0]['ladder']


def test_faculty_title_does_not_cross_next_professor_prefix():
    pages = [('DPMMS', 'source', 'sha', '20200809',
              'Dr Chao Li Professor Benedikt Loewe Miss Giulia Luoni')]
    assert C.faculty_evidence(pages, ['Chao Li']) == []


def test_explicit_professor_role_still_supplies_evidence():
    pages = [('DPMMS', 'source', 'sha', '20200809',
              'Po-Ling Loh Professor of Statistics')]
    assert C.faculty_evidence(pages, ['Po-Ling Loh'])[0]['quote'] == 'Po-Ling Loh Professor of Statistics'


def test_qualified_role_is_not_mistaken_for_a_next_person_prefix():
    pages = [('AE', 'source', 'sha', '20200809',
              'Karen M Feigh Associate Professor Knight-419 View Full Profile')]
    assert C.faculty_evidence(pages, ['Karen M. Feigh'])[0]['ladder']


def research_review(monkeypatch, tmp_path, *, own=True, appointment=True, source='dblp_affiliation',
                    bad_quote=False, legacy=False, share_result=None, rank='research', kind='own_group', unit='CS',
                    historical=None, period_review='matching', period_text='2010-2021: Professor at University of Cambridge.',
                    candidate_review=None, scope_evidence='valid', extra_candidate=False, research_students=None,
                    project_basis=None):
    import hashlib
    import json
    import sqlite3
    import zlib

    name = 'Avery Scientist'
    url = 'https://school.example/avery'
    title = {'ladder': 'Professor', 'research': 'Research Professor', 'teaching': 'Teaching Professor',
             'lecturer': 'Lecturer', 'adjunct': 'Adjunct Professor', 'visiting': 'Visiting Professor',
             'courtesy': 'Courtesy Professor', 'emeritus': 'Professor Emeritus', 'other': 'Research Assistant'}[rank]
    html = (f'<h1>Avery Scientist</h1><p>{title}</p><p>{period_text}</p><p>I lead the Example Research Group.</p>'
            '<p>I study information policy and digital society.</p><p>First identity publication.</p><p>Second identity publication.</p>'
            + (f'<p>{project_basis["quote"]}</p>' if project_basis else '')).encode()
    sha = hashlib.sha256(html).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text, capture_url text, http_status integer, raw_zlib blob)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob, status integer default 200)')
    db.execute('insert into live (url,sha256,raw_zlib) values (?,?,?)', (url, sha, zlib.compress(html)))
    role = dict(name=name, unit='CS', url=url, sha256=sha, quote=f'Avery Scientist {title}',
                observed='20261115', ladder=rank == 'ladder', appointment_rank=rank)
    if historical is not None:
        role.update(historical_appointment=historical, quote=f'Avery Scientist {title} {period_text}')
    basis = dict(pi=name, kind=kind, stage2_review=True, unit=unit, url=url, sha256=sha,
                 quote='I lead the Example Research Group.', role=title,
                 observed='20261115', appointment_rank=rank)
    if project_basis:
        basis.update(project_basis)
    if research_students is not None:
        basis['research_student_supervision'] = [dict(url=url, sha256=sha, observed='20261115', **student)
                                                for student in research_students]
    if bad_quote:
        basis['quote'] = 'I lead a nonexistent lab.'
    if legacy:
        basis = dict(pi=name, kind='own_group', url=url, sha256=sha, quote=basis['quote'])
    pid = 'https://dblp.org/pid/avery/scientist'
    candidate = dict(name=name, aliases=[], source=source, dblp=pid,
                     openalex=['https://openalex.org/A100'])
    if candidate_review is not None:
        role.update(reviewed_by='test reviewer', reviewed_on='2026-11-16', candidate_review=dict(candidate_review))
        role['candidate_review'].setdefault('identity_evidence', [dict(url=url, sha256=sha,
            observed='20261115', quote='First identity publication.')])
        if scope_evidence != 'missing':
            role['scope_evidence'] = dict(url=url if scope_evidence != 'bad_url' else 'https://other.example/avery',
                sha256=sha if scope_evidence != 'bad_hash' else '0' * 64,
                observed='20261115', quote='I study information policy and digital society.' if scope_evidence != 'bad_quote' else 'An absent claim.')
            if scope_evidence == 'blank_quote':
                role['scope_evidence']['quote'] = '   '
        if scope_evidence == 'bad_status':
            db.execute('update live set status=403')
    candidates = [candidate]
    hand_rows = [role] if appointment else []
    if extra_candidate:
        candidates.append(dict(candidate, dblp='https://dblp.org/pid/another/scientist'))
        if extra_candidate == 'unrelated':
            candidates[-1]['name'] = 'Another Scientist'
        if extra_candidate in ('complete', 'shared_identity'):
            other = json.loads(json.dumps(role))
            other['candidate_review']['ids'] = ['https://dblp.org/pid/another/scientist']
            if extra_candidate == 'complete':
                other['candidate_review']['identity_evidence'][0]['quote'] = 'Second identity publication.'
            hand_rows.append(other)
    files = {
        'cs-related-candidates.json': candidates,
        'dblp-affiliated.json': {'persons': [dict(pid=pid, n_window=10,
                                                affiliations=[{'text': 'University of Cambridge'}])]},
        'census-faculty.json': {'faculty': []},
        'cs-related-hand.json': hand_rows,
        'pi-basis-evidence.json': [basis] if own else [],
    }
    for filename, obj in files.items():
        (tmp_path / filename).write_text(json.dumps(obj))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {'cs_related': {}, 'census': {}})
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    periods = [dict(start=(historical or {}).get('start', '2010'), end=(historical or {}).get('end', '2021'),
                    datePrecision={4: 'year', 7: 'month', 10: 'day'}[len((historical or {}).get('start', '2010'))], evidence=[dict(url=url, sha256=sha, quote=role['quote'])])]
    if historical and historical.get('start') and historical.get('end') and len(historical['start']) != len(historical['end']):
        periods[0]['endPrecision'] = {4: 'year', 7: 'month', 10: 'day'}[len(historical['end'])]
    if period_review == 'missing':
        periods = []
    elif period_review == 'different_bounds':
        periods[0]['end'] = '2022'
    elif period_review == 'other_source':
        periods[0]['evidence'][0]['sha256'] = '0' * 64
    elif period_review == 'different_end_precision':
        periods[0]['endPrecision'] = 'year'
    elif period_review == 'missing_end_precision':
        periods[0].pop('endPrecision', None)
    monkeypatch.setattr(C.CO, 'section', lambda key: {name: {'periods': periods}})
    monkeypatch.setattr(C, 'oa_stats', lambda key: {'present': True} if share_result else {})
    if share_result:
        monkeypatch.setattr(C, 'share_test', lambda *args: dict(
            result=share_result, ids=candidate['openalex'], school_works=10, dblp_indexed=1, share=0.1, first_listing_year=args[3]))
    C.review('cambridge')
    return (json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0],
            json.loads((tmp_path / 'census-additions.json').read_text()))


def test_literal_year_slash_month_keeps_exact_historical_appointment_bounds(monkeypatch, tmp_path):
    bounds = dict(start='2012-07', end='2018-06', start_quote='2012/07', end_quote='2018/06')
    decision, additions = research_review(monkeypatch, tmp_path, rank='adjunct', historical=bounds,
        period_text='2012/07–2018/06: Adjunct Professor at University of Cambridge.')
    assert decision['decision'] == 'accepted'
    actual = decision['faculty_evidence'][0]['historical_appointment']
    assert actual['start'] == '2012-07' and actual['end'] == '2018-06'
    assert additions[0]['years_listed'] == decision['years_listed'] == []


def test_year_slash_month_does_not_invent_unstated_month_precision(monkeypatch, tmp_path):
    bounds = dict(start='2012-07', end='2018-06', start_quote='2012/7', end_quote='2018/06')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, rank='adjunct', historical=bounds,
            period_text='2012/7–2018/06: Adjunct Professor at University of Cambridge.')


@pytest.mark.parametrize('literal_start,start', [('2015.3', '2015-03'), ('2017.02', '2017-02')])
def test_literal_dot_month_history_does_not_create_a_current_listing(monkeypatch, tmp_path, literal_start, start):
    bounds = dict(start=start, end='2018-11', start_quote=literal_start, end_quote='2018.11')
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text=f'{literal_start} -- 2018.11: Assistant Professor at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start=start, end='2018-11')
    assert additions[0]['years_listed'] == decision['years_listed'] == []
    assert additions[0]['sources'][0]['kind'] == 'historical_appointment:CS'


def test_dot_month_history_rejects_a_different_month(monkeypatch, tmp_path):
    bounds = dict(start='2015-04', end='2018-11', start_quote='2015.3', end_quote='2018.11')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='2015.3 -- 2018.11: Assistant Professor at University of Cambridge.')


def test_source_stated_day_bounds_preserve_the_former_faculty_period(monkeypatch, tmp_path):
    bounds = dict(start='2013-07-01', end='2018-08-31', start_quote='July 1, 2013', end_quote='August 31, 2018')
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='July 1, 2013 to August 31, 2018: Assistant Professor at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2013-07-01', end='2018-08-31')
    assert additions[0]['years_listed'] == decision['years_listed'] == []


def test_historical_day_precision_cannot_be_inferred_from_months(monkeypatch, tmp_path):
    bounds = dict(start='2013-07-01', end='2018-08-31', start_quote='July 2013', end_quote='August 2018')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='July 2013 to August 2018: Assistant Professor at University of Cambridge.')


@pytest.mark.parametrize('start_literal,end_literal', [('1 Sep 2004', '1 Sep 2020'),
                                                       ('1 September 2004', '1 Sept. 2020')])
def test_day_first_english_source_preserves_exact_closed_days(monkeypatch, tmp_path, start_literal, end_literal):
    bounds = dict(start='2004-09-01', end='2020-09-01', start_quote=start_literal, end_quote=end_literal)
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text=f'{start_literal} - {end_literal}: Reader at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2004-09-01', end='2020-09-01')
    assert additions[0]['years_listed'] == []


@pytest.mark.parametrize('end', ['2020-09-02', '2020-09-30'])
def test_day_first_literal_cannot_authorize_a_different_or_month_end_day(monkeypatch, tmp_path, end):
    bounds = dict(start='2004-09-01', end=end, start_quote='1 Sep 2004', end_quote='1 Sep 2020')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='1 Sep 2004 - 1 Sep 2020: Reader at University of Cambridge.')


def test_day_first_date_can_follow_a_joined_dom_country_label(monkeypatch, tmp_path):
    bounds = dict(start='2004-09-01', end='2020-09-01', start_quote='1 Sep 2004', end_quote='1 Sep 2020')
    decision, _ = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='Reader at University of Cambridge, United Kingdom1 Sep 2004 - 1 Sep 2020')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2004-09-01', end='2020-09-01')


def test_day_first_date_cannot_match_the_suffix_of_another_day(monkeypatch, tmp_path):
    bounds = dict(start='2004-09-01', end='2020-09-01', start_quote='1 Sep 2004', end_quote='1 Sep 2020')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='United Kingdom11 Sep 2004 - 1 Sep 2020: Reader at University of Cambridge.')


def test_historical_day_keeps_publication_date_when_update_date_is_adjacent(monkeypatch, tmp_path):
    bounds = dict(start='2018-03-02', end='2018-03-02',
                  start_quote='March 2, 2018', end_quote='March 2, 2018')
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='March 2, 2018January 7, 2025: Professor at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2018-03-02', end='2018-03-02')
    assert additions[0]['pi_basis']['historical_appointment'] == dict(start='2018-03-02', end='2018-03-02')


def test_historical_day_first_english_date_keeps_exact_precision(monkeypatch, tmp_path):
    bounds = dict(start='2022-06-30', end='2022-06-30',
                  start_quote='30 June 2022', end_quote='30 June 2022')
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='As of 30 June 2022: Professor at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2022-06-30', end='2022-06-30')
    assert additions[0]['pi_basis']['historical_appointment'] == dict(start='2022-06-30', end='2022-06-30')


@pytest.mark.parametrize('source_date', ['130 June 2022', '30 June 20220', '30 June 2022ish', '29 June 2022', 'June 2022'])
def test_historical_day_first_date_cannot_match_other_boundaries_or_invent_a_day(monkeypatch, tmp_path, source_date):
    bounds = dict(start='2022-06-30', end='2022-06-30',
                  start_quote='30 June 2022', end_quote='30 June 2022')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text=f'As of {source_date}: Professor at University of Cambridge.')


@pytest.mark.parametrize('suffix', ['ish', '0', 'JanuaryData', 'January 7, 20250'])
def test_historical_day_still_rejects_suffixes_that_are_not_a_second_date(monkeypatch, tmp_path, suffix):
    bounds = dict(start='2018-03-02', end='2018-03-02',
                  start_quote='March 2, 2018', end_quote='March 2, 2018')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text=f'March 2, 2018{suffix}: Professor at University of Cambridge.')


@pytest.mark.parametrize('invalid', [None, 'participant', 'grant_month', 'overlap_year', 'no_faculty_overlap'])
def test_independent_research_project_keeps_grant_and_faculty_periods_separate(monkeypatch, tmp_path, invalid):
    project = dict(project_identifier='R123',
        quote='I was the principal investigator of project R123 funded by a research foundation, from Jan 2017 to Dec 2019.',
        source_asserted_grant_period=dict(start='2017-01', end='2019-12', datePrecision='month',
                                          start_quote='Jan 2017', end_quote='Dec 2019'),
        appointment_overlap_supported_years=[2017])
    faculty_end = '2017'
    if invalid == 'participant':
        project['quote'] = project['quote'].replace('the principal investigator', 'a participant')
    elif invalid == 'grant_month':
        project['source_asserted_grant_period']['start'] = '2017-02'
    elif invalid == 'overlap_year':
        project['appointment_overlap_supported_years'] = [2018]
    elif invalid == 'no_faculty_overlap':
        faculty_end = '2016'
    def run():
        return research_review(monkeypatch, tmp_path, kind='independent_project_pi',
            historical=dict(start='2015', end=faculty_end),
            period_text=f'2015–{faculty_end}: Research Professor at University of Cambridge.',
            project_basis=project)
    if invalid:
        with pytest.raises(SystemExit, match='independent_project_pi'):
            run()
        return
    decision, additions = run()
    assert decision['decision'] == 'accepted'
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2015', end='2017')
    basis = additions[0]['pi_basis']
    assert basis['kind'] == 'independent_project_pi'
    assert basis['source_asserted_grant_period']['end'] == '2019-12'
    assert basis['appointment_overlap_supported_years'] == [2017]
    assert 'historical_appointment' not in basis


def test_research_pi_needs_both_appointment_and_source_checked_own_group(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path)
    assert decision['decision'] == 'accepted'
    assert additions[0]['rank'] == 'research'
    assert additions[0]['pi_basis']['kind'] == 'own_group'
    assert additions[0]['pi_basis']['quote'] == 'I lead the Example Research Group.'
    assert 'Research Professor' in additions[0]['title_as_listed']


def test_research_title_alone_does_not_make_a_pi(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False)
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def test_owned_group_does_not_replace_an_appointment(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, appointment=False)
    assert decision['decision'] == 'pending_source_coverage'
    assert additions == []


def test_own_group_quote_must_be_in_saved_source(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='pi-basis-evidence.json: the quote'):
        research_review(monkeypatch, tmp_path, bad_quote=True)


def test_research_pi_still_needs_computing_share(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, source='openalex_rule',
                                         share_result='not_computing')
    assert decision['decision'] == 'faculty_not_computing'
    assert additions == []


def test_research_pi_waits_for_missing_openalex_share(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, source='openalex_rule')
    assert decision['decision'] == 'pending_openalex'
    assert additions == []


def test_legacy_full_census_group_review_does_not_opt_in_to_stage2(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, legacy=True)
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def test_teaching_pi_keeps_its_reviewed_advising_basis(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, rank='teaching', kind='advises_phd')
    assert decision['decision'] == 'accepted'
    assert additions[0]['rank'] == 'teaching'
    assert additions[0]['pi_basis']['kind'] == 'advises_phd'


def test_group_review_from_another_unit_does_not_supply_this_appointment(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, unit='OTHER')
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def test_historical_professorship_preserves_observation_without_inventing_current_listing(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder',
                                         historical={'start': '2010', 'end': '2021'})
    assert decision['decision'] == 'accepted'
    assert decision['years_listed'] == []
    assert additions[0]['years_listed'] == []
    assert additions[0]['sources'][0]['observed'] == '20261115'
    assert additions[0]['sources'][0]['kind'] == 'historical_appointment:CS'
    assert additions[0]['pi_basis']['historical_appointment'] == {'start': '2010', 'end': '2021'}


def test_historical_appointment_requires_native_builders_reviewed_period(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='matching source-bound reviewed census period'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder',
                        historical={'start': '2010', 'end': '2021'}, period_review='missing')


def test_historical_appointment_rejects_different_reviewed_end(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='matching source-bound reviewed census period'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder',
                        historical={'start': '2010', 'end': '2021'}, period_review='different_bounds')


def test_historical_appointment_rejects_unbound_period_source(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='matching source-bound reviewed census period'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder',
                        historical={'start': '2010', 'end': '2021'}, period_review='other_source')


def test_historical_appointment_cannot_invent_a_start_absent_from_quote(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical={'start': '2012', 'end': '2021'})


def test_historical_appointment_rejects_reversed_years(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='chronological order'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical={'start': '2021', 'end': '2010'})


def test_historical_appointment_outside_window_cannot_admit_pi(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='overlap 2016'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical={'start': '2000', 'end': '2010'})


def test_historical_appointment_cannot_treat_a_future_end_as_observed(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='cannot end after its source observation'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical={'start': '2010', 'end': '2030'})


def test_historical_appointment_requires_explicit_year_boundaries(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='explicit start/end years'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical={'start': '2010', 'end': None})


def test_historical_research_appointment_does_not_replace_independent_pi_basis(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False,
                                         historical={'start': '2010', 'end': '2021'})
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def test_historical_research_pi_preserves_rank_and_does_not_create_current_listing(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path,
                                         historical={'start': '2010', 'end': '2021'})
    assert decision['decision'] == 'accepted'
    assert additions[0]['rank'] == 'research'
    assert additions[0]['pi_basis']['kind'] == 'own_group'
    assert additions[0]['years_listed'] == decision['years_listed'] == []
    assert additions[0]['sources'][0]['kind'] == 'historical_appointment:CS'


def test_historical_months_bind_literal_dates_and_native_period(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, share_result='computing',
        historical={'start': '2016-01', 'end': '2018-09', 'start_quote': '01/2016', 'end_quote': '09/2018'},
        period_text='01/2016 - 09/2018 Research Associate at University of Cambridge.')
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['openalex_share']['first_listing_year'] == 2016
    assert decision['years_listed'] == []
    assert additions[0]['rank'] == 'research'


@pytest.mark.parametrize('start_text,end_text,start,end', [
    ('8/2022', '8/2023', '2022-08', '2023-08'),
    ('12/2019', '7/2022', '2019-12', '2022-07'),
])
def test_single_digit_months_preserve_literal_historical_bounds(monkeypatch, tmp_path, start_text, end_text, start, end):
    decision, additions = research_review(monkeypatch, tmp_path, share_result='computing',
        historical={'start': start, 'end': end, 'start_quote': start_text, 'end_quote': end_text},
        period_text=f'{start_text}-{end_text} Research Associate at University of Cambridge.')
    assert decision['decision'] == 'accepted'
    assert decision['faculty_evidence'][0]['historical_appointment'] == {'start': start, 'end': end}
    assert additions[0]['years_listed'] == []
    assert additions[0]['rank'] == 'research'


@pytest.mark.parametrize('source_start', ['08/2022', '18/2022'])
def test_single_digit_month_literal_must_be_present_in_full(monkeypatch, tmp_path, source_start):
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2022-08', 'end': '2023-08', 'start_quote': '8/2022', 'end_quote': '8/2023'},
            period_text=f'{source_start}-8/2023 Research Associate at University of Cambridge.')


def test_historical_month_cannot_be_invented_from_a_year(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2010-01', 'end': '2021-09', 'start_quote': '2010', 'end_quote': '2021'})


@pytest.mark.parametrize('start_text,end_text', [
    ('June 2021', 'September 2024'),
    ('Jun 2021', 'Sept 2024'),
    ('Jun. 2021', 'Sep. 2024'),
    ('JUNE 2021', 'SEPTEMBER 2024'),
])
def test_named_months_preserve_explicit_historical_boundaries(monkeypatch, tmp_path, start_text, end_text):
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder',
        historical={'start': '2021-06', 'end': '2024-09', 'start_quote': start_text, 'end_quote': end_text},
        period_text=f'{start_text} – {end_text}: Assistant Professor at University of Cambridge.')
    assert decision['decision'] == 'accepted'
    assert decision['years_listed'] == additions[0]['years_listed'] == []
    assert additions[0]['pi_basis']['historical_appointment'] == {'start': '2021-06', 'end': '2024-09'}


@pytest.mark.parametrize('literal', ['Juniper 2021', 'Juneish 2021', 'Jun 2020'])
def test_named_months_cannot_rewrite_a_different_or_invalid_source_date(monkeypatch, tmp_path, literal):
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder',
            historical={'start': '2021-06', 'end': '2024-09', 'start_quote': literal, 'end_quote': 'Sept 2024'},
            period_text=f'{literal} – Sept 2024: Assistant Professor at University of Cambridge.')


def test_named_month_literal_cannot_be_cut_out_of_another_word(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder',
            historical={'start': '2021-06', 'end': '2024-09', 'start_quote': 'June 2021', 'end_quote': 'Sept 2024'},
            period_text='NotJune 2021 – Sept 2024: Assistant Professor at University of Cambridge.')


@pytest.mark.parametrize('literal', ['2015–23', '2015-23', '2015 — 23'])
def test_abbreviated_end_year_needs_the_complete_source_range(monkeypatch, tmp_path, literal):
    decision, additions = research_review(monkeypatch, tmp_path,
        historical={'start': '2015', 'end': '2023', 'end_quote': literal},
        period_text=f'{literal} Royal Society University Research Fellow, University of Cambridge.')
    assert decision['decision'] == 'accepted'
    assert additions[0]['rank'] == 'research'
    assert additions[0]['years_listed'] == decision['years_listed'] == []
    assert decision['faculty_evidence'][0]['historical_appointment'] == {'start': '2015', 'end': '2023'}
    assert additions[0]['sources'][0]['kind'] == 'historical_appointment:CS'


@pytest.mark.parametrize('start,end,literal', [
    ('2015', '2023', '23'),
    ('2015', '2023', '2020–23'),
    ('2015', '2022', '2015–23'),
    ('1998', '2023', '1998–23'),
])
def test_abbreviated_year_cannot_change_start_end_or_century(monkeypatch, tmp_path, start, end, literal):
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path,
            historical={'start': start, 'end': end, 'end_quote': literal},
            period_text=f'{start}; {literal} Royal Society University Research Fellow, University of Cambridge.')


def test_abbreviated_range_cannot_be_cut_out_of_another_word(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2015', 'end': '2023', 'end_quote': '2015–23'},
            period_text='2015 Royal Society Fellow; Not2015–23 University of Cambridge.')


def test_abbreviated_year_range_does_not_supply_an_independent_pi_basis(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False,
        historical={'start': '2015', 'end': '2023', 'end_quote': '2015–23'},
        period_text='2015–23 Royal Society University Research Fellow, University of Cambridge.')
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def candidate_disposition(decision='excluded_scope', **changes):
    return dict(source='dblp_affiliation', ids=['https://dblp.org/pid/avery/scientist'],
                decision=decision, rule='R-HIER-05', why='Reviewed body of work concerns information policy.',
                identity_note='Independent publication and institutional identity reviewed.', **changes)


def test_reviewed_scope_exclusion_keeps_faculty_and_scope_evidence_without_admission(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, rank='ladder', own=False, share_result='computing',
                                         candidate_review=candidate_disposition())
    assert decision['decision'] == 'excluded_scope'
    assert decision['source_id'] == 'https://dblp.org/pid/avery/scientist'
    assert decision['faculty_evidence'][0]['ladder'] is True
    assert decision['scope_rule'] == 'R-HIER-05'
    assert decision['scope_evidence']['quote'] == 'I study information policy and digital society.'
    assert decision['evidence'][0]['quote'] == 'First identity publication.'
    assert additions == []


def test_source_specific_identity_hold_cannot_be_overridden_by_a_name_matched_professor(monkeypatch, tmp_path):
    proof = candidate_disposition('pending_identity_collision')
    proof['why'] = 'The named professor is not yet bound to this exact bibliographic identity.'
    decision, additions = research_review(monkeypatch, tmp_path, rank='ladder', own=False,
                                         share_result='computing', candidate_review=proof)
    assert decision['decision'] == 'pending_identity_collision'
    assert decision['source_id'] == 'https://dblp.org/pid/avery/scientist'
    assert decision['faculty_evidence'][0]['ladder'] is True
    assert 'scope_rule' not in decision
    assert additions == []


def test_supporting_role_review_preserves_the_openalex_candidate_identity(monkeypatch, tmp_path):
    import json
    files = {
        'census-faculty.json': {'faculty': []},
        'cs-related-hand.json': [dict(name='Avery Scientist', ladder=True, unit='ECE')],
        'cs-related-candidates-openalex.json': [dict(author='https://openalex.org/A100',
            name='Avery Scientist', names=['Avery Scientist'], works=10, dblp_works=8,
            cs_share=0.8, years=[2016, 2026])],
    }
    for filename, value in files.items():
        (tmp_path / filename).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {'departments': []})
    C.candidates('sample')
    rows = json.loads((tmp_path / 'cs-related-candidates.json').read_text())
    assert len(rows) == 1
    assert C.candidate_identity(rows[0]) == ('openalex_rule', ('https://openalex.org/A100',))


@pytest.mark.parametrize('evidence', ['missing', 'bad_hash', 'bad_quote', 'bad_url', 'bad_status', 'blank_quote'])
def test_scope_disposition_cannot_use_unverified_sources(monkeypatch, tmp_path, evidence):
    with pytest.raises(SystemExit):
        research_review(monkeypatch, tmp_path, candidate_review=candidate_disposition(), scope_evidence=evidence)


@pytest.mark.parametrize('change', [
    {'decision': 'accepted'}, {'rule': 'invented waiver'},
    {'ids': ['https://dblp.org/pid/a/namesake']}, {'source': 'openalex_rule'},
    {'ids': []}, {'ids': ['https://dblp.org/pid/avery/scientist'] * 2},
    {'why': ''}, {'identity_note': ''}, {'identity_evidence': []},
])
def test_candidate_disposition_requires_existing_rule_exact_ids_and_review(monkeypatch, tmp_path, change):
    proof = candidate_disposition()
    proof.update(change)
    with pytest.raises(SystemExit):
        research_review(monkeypatch, tmp_path, candidate_review=proof)


def test_candidate_rank_disposition_cannot_override_independent_pi_basis(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='conflicts with independent PI-basis'):
        research_review(monkeypatch, tmp_path, candidate_review=candidate_disposition('research_or_other_rank'))


def test_candidate_rank_disposition_cannot_demote_a_verified_ladder_role(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='cannot turn a ladder appointment'):
        research_review(monkeypatch, tmp_path, rank='ladder', own=False,
                        candidate_review=candidate_disposition('research_or_other_rank'))


def test_exact_negative_identity_does_not_hide_an_unreviewed_homonym(monkeypatch, tmp_path):
    import json
    import stage_gate as G
    _, additions = research_review(monkeypatch, tmp_path, own=False, extra_candidate=True,
                                  candidate_review=candidate_disposition('research_or_other_rank'))
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert decisions[0]['decision'] == 'research_or_other_rank'
    assert decisions[0]['cs_basis']['dblp'] == ['https://dblp.org/pid/avery/scientist']
    assert decisions[0]['faculty_evidence'][0]['appointment_rank'] == 'research'
    assert decisions[1]['decision'] == 'pending_identity_collision'
    monkeypatch.setattr(G, 'sweep_gate', lambda key: [])
    assert any('share a display name' in error for error in G.g2('cambridge')[0])
    assert additions == []


def test_two_source_specific_negative_reviews_resolve_only_their_own_ids(monkeypatch, tmp_path):
    import json
    import stage_gate as G
    _, additions = research_review(monkeypatch, tmp_path, own=False, extra_candidate='complete',
                                  candidate_review=candidate_disposition('research_or_other_rank'))
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert [d['decision'] for d in decisions] == ['research_or_other_rank'] * 2
    assert {d['source_id'] for d in decisions} == {'https://dblp.org/pid/avery/scientist', 'https://dblp.org/pid/another/scientist'}
    assert all(d['cs_basis']['dblp'] == [d['source_id']] for d in decisions)
    monkeypatch.setattr(G, 'sweep_gate', lambda key: [])
    assert G.g2('cambridge')[0] == []
    assert additions == []


def test_homonyms_cannot_share_one_generic_identity_proof(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='homonyms need identity evidence specific'):
        research_review(monkeypatch, tmp_path, own=False, extra_candidate='shared_identity',
                        candidate_review=candidate_disposition('research_or_other_rank'))


def test_scope_disposition_binds_the_complete_openalex_candidate_ids(monkeypatch, tmp_path):
    proof = candidate_disposition()
    proof.update(source='openalex_rule', ids=['https://openalex.org/A100'])
    decision, additions = research_review(monkeypatch, tmp_path, source='openalex_rule', candidate_review=proof)
    assert decision['source_id'] == 'https://openalex.org/A100'
    assert decision['cs_basis']['openalex'] == ['https://openalex.org/A100']
    assert additions == []


def test_reviewed_exclusion_does_not_overwrite_resolver_state_for_later_candidates(monkeypatch, tmp_path):
    import json
    research_review(monkeypatch, tmp_path, own=False, extra_candidate='unrelated', candidate_review=candidate_disposition())
    decisions = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions']
    assert [(d['name'], d['decision']) for d in decisions] == [
        ('Avery Scientist', 'excluded_scope'), ('Another Scientist', 'pending_source_coverage')]


def test_historical_research_still_requires_matching_native_period(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='matching source-bound reviewed census period'):
        research_review(monkeypatch, tmp_path, historical={'start': '2010', 'end': '2021'},
                        period_review='other_source')


def test_historical_research_does_not_take_other_units_pi_basis(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, unit='OTHER',
                                         historical={'start': '2010', 'end': '2021'})
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []

def test_current_professor_profile_still_proves_its_observation_year(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder')
    assert decision['years_listed'] == additions[0]['years_listed'] == [2026]


def test_historical_computing_identity_uses_appointment_start_not_biography_date(monkeypatch, tmp_path):
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', source='openalex_rule',
                                         historical={'start': '2010', 'end': '2021'}, share_result='computing')
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['openalex_share']['first_listing_year'] == 2010
    assert additions[0]['years_listed'] == []


def openalex_exclusion_fixture(monkeypatch, tmp_path, *, source_orcid='0000-0001-0000-0001',
                               author_orcids=('0000-0001-0000-0001',), author_name='Avery Scientist', linked=True):
    import gzip
    import json
    pid, author = 'https://dblp.org/pid/avery/scientist', 'https://openalex.org/A100'
    row = dict(name='Avery Scientist', source_id=pid)
    if linked:
        row['openalex_identities'] = [dict(author=author, orcid='0000-0001-0000-0001')]
    docs = {
        'cs-related-source-exclusions.json': {'records': [row]},
        'dblp-affiliated.json': {'persons': [dict(pid=pid, names=['Avery Scientist'], orcid=[source_orcid])]},
    }
    for filename, obj in docs.items():
        (tmp_path / filename).write_text(json.dumps(obj))
    if linked:
        with gzip.open(tmp_path / 'oa-author-stats.json.gz', 'wt') as f:
            json.dump({'authors': {author: dict(raw={author_name: 10}, orcids={o: 10 for o in author_orcids})}}, f)
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None: tmp_path / filename)
    return pid, author


def test_exact_orcid_can_bind_reviewed_nonfaculty_openalex_identity(monkeypatch, tmp_path):
    pid, author = openalex_exclusion_fixture(monkeypatch, tmp_path)
    assert C.source_excluded_openalex_ids('cambridge', {pid}) == {author}


def test_openalex_exclusion_requires_verified_source_pid(monkeypatch, tmp_path):
    import pytest
    openalex_exclusion_fixture(monkeypatch, tmp_path)
    with pytest.raises(AssertionError, match='source-verified DBLP exclusion'):
        C.source_excluded_openalex_ids('cambridge', set())


def test_openalex_exclusion_cannot_borrow_another_dblp_orcid(monkeypatch, tmp_path):
    import pytest
    pid, _ = openalex_exclusion_fixture(monkeypatch, tmp_path, source_orcid='0000-0002-0000-0002')
    with pytest.raises(AssertionError, match='does not match its DBLP PID'):
        C.source_excluded_openalex_ids('cambridge', {pid})


def test_mixed_openalex_author_cannot_be_excluded_as_one_student(monkeypatch, tmp_path):
    import pytest
    pid, _ = openalex_exclusion_fixture(monkeypatch, tmp_path,
                                       author_orcids=('0000-0001-0000-0001', '0000-0002-0000-0002'))
    with pytest.raises(AssertionError, match='never a mixed identity'):
        C.source_excluded_openalex_ids('cambridge', {pid})


def test_openalex_exclusion_rejects_conflicting_author_name(monkeypatch, tmp_path):
    import pytest
    pid, _ = openalex_exclusion_fixture(monkeypatch, tmp_path, author_name='Unrelated Person')
    with pytest.raises(AssertionError, match='name conflicts'):
        C.source_excluded_openalex_ids('cambridge', {pid})


def test_dblp_only_exclusion_does_not_suppress_openalex_namesakes(monkeypatch, tmp_path):
    pid, _ = openalex_exclusion_fixture(monkeypatch, tmp_path, linked=False)
    assert C.source_excluded_openalex_ids('cambridge', {pid}) == set()


def test_candidate_filter_preserves_an_unbound_openalex_namesake(monkeypatch, tmp_path):
    import json
    pid, author = openalex_exclusion_fixture(monkeypatch, tmp_path)
    other = 'https://openalex.org/A200'
    oa = [dict(author=a, name='Avery Scientist', names=['Avery Scientist'], works=10, dblp_works=8,
               cs_share=0.8, years=[2020, 2026]) for a in (author, other)]
    (tmp_path / 'cs-related-candidates-openalex.json').write_text(json.dumps(oa))
    (tmp_path / 'census-faculty.json').write_text(json.dumps({'faculty': []}))
    monkeypatch.setattr(C, 'source_exclusions', lambda key: {pid})
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {})
    C.candidates('cambridge')
    rows = json.loads((tmp_path / 'cs-related-candidates.json').read_text())
    assert len(rows) == 1
    assert rows[0]['openalex'] == [other]


def json_hand(body, quote, *, pointer=None, sha=None, capture_text=None):
    import hashlib
    import sqlite3
    import zlib
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob)')
    sha = sha or hashlib.sha256(body).hexdigest()
    url = 'https://school.example/career.json'
    db.execute('insert into live values (?,?,?)', (url, sha, zlib.compress(body)))
    if capture_text:
        db.execute('insert into captures values (?,?)', (sha, capture_text))
    entry = dict(name='Avery Scientist', unit='CS', url=url, sha256=sha,
                 quote=quote, observed='20261116')
    if pointer is not None:
        entry['json_pointer'] = pointer
    return C.hand_evidence('example', db, entries=[entry])


def test_pdf_superscript_footnote_is_separate_from_year_but_ordinary_digit_is_not():
    import pymupdf
    with pymupdf.open() as doc:
        page = doc.new_page()
        date = 'February 24, 2017'
        page.insert_text((50, 50), date, fontsize=12)
        x = 50 + pymupdf.get_text_length(date, fontsize=12)
        page.insert_text((x, 46), '1', fontsize=8)
        page.insert_text((50, 80), 'February 24, 20171', fontsize=12)
        body = doc.tobytes()
    text = C.pdf_superscript_text(body)
    assert 'February 24, 2017 1 ' in text
    assert 'February 24, 20171' in text
    # The normal date boundary still rejects the same-baseline five-digit year.
    assert not C.re.search(r'February 24, 2017(?!\w)', text.splitlines()[-1])


def test_hand_pdf_superscript_mode_requires_exact_original_url_hash_and_glyph_text():
    import hashlib
    import pymupdf
    import sqlite3
    import zlib
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 50), 'February 24, 2017', fontsize=12)
        x = 50 + pymupdf.get_text_length('February 24, 2017', fontsize=12)
        page.insert_text((x, 46), '1', fontsize=8)
        body = doc.tobytes()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob)')
    sha = hashlib.sha256(body).hexdigest()
    url = 'https://school.example/cv.pdf'
    db.execute('insert into live values (?,?,?)', (url, sha, zlib.compress(body)))
    entry = dict(name='Avery Scientist', unit='CS', url=url, sha256=sha,
                 quote='February 24, 2017 1', observed='20261116', pdf_text_mode='superscript-separated')
    assert C.hand_evidence('example', db, entries=[entry])['avery scientist'][0]['pdf_text_mode'] == 'superscript-separated'
    with pytest.raises(SystemExit, match='exact source URL'):
        C.hand_evidence('example', db, entries=[dict(entry, url=url + '?other')])
    with pytest.raises(SystemExit, match='the quote'):
        C.hand_evidence('example', db, entries=[dict(entry, quote='February 24, 2018 1')])
    bad = '0' * 64
    db.execute('insert into live values (?,?,?)', (url, bad, zlib.compress(body)))
    with pytest.raises(SystemExit, match='hash-verified'):
        C.hand_evidence('example', db, entries=[dict(entry, sha256=bad)])


def test_hand_json_uses_literal_decoded_values():
    result = json_hand(b'{"role":"Assistant Professor","bio":"Studies caf\\u00e9 networks"}',
                       'Studies café networks', pointer='/bio')
    assert result['avery scientist'][0]['json_pointer'] == '/bio'
    assert json_hand(b'{"role":"Assistant Professor"}', 'Assistant Professor')


def test_hand_json_does_not_join_fields_or_trust_projected_capture():
    import pytest
    with pytest.raises(SystemExit, match='the quote'):
        json_hand(b'{"name":"Avery Scientist","role":"Assistant Professor"}',
                  'Avery Scientist Assistant Professor',
                  capture_text='Avery Scientist Assistant Professor')


def test_hand_json_pointer_binds_quote_to_one_record():
    import pytest
    body = b'{"roles":[{"school":"Elsewhere","role":"Professor"},{"school":"Harvard","role":"Student"}]}'
    assert json_hand(body, 'Professor', pointer='/roles/0/role')
    for pointer in ('/roles/1/role', '/roles/2', '/roles/01', '/roles/~2', 'roles'):
        with pytest.raises(SystemExit, match='the quote|invalid JSON pointer'):
            json_hand(body, 'Professor', pointer=pointer)
    assert C.json_pointer({'a/b': {'~key': 'value'}}, '/a~1b/~0key') == 'value'


def test_hand_json_rejects_malformed_bytes_and_wrong_hash():
    import pytest
    with pytest.raises(SystemExit, match='invalid saved JSON'):
        json_hand(b'{"role":"Professor",}', 'Professor')
    with pytest.raises(SystemExit, match='source hash mismatch'):
        json_hand(b'{"role":"Professor"}', 'Professor', sha='0' * 64)


def official_profile_review(monkeypatch, tmp_path, identity, *, reviewed=None, owned_records=(), scope_review=None):
    import hashlib
    import json
    import sqlite3
    import zlib

    name = 'Avery Scientist'
    html = b'<h1>Avery Scientist</h1><p>Assistant Professor</p><p>I study information policy and digital society.</p>'
    sha = hashlib.sha256(html).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob, status integer default 200)')
    db.execute('insert into live (url,sha256,raw_zlib) values (?,?,?)', ('https://school.example/avery', sha, zlib.compress(html)))
    files = {
        'cs-related-candidates.json': [dict(name=name, aliases=[], source='official_profile_ladder', unit='CS',
                                          source_url='https://school.example/avery', source_sha256=sha)],
        # A busy namesake must not supply computing evidence to the faculty card.
        'dblp-affiliated.json': {'persons': [dict(pid='https://dblp.org/pid/namesake', n_window=900,
                                                affiliations=[{'text': 'University of Cambridge'}]), *owned_records]},
        'dblp-ids.json': {name: identity},
        'census-faculty.json': {'faculty': []},
        'cs-related-hand.json': [dict(name=name, unit='CS', url='https://school.example/avery', sha256=sha,
                                      quote='Avery Scientist Assistant Professor', observed='20261115', ladder=True)],
    }
    if scope_review:
        candidate = files['cs-related-candidates.json'][0]
        role = files['cs-related-hand.json'][0]
        role.update(reviewed_by='independent reviewer', reviewed_on='2026-12-04')
        role['candidate_review'] = dict(source='official_profile_ladder',
            ids=[C.EA.source_selector(candidate) if scope_review == 'valid' else 'source-record:wrong'],
            decision='excluded_scope', rule='R-HIER-05', why='Research is information policy rather than computing methods.',
            identity_note='Only this exact saved faculty card is reviewed; no provider is assigned.',
            identity_evidence=[{k:role[k] for k in ('url','sha256','quote','observed')}])
        role['scope_evidence'] = dict(url=role['url'], sha256=sha, observed=role['observed'],
                                    quote='I study information policy and digital society.')
    for filename, obj in files.items():
        (tmp_path / filename).write_text(json.dumps(obj))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {'cs_related': {}, 'census': {}})
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(C, 'oa_stats', lambda key: {})
    monkeypatch.setattr(C.CO, 'section', lambda key: reviewed or {})
    C.review('cambridge')
    return (json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0],
            json.loads((tmp_path / 'census-additions.json').read_text()))


def test_official_ladder_profile_uses_evidenced_owned_dblp_person(monkeypatch, tmp_path):
    pid = 'https://dblp.org/pid/owned'
    decision, additions = official_profile_review(monkeypatch, tmp_path, dict(
        pid=pid, basis='homepage_url', n_window=73, url=pid, dump='pinned.xml.gz', sha256='a' * 64,
        quote='<url>https://school.example/avery</url>'))
    assert decision['decision'] == 'accepted'
    assert decision['cs_basis']['dblp'] == [pid]
    assert decision['cs_basis']['dblp_window'] == 73
    assert additions[0]['dblp'] == [pid]


@pytest.mark.parametrize('scope', ['valid', 'stale'])
def test_source_only_scope_exclusion_requires_the_exact_saved_faculty_card(monkeypatch, tmp_path, scope):
    if scope == 'stale':
        with pytest.raises(SystemExit, match='exactly one current candidate'):
            official_profile_review(monkeypatch, tmp_path, {}, scope_review=scope)
        return
    decision, additions = official_profile_review(monkeypatch, tmp_path, {}, scope_review=scope)
    assert decision['decision'] == 'excluded_scope'
    assert decision['faculty_evidence'][0]['ladder'] is True
    assert decision['cs_basis']['source_record_ids'] == [decision['source_id']]
    assert C.EA.decision_covers(decision['source_record'], decision)
    assert 'openalex' not in decision['cs_basis'] and 'dblp' not in decision['cs_basis']
    assert additions == []


@pytest.mark.parametrize('reviewed_owned', [True, False, None])
def test_official_profile_uses_only_explicitly_source_owned_record_counts(monkeypatch, tmp_path, reviewed_owned):
    pid = 'https://dblp.org/pid/owned'
    owned = {'Avery Scientist': dict(dblp=[pid], dblp_identity_review=dict(
        decision='owned_person_identifier' if reviewed_owned is not False else 'unresolved', reviewed_by='independent reviewer',
        official_profile_scope=reviewed_owned is not None,
        primary_evidence=[dict(url='https://school.example/avery', sha256='a' * 64, quote='Owned person homepage')]))}
    decision, additions = official_profile_review(monkeypatch, tmp_path, {}, reviewed=owned,
        owned_records=[dict(pid=pid, n_window=17, affiliations=[{'text': 'University of Cambridge'}])])
    assert decision['decision'] == ('accepted' if reviewed_owned else 'faculty_not_computing')
    assert decision['cs_basis']['dblp'] == ([pid] if reviewed_owned else [])
    assert decision['cs_basis']['dblp_window'] == (17 if reviewed_owned else 0)
    assert bool(additions) is bool(reviewed_owned)


def test_official_profile_does_not_borrow_undecided_namesake_count(monkeypatch, tmp_path):
    decision, additions = official_profile_review(monkeypatch, tmp_path, dict(
        candidates=2, candidates_max_window=900))
    assert decision['decision'] == 'faculty_not_computing'
    assert decision['cs_basis']['dblp'] == []
    assert additions == []


def test_official_profile_rejects_unevidenced_pid(monkeypatch, tmp_path):
    decision, additions = official_profile_review(monkeypatch, tmp_path, dict(
        pid='https://dblp.org/pid/guessed', basis='homepage_url', n_window=900))
    assert decision['decision'] == 'faculty_not_computing'
    assert additions == []


def test_official_profile_keeps_existing_minimum_computing_output(monkeypatch, tmp_path):
    pid = 'https://dblp.org/pid/owned'
    decision, additions = official_profile_review(monkeypatch, tmp_path, dict(
        pid=pid, basis='homepage_url', n_window=C.MIN_DBLP - 1, url=pid, dump='pinned.xml.gz',
        sha256='a' * 64, quote='<url>https://school.example/avery</url>'))
    assert decision['decision'] == 'faculty_not_computing'
    assert decision['cs_basis']['dblp'] == [pid]
    assert additions == []


def test_historical_month_cannot_be_changed_from_the_literal_source_date(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='bounds are absent from its source quote'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2016-02', 'end': '2018-09', 'start_quote': '01/2016', 'end_quote': '09/2018'},
            period_text='01/2016 - 09/2018 Research Associate at University of Cambridge.')


def test_historical_month_rejects_invalid_calendar_month(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='invalid start date'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2016-13', 'end': '2018-09'})


def test_historical_month_cannot_end_after_the_observation_month(monkeypatch, tmp_path):
    import pytest
    with pytest.raises(SystemExit, match='cannot end after its source observation'):
        research_review(monkeypatch, tmp_path,
            historical={'start': '2016-01', 'end': '2026-12'})


@pytest.mark.parametrize('rank', ['lecturer', 'adjunct', 'visiting', 'courtesy', 'emeritus'])
def test_existing_nonladder_ranks_require_own_group_proof_and_remain_unchanged(monkeypatch, tmp_path, rank):
    decision, additions = research_review(monkeypatch, tmp_path, rank=rank)
    assert decision['decision'] == 'accepted'
    assert additions[0]['rank'] == rank
    assert additions[0]['pi_basis']['kind'] == 'own_group'
    decision, additions = research_review(monkeypatch, tmp_path, rank=rank, own=False)
    assert decision['decision'] == 'research_or_other_rank'
    assert additions == []


def test_an_unclassified_role_cannot_use_the_nonladder_rank_route(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='original non-ladder appointment_rank'):
        research_review(monkeypatch, tmp_path, rank='other')


def test_mixed_year_month_history_keeps_both_literal_precisions(monkeypatch, tmp_path):
    bounds = dict(start='2003', end='2023-01', start_quote='2003', end_quote='January 2023')
    decision, additions = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='Appointed Professor in 2003; retired in January 2023.')
    assert decision['decision'] == 'accepted'
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2003', end='2023-01')
    assert additions[0]['years_listed'] == decision['years_listed'] == []
    assert additions[0]['sources'][0]['kind'] == 'historical_appointment:CS'


def test_mixed_month_day_history_does_not_pad_the_start_day(monkeypatch, tmp_path):
    bounds = dict(start='2015-03', end='2018-08-31', start_quote='2015.3', end_quote='31 August 2018')
    decision, _ = research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
        period_text='2015.3 to 31 August 2018: Assistant Professor at University of Cambridge.')
    assert decision['faculty_evidence'][0]['historical_appointment'] == dict(start='2015-03', end='2018-08-31')


@pytest.mark.parametrize('period_review', ['missing_end_precision', 'different_end_precision'])
def test_mixed_history_requires_matching_reviewed_end_precision(monkeypatch, tmp_path, period_review):
    bounds = dict(start='2003', end='2023-01', start_quote='2003', end_quote='January 2023')
    with pytest.raises(SystemExit, match='matching source-bound reviewed census period'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='Appointed Professor in 2003; retired in January 2023.', period_review=period_review)


def test_mixed_history_cannot_invent_a_retirement_day(monkeypatch, tmp_path):
    bounds = dict(start='2003', end='2023-01-31', start_quote='2003', end_quote='January 2023')
    with pytest.raises(SystemExit, match='bounds are absent'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='Appointed Professor in 2003; retired in January 2023.')


def test_mixed_history_checks_the_actual_end_month_against_observation(monkeypatch, tmp_path):
    bounds = dict(start='2003', end='2026-12', start_quote='2003', end_quote='December 2026')
    with pytest.raises(SystemExit, match='cannot end after its source observation'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='Appointed Professor in 2003; retired in December 2026.')


def test_mixed_history_keeps_chronology_guard(monkeypatch, tmp_path):
    bounds = dict(start='2024-12', end='2023', start_quote='December 2024', end_quote='2023')
    with pytest.raises(SystemExit, match='chronological order'):
        research_review(monkeypatch, tmp_path, own=False, rank='ladder', historical=bounds,
            period_text='December 2024 to 2023: Professor at University of Cambridge.')
