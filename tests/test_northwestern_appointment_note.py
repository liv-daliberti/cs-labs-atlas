import listing_formats as F
import listing_rows as R


def test_announced_start_stays_literal_and_does_not_backdate_the_rank():
    role = 'Assistant Professor of Computer Science (beginning on September 1, 2024)'
    html = '<div class="faculty-info"><h3>Karan Ahuja</h3><p>' + role + '</p></div>'
    entry = F.northwestern_mccormick_faculty(html)[0]
    assert entry['titles'] == [role]
    assert entry['quote_parts'] == ['Karan Ahuja', role]
    assert entry['appointment_note'] == 'beginning on September 1, 2024'
    assert R.listing_rank(entry['titles'], entry['titles'], appointment_note=entry['appointment_note'], observed_year=2023) == 'other'
    assert R.listing_rank(entry['titles'], entry['titles'], appointment_note=entry['appointment_note'], observed_year=2024) == 'ladder'


def test_start_note_never_leaks_between_people_or_from_biographical_years():
    html = '<div class="faculty-info"><h3>Future Faculty</h3><p>Assistant Professor (beginning on September 1, 2027)</p></div>'
    html += '<div class="faculty-info"><h3>Current Faculty</h3><p>Professor of Computer Science</p><p>Joined in 2018</p></div>'
    future, current = F.northwestern_mccormick_faculty(html)
    assert future['appointment_note'] == 'beginning on September 1, 2027'
    assert 'appointment_note' not in current
    assert R.listing_rank(current['titles'], current['titles'], observed_year=2026) == 'ladder'
