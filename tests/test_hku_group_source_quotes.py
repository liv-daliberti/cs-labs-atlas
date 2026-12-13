import zlib

import listing_formats as F
import listing_rows as R


def test_group_heading_and_local_subtitle_remain_literal_before_name():
    page = '''<div class="body_content"><table>
<tr><td class="td_title">Associate Professors</td></tr>
<tr><td><a href="profile.jsp?teacher=able">Dr. A. Able</a><br><em>Deputy Head (Academic)</em></td></tr>
</table></div>'''
    html,flat = R.archived_source_text(zlib.compress(page.encode()),'text/html','https://u.edu')
    entry, = F.hku_cs_groups(html)
    assert entry['name_listed'] == 'A. Able'
    assert entry['titles'] == ['Associate Professors','Deputy Head (Academic)']
    assert R.quote_of(flat,entry,html) == 'Dr. A. Able [...] Associate Professors [...] Deputy Head (Academic)'


def test_honorary_staff_include_plain_text_and_personal_homepages():
    page = '''<div class="body_content"><table>
<tr><td class="td_title">Honorary Staff</td></tr>
<tr><td>Professor A. Able, <span>Honorary Professor</span></td></tr>
<tr><td><a href="https://u.edu/~baker">Dr. B. Baker, Honorary Associate Professor</a></td></tr>
<tr><td>&nbsp;</td><td>Contact the department for details</td></tr>
</table></div>'''
    html,flat = R.archived_source_text(zlib.compress(page.encode()),'text/html','https://u.edu')
    entries = F.hku_cs_groups(html)
    assert [e['name_listed'] for e in entries] == ['A. Able','B. Baker']
    assert [e['profile'] for e in entries] == [None,'https://u.edu/~baker']
    assert all(R.quote_of(flat,e,html) for e in entries)
    assert entries[0]['titles'] == ['Honorary Staff','Honorary Professor']
