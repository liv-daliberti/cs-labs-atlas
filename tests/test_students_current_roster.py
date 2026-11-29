"""D-0092(3) (owner delegation 2026-11-29): an undated member list counts in the capture year only when the same capture carries its own alumni section."""
import labpage_students_school as L

PAGE = 'Wu Lab | Cathy Wu group PhD Students: Ana Lopez Ben Kim Alumni: Carl Old (PhD 2021)'
NO_ALUMNI = 'Wu Lab | Cathy Wu group PhD Students: Ana Lopez Ben Kim Past research: traffic control'


def row(name='Ana Lopez', **kw):
    r = dict(name=name, role='phd', years=None, url='https://www.wucathy.com/group/', sha256='a' * 64,
             quote='PhD Students: ' + name, note='section: PhD Students:')
    r.update(kw)
    return r


def pages(text, year=2026):
    return lambda sha: (text, year)


def test_member_beside_an_alumni_section_counts_in_the_capture_year():
    out = L.current_roster_rows([('Cathy Wu', row())], pages(PAGE))
    assert len(out) == 1 and out[0]['years'] == [2026, 2026] and out[0]['years_basis'] == 'capture_date_current_roster'
    assert out[0]['rule'] == 'D-0092(3)' and out[0]['student'] == 'Ana Lopez'


def test_wayback_capture_year_wins_over_the_live_fetch_year():
    r = row(capture_url='https://web.archive.org/web/20230115000000id_/https://www.wucathy.com/group/')
    assert L.current_roster_rows([('Cathy Wu', r)], pages(PAGE, 2026))[0]['years'] == [2023, 2023]


def test_without_an_alumni_section_nothing_is_dated():
    assert L.current_roster_rows([('Cathy Wu', row())], pages(NO_ALUMNI)) == []


def test_guards_alumni_rows_roles_dated_rows_centre_pages_and_quote_shape():
    assert L.current_roster_rows([('Cathy Wu', row(alumni=True))], pages(PAGE)) == []
    assert L.current_roster_rows([('Cathy Wu', row(role='postdoc'))], pages(PAGE)) == []
    assert L.current_roster_rows([('Cathy Wu', row(years=[2022, None]))], pages(PAGE)) == []
    assert L.current_roster_rows([('Cathy Wu', row(note='section: Former Students'))], pages(PAGE)) == []
    assert L.current_roster_rows([('Cathy Wu', row())], pages('Center for Mobility ' * 30 + PAGE)) == []   # PI not named early
    bad = row(quote='Publications: Ana Lopez and B. Kim, Traffic flow, ICML')
    assert L.current_roster_rows([('Cathy Wu', bad)], pages(PAGE)) == []
    assert L.current_roster_rows([('Cathy Wu', row())], pages(PAGE, 2014)) == []   # outside the window
