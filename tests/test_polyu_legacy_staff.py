import listing_formats as F
from listing_rows import quote_of


def test_legacy_cards_bind_preceding_role_and_preserve_qualifiers():
    html = '''<ul>
    <li class="staff-post-inner"><div class="staff-info">
      <p><strong>Chair Professor and Head</strong></p>
      <a class="name-link" href="/en-us/staffs/detail/1469">Prof. CAO Jiannong</a>
      <p>BSc; MSc; PhD</p><div class="website-icon icon">
        <a href="http://www4.comp.polyu.edu.hk/~csjcao/"></a></div>
    </div></li>
    <li class="staff-post-inner"><div class="staff-info">
      <p><strong>Research Assistant Professor</strong></p>
      <a class="name-link" href="/en-us/staffs/detail/next">Dr LI Shuai</a>
    </div></li>
    <li class="staff-post-inner"><div class="staff-info">
      <p><strong>Visiting Associate Professor</strong></p>
      <a class="name-link" href="/en-us/staffs/detail/visitor">Dr QIAN Yi</a>
    </div></li>
    <li class="staff-post-inner"><div class="staff-info">
      <p><strong>Tutor</strong></p>
      <a class="name-link" href="/tutor">Ms CHIU Wai Han Memory</a>
    </div></li>
    <li class="staff-post-inner"><div class="staff-info">
      <a class="name-link" href="/name-only">Dr Name Only</a>
    </div></li></ul>'''
    rows = F.polyu_academic_cards(html)
    assert [r['name_listed'] for r in rows] == [
        'CAO Jiannong', 'LI Shuai', 'QIAN Yi', 'Ms CHIU Wai Han Memory']
    assert [r['titles'] for r in rows] == [
        ['Chair Professor and Head'], ['Research Assistant Professor'], ['Visiting Associate Professor'], ['Tutor']]
    assert rows[0]['homepage'] == 'http://www4.comp.polyu.edu.hk/~csjcao/'
    flat = 'Chair Professor and Head Prof. CAO Jiannong BSc; MSc; PhD'
    assert quote_of(flat, rows[0]) == 'Chair Professor and Head Prof. CAO Jiannong'
    assert quote_of('Professor Prof. CAO Jiannong', rows[0]) is None


def test_modern_cards_keep_their_existing_names_and_roles():
    html = '''<div class="ppl-detail-blk__main">
      <a href="/person"><span class="ppl-detail-blk__name">Prof. LI Qing</span></a>
      <span class="ppl-detail-blk__title">Chair Professor of Data Science</span>
    </div>'''
    row, = F.polyu_academic_cards(html)
    assert row['name_listed'] == 'LI Qing'
    assert row['titles'] == ['Chair Professor of Data Science']
    assert row['profile'] == '/person'
