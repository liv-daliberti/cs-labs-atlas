import listing_formats as F
import listing_rows as R


def test_uw_names_only_table_uses_its_explicit_faculty_caption():
    page = '''<h1>Research and Teaching Faculty</h1><p>All current teaching and research faculty are listed below.</p>
    <table class="mainlist"><tr><td nowrap><strong><a href="/ada">Example, Ada</a></strong></td></tr></table>'''
    row = F.uw_ee_mainlist(page)[0]
    assert row['name_listed'] == 'Ada Example' and row['titles'] == ['Faculty']
    assert row['quote_parts'] == ['Example, Ada', 'Research and Teaching Faculty']
    assert R.quote_of('Research and Teaching Faculty ' + 'intervening text ' * 100 + 'Example, Ada', row, page)


def test_uw_does_not_take_distant_faculty_text_for_a_staff_table():
    page = '<nav>Research and Teaching Faculty</nav><h1>Staff</h1><table class="mainlist"><td nowrap><strong>Example, Ada</strong></td></table>'
    row = F.uw_ee_mainlist(page)[0]
    assert 'quote_parts' not in row
    assert not R.quote_of('Research and Teaching Faculty ' + 'intervening text ' * 100 + 'Staff Example, Ada', row, page)


def test_tum_math_keeps_printed_acting_qualifier_in_own_card():
    page = '''<h1 class="c-page__headline">Professorinnen und Professoren</h1><div class="c-card__body">
      <p><strong>Prof. Dr. Ada Example </strong>(kommissarisch)</p><p>Mathematische Statistik</p></div>'''
    row = F.tum_math_cards(page)[0]
    assert row['name_listed'] == 'Ada Example'
    assert row['titles'] == ['Prof. Dr.', '(kommissarisch)', 'Mathematische Statistik']
    assert row['quote_parts'] == ['Prof. Dr. Ada Example (kommissarisch)', 'Mathematische Statistik']
    assert R.quote_of('Professorinnen und Professoren Prof. Dr. Ada Example (kommissarisch) Mathematische Statistik', row, page)
