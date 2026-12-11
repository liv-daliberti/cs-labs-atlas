import pytest

import listing_formats as F
import listing_rows as R


@pytest.mark.parametrize('inline', [False, True])
def test_eth_role_excludes_detail_and_recruiting_links(inline):
    name = 'Mennat El-\u200bAssady'
    role = 'Assistant Professor'
    header = f'<p><b>{name}</b>{role if inline else ""}</p>'
    next_line = '' if inline else role + '<br>'
    page = header + f'''<p>{next_line}
      <a href="https://research.example.edu/ada"><span>external page</span>More details<span>call_made</span></a>
      <a href="https://research.example.edu/apply">Apply for a position</a></p>
      <p><b>Other Person</b></p><p>Full Professor<br><a href="/person-detail/other">More details</a></p>'''
    rows = F.eth_infk_bold(page)
    assert [(e['name_listed'], e['titles']) for e in rows] == [
        ('Mennat El-Assady', [role]), ('Other Person', ['Full Professor'])]
    assert rows[0]['quote_name'] == name
    assert rows[0]['homepage'] == 'https://research.example.edu/ada'
    assert R.quote_of(f'{name} {role} Other Person Full Professor', rows[0], page)
