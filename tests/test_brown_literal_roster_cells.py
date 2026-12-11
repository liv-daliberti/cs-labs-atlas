import listing_formats as F
import listing_rows as R


def test_brown_inline_cells_preserve_printed_name_and_role():
    html = """<div id="body-content"><h2>Professors (Research)</h2><table>
    <tr><td><a href="/rajind">R</a>ajind Mendis</td>
        <td>Assistant Professor of Engineering (Research)</td><td>Private office</td></tr>
    <tr><td><a href="/jay">Gregory Jay</a>, M.D., PhD</td>
        <td>Professor of Engineering (Research) and Professor of Emergency Medicine</td></tr>
    <tr><td><a href="/eric">Eric Suuberg</a></td>
        <td><span>Professor of Engineering</span>; Associate Director<br>Co-Director</td></tr>
    </table><h2>Unrelated footer</h2>Professor of Mathematics</div>"""
    entries = F.brown_engn_old_table(html)
    assert [e['name_listed'] for e in entries] == ['Rajind Mendis', 'Gregory Jay, M.D., PhD', 'Eric Suuberg']
    assert entries[2]['titles'] == ['Professor of Engineering; Associate Director Co-Director']
    flat = ' '.join(' '.join(text for _, text in R.html_extract.blocks(html.encode(), 'text/html', 'https://brown.edu/')).split())
    assert all(R.quote_of(flat, e) for e in entries)
    assert all('Private office' not in str(e) and 'Mathematics' not in str(e) for e in entries)
