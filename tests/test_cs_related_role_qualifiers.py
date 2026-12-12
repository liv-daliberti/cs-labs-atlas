"""Own appointment qualifiers survive extraction and cannot supply a false ladder role."""
import pytest

import cs_related_school as C


def evidence(text, observed='20261029'):
    return C.faculty_evidence([('Robotics', 'source', 'sha', observed, text)], ['Ankit Goyal'])


@pytest.mark.parametrize('qualifier', ['Fall 2027', '2027', 'starting September 2027', 'effective 2027'])
def test_own_future_start_is_compared_to_source_observation(qualifier):
    assert evidence(f'Ankit Goyal Assistant Professor ({qualifier})') == []


def test_later_retrieval_cannot_make_a_historical_future_start_current():
    assert evidence('Ankit Goyal Assistant Professor (Fall 2027)', observed='2026-10-29') == []


def test_past_start_qualifier_is_preserved_without_inventing_an_interval():
    text = 'Ankit Goyal Assistant Professor (Fall 2025)'
    row, = evidence(text)
    assert row['quote'] == text and row['ladder']
    assert row['observed'] == '20261029'
    assert 'historical_appointment' not in row


def test_a_later_paper_or_next_person_does_not_change_this_role():
    row, = evidence('Ankit Goyal Assistant Professor Research publications: Conference 2027')
    assert row['ladder'] and row['quote'] == 'Ankit Goyal Assistant Professor'
    row, = evidence('Ankit Goyal Assistant Professor Contact Bob Jones Assistant Professor (Fall 2027)')
    assert row['ladder']


@pytest.mark.parametrize('role', ['Professor Emeritus',
    'Professor (Emeritus)', 'Professor of Robotics, Emeritus',
    'Assistant Professor of Robotics/PostDoctoral/Presidential Fellow',
    'Assistant Professor/PostDoctoral/Presidential Fellow',
    'Assistant Professor / Post Doctoral / Presidential Fellow'])
def test_non_ladder_qualifier_remains_in_literal_source_quote(role):
    text = 'Ankit Goyal ' + role
    row, = evidence(text)
    assert row['ladder'] is False
    assert row['quote'] == text


def test_unknown_observation_does_not_prove_a_dated_future_role():
    assert evidence('Ankit Goyal Assistant Professor (Fall 2027)', observed='') == []


@pytest.mark.parametrize('text,observed', [
    ('Ankit Goyal Assistant Professor (beginning 9/2/23), Electrical Engineering and Computer Science', '20220930'),
    ('Ankit Goyal Associate Professor (beginning 9/2/23), Electrical Engineering and Computer Science', '20230215'),
    ('Ankit Goyal Assistant Professor, Electrical Engineering and Computer Science (starting Fall 23)', '20230215'),
    ('Ankit Goyal Assistant Professor, EECS – Electrical and Computer Engineering Coming Fall 2026 Email:', '20260402'),
])
def test_explicit_start_plan_on_own_title_is_not_an_observed_appointment(text, observed):
    assert evidence(text, observed) == []


def test_another_persons_coming_appointment_does_not_reject_current_faculty():
    row, = evidence('Ankit Goyal Assistant Professor Bob Jones Coming Fall 2027')
    assert row['ladder']


@pytest.mark.parametrize('note', ['Fall 2026', 'beginning 9/2/26', '2026-09-02'])
def test_same_year_start_after_source_observation_cannot_prove_an_appointment(note):
    assert evidence(f'Ankit Goyal Assistant Professor ({note})', observed='20260402') == []


@pytest.mark.parametrize('note', ['starting Fall 2025', 'beginning 9/2/25', 'effective August 2025'])
def test_an_explicit_past_start_does_not_erase_a_later_current_role(note):
    text = f'Ankit Goyal Assistant Professor ({note})'
    row, = evidence(text)
    assert row['ladder'] and row['quote'] == text


def test_effective_month_already_past_in_same_year_is_preserved():
    text = 'Ankit Goyal Assistant Professor (effective August 2026)'
    row, = evidence(text)
    assert row['ladder'] and row['quote'] == text


def test_a_secondary_research_appointment_does_not_revoke_the_primary_ladder_role():
    text = ('Libby Hemphill Associate Professor of Information, School of Information '
            'and Research Associate Professor, ICPSR')
    row, = C.faculty_evidence([('SI', 'source', 'sha', '20261029', text)], ['Libby Hemphill'])
    assert row['ladder'] and row['quote'] == text


def test_greedy_unit_text_cannot_attach_the_next_persons_future_start():
    row, = evidence('Ankit Goyal Assistant Professor of Robotics Bob Jones Research Associate Professor (Fall 2027)')
    assert row['ladder']


@pytest.mark.parametrize('note,observed', [
    ('effective Sept. 1, 2019', '20190724'),
    ('effective Jan. 1, 2021', '20200213'),
    ('effective Aug. 26, 2024', '20240402'),
    ('effective Winter term 2023', '20220930'),
    ('effective Sept. 2021', '20210411'),
])
def test_printed_abbreviations_term_names_and_effective_days(note, observed):
    assert evidence(f'Ankit Goyal Assistant Professor ({note})', observed) == []


def test_actual_day_after_start_in_same_month_is_supported_without_backdating():
    text = 'Ankit Goyal Assistant Professor (effective Sept. 1, 2026)'
    row, = evidence(text, '20260930')
    assert row['ladder'] and row['quote'] == text


def test_concatenated_sibling_title_spans_cannot_hide_the_coming_start():
    assert evidence('Ankit Goyal Assistant Professor, EECS – Electrical and Computer EngineeringComing Fall 2026', '20260402') == []


@pytest.mark.parametrize('heading,separator', [('h3', '\n'), ('span class="faculty-name"', '\n'),
                                             ('span class="faculty-name"', '')])
def test_named_professorship_is_not_the_name_of_the_owning_faculty_card(heading, separator):
    tag = heading.split()[0]
    html = f'''<div class="faculty-row"><{heading}>Kon-Well Wang</{tag}>{separator}<span>A. Galip Ulsoy Distinguished University Professor of Engineering</span></div>
    <div class="faculty-row"><{heading}>Galip Ulsoy</{tag}>{separator}<span>Professor Emeritus, Mechanical Engineering</span></div>'''
    url = 'https://me.engin.umich.edu/people/faculty/'
    original = C.W.flat(C.W.extract.blocks(html.encode(), 'text/html', url))
    text = C.directory_entry_text(html, url, original)
    rows = C.faculty_evidence([('ME', url, 'sha', '20240109', text)], ['A. Galip Ulsoy', 'Galip Ulsoy'])
    assert rows and all(not r['ladder'] for r in rows)
    assert all('Distinguished University' not in r['quote'] for r in rows)
    wang, = C.faculty_evidence([('ME', url, 'sha', '20240109', text)], ['Kon-Well Wang'])
    assert wang['ladder']
