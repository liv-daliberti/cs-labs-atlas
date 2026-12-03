import listing_formats as F
from listing_rows import rank_of

# Excerpts of stored Wayback captures (www.ed.ac.uk/informatics/people/academic, 2016-06-08; people.inf.ed.ac.uk/academic.html, 2024-12-07).
LIST_2016 = '''
<h1 itemprop="headline" class="page-header">Academic Staff</h1>
<h2>Category</h2>
    <ul>
    <li>Academic</li><li><a href="http://www.ed.ac.uk/schools-departments/informatics/people/administrative">Administrative</a></li>
    </ul>
  <h2>Academic</h2>
  <div class="inf-people">
  <ul>
  <li>
    <a href="http://www.inf.ed.ac.uk/people/staff/Aggelos_Kiayias.html">Aggelos Kiayias</a>
  </li>
  <li>
    <a href="http://www.inf.ed.ac.uk/people/staff/Maria_Lapata.html">Mirella Lapata</a>
  </li>
  </ul>
  </div>
'''

TABLE_2024 = '''
<div><table class="infotab table table-striped" summary="Contact information for Academic Staff at the School of Informatics"><tbody><tr><th><p>Name</p></th><th><p>Position</p></th><th><p>Email</p></th><th><p>Room</p></th><th><p>Phone</p></th></tr><tr><td><p><a href="/Adam_Carter.html">Adam Carter</a></p></td><td><p>Programme Manager</p></td><td><p><a href="mailto:a.carter@epcc.ed.ac.uk">a.carter@epcc.ed.ac.uk</a></p></td><td><p></p></td><td><p></p></td></tr><tr><td><p><a href="/Adam_Lopez.html">Adam Lopez</a></p></td><td><p>Reader</p></td><td><p><a href="mailto:alopez@inf.ed.ac.uk">alopez@inf.ed.ac.uk</a></p></td><td><p>IF-4.19</p></td><td><p></p></td></tr><tr><td><p><a href="/Aggelos_Kiayias.html">Aggelos Kiayias</a></p></td><td><p>Chair in Cyber Security and Privacy</p></td><td><p><a href="mailto:Aggelos.Kiayias@ed.ac.uk">Aggelos.Kiayias@ed.ac.uk</a></p></td><td><p>IF-4.20</p></td><td><p><a href="tel:+441316513837">513837</a></p></td></tr></tbody></table></div>
'''


def test_inf_people_list_is_names_only_and_skips_the_category_menu():
    fmt, rows = F.parse(LIST_2016)
    assert fmt == 'edinburgh_inf_people_list'
    assert [r['name_listed'] for r in rows] == ['Aggelos Kiayias', 'Mirella Lapata']
    assert rows[0]['titles'] == ['Academic'] and rank_of(rows[0]['titles']) == 'other'
    assert rows[0]['homepage'].endswith('/Aggelos_Kiayias.html')
    assert F.parse(LIST_2016.replace('inf-people', 'other'), 'edinburgh_inf_people_list')[1] == []


def test_inf_infotab_keeps_name_and_position_and_drops_contacts():
    fmt, rows = F.parse(TABLE_2024)
    assert fmt == 'edinburgh_inf_infotab'
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Adam Carter', ['Programme Manager']), ('Adam Lopez', ['Reader']), ('Aggelos Kiayias', ['Chair in Cyber Security and Privacy'])]
    assert 'alopez' not in str(rows) and '513837' not in str(rows) and 'IF-4.19' not in str(rows)


def test_uk_ranks_with_the_charter_rank_words():
    rw = dict(ladder=r"\b(?:professor|chair|personal\s+chair|reader|senior\s+lecturer|lecturer|chancellor.s\s+fellow)\b",
              teaching=r'\buniversity\s+tutor|\bteaching\s+(?:fellow|lecturer|professor)', adjunct=r'\bhonorary\b')
    assert rank_of(['Reader'], rw) == 'ladder'
    assert rank_of(['Lecturer in Software Engineering'], rw) == 'ladder'
    assert rank_of(["Chancellor's Fellow in Quantum Computation"], rw) == 'ladder'
    assert rank_of(['Personal Chair of Machine Learning & Artificial Intelligence'], rw) == 'ladder'
    assert rank_of(['University Tutor'], rw) == 'teaching'
    assert rank_of(['Honorary Professor'], rw) == 'adjunct'
    assert rank_of(['Programme Manager'], rw) == 'other'


def test_one_slot_format_reads_both_eras():
    assert [r['name_listed'] for r in F.parse(LIST_2016, 'edinburgh_inf_any')[1]] == ['Aggelos Kiayias', 'Mirella Lapata']
    assert [r['titles'] for r in F.parse(TABLE_2024, 'edinburgh_inf_any')[1]][1] == ['Reader']
