import listing_formats as F
import listing_rows as R


def test_title_before_name_is_bound_within_the_same_cse_card():
    page = '''<div class="view-content">
<div class="people-wrap"><div class="people-dept-wrap">Computer Science &amp; Engineering</div>
<div class="people-title-wrap">Assistant Professor</div>
<div class="people-email">private@example.edu</div><div class="people-name-wrap">ABLE Alice</div></div>
<div class="people-wrap"><div class="people-dept-wrap">Information Engineering</div>
<div class="people-title-wrap">Professor</div><div class="people-name-wrap">OTHER Person</div></div>
</div>'''
    html, flat = R.archived_source_text(__import__('zlib').compress(page.encode()), 'text/html', 'https://u.edu')
    entry, = F.cuhk_erg_cse_directory(html)
    assert entry['name_listed'] == 'ABLE Alice'
    assert entry['titles'] == ['Assistant Professor']
    assert R.quote_of(flat, entry, html) == 'ABLE Alice [...] Assistant Professor'
