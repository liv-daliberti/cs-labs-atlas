"""Round-3 student guards: the failures of the 2026-11-29 hand rounds 1 and 2 (CUHK, UCSD, Cornell, ETH Zurich), one fixture per failed row
and a control for each 'ok' neighbour that must still pass."""
import labpage_audit as LA  # noqa: E402

P = dict(pi='X Y', names=[])


def guard(school, name, quote, head, role='phd', text=None):
    return LA.round2_member_guard(school, P, name, dict(quote=quote, head=head, role=role), page_text=(lambda: text) if text is not None else None)


# ---- 1. per-entry non-student role
def test_entry_research_assistant_and_intern():
    t = 'PhD student 2026 - Alumni Shui JIANG (PhD 2022-2026) Sheng-Yen CHOU (Research Assistant 2024) Lei HSIUNG (Research Assistant 2023) Copyright'
    assert guard('cuhk', 'Sheng-Yen CHOU', 'Sheng-Yen CHOU (Research Assistant', 'Alumni', 'other', t)[0] == 'not_a_student'
    t = 'Next: Building something new Jinxiu Liu (2025 - 2026): research intern B.S. student at South China University of Technology, Ph.D. offers from Georgia Tech Next'
    assert guard('cuhk', 'Jinxiu Liu', 'Jinxiu Liu (2025 - 2026): research intern B.S.', 'Alumni', None, t)[0] == 'not_a_student'
    # no page text: the quote alone
    assert guard('cuhk', 'Jinxiu Liu', 'Jinxiu Liu (2025 - 2026): research intern B.S.', 'Alumni', None)[0] == 'not_a_student'
    for nm in ('Nisa Bostanci', 'Ataberk Olgun', 'Kalliopi Tzimi'):
        assert guard('ethz', nm, f'{nm} (Intern', 'Alumni', 'other')[0] == 'not_a_student'


def test_entry_arrow_to_postdoc_and_former_postdoc():
    t = 'Haoyuan Wu Jun 2023 - Jul 2024 MS @CUHK -> PhD @CUHK Yuyang Ye Sep 2021 - May 2024 PhD @Southeast Univ -> postdoc @CUHK Yuhao Leng Jun 2023'
    assert guard('cuhk', 'Yuyang Ye', 'Yuyang Ye Sep 2021', 'Alumni', 'phd', t)[0] == 'not_a_student'
    assert guard('cuhk', 'Haoyuan Wu', 'Haoyuan Wu Jun 2023', 'Alumni', 'phd', t) is None   # '-> PhD @CUHK' is a student path
    t = 'Current PhD Students Hannane Yaghoubizade Former Postdoc Matthias Poloczek, Uber Contact Information'
    assert guard('cornell', 'Matthias Poloczek', 'Matthias Poloczek, Uber', 'Current PhD Students', 'phd', t)[0] == 'not_a_student'
    assert guard('cornell', 'Hannane Yaghoubizade', 'Hannane Yaghoubizade Former', 'Current PhD Students', 'phd', t) is None


def test_later_postdoc_placement_is_not_an_entry_role():
    t = 'Alumni Jane Roe (PhD 2020), now postdoc at MIT. Joe Doe . PhD 2019 -> U. of Washington (postdoc) -> Georgia Tech'
    assert guard('ucsd', 'Jane Roe', 'Jane Roe (PhD 2020), now postdoc', 'Alumni', 'phd', t) is None
    assert guard('ucsd', 'Joe Doe', 'Joe Doe . PhD 2019', 'Alumni', 'phd', t) is None
    t = 'PhD Students Sushovan Das Post-doc Bas Niekel PhD student Ioannis PhD student'
    assert guard('ethz', 'Bas Niekel', 'Bas Niekel PhD student', 'PhD Students', 'phd', t) is None   # 'Post-doc' labels the previous person
    t = 'Postdocs Anya Fries Postdocs Mathieu Chevalley PhD students'
    assert guard('ethz', 'Anya Fries', 'Anya Fries', 'PhD students', 'phd', t) is None


# ---- 2. headings naming visitors, interns, researcher alumni, volunteers
def test_visitor_intern_headings_beat_the_word_students():
    for nm in ('Nisa Bostanci', 'Osman Boyaci'):
        assert guard('ethz', nm, nm, 'Visiting Guests, Students and Interns', 'phd')[0] == 'not_a_student'
    assert guard('ethz', 'Osman Boyaci', 'Osman Boyaci (Visiting PhD', 'Visiting Guests, Students and Interns', 'visiting') is None   # the explicit R-STU-17 path
    assert guard('cornell', 'Anna Effenberger', 'Anna Effenberger (undergraduate; 2021)', 'Undergraduates and Interns', 'undergraduate') is None   # a level word keeps interns
    assert guard('cuhk', 'Ann Lee', 'Ann Lee', 'Visiting Students', 'phd')[0] == 'not_a_student'


def test_researcher_alumni_and_volunteers_are_not_student_headings():
    assert guard('ethz', 'Rui Yang', 'Rui Yang 2020', 'Researcher Alumni', None)[0] == 'not_a_student'
    assert guard('ucsd', 'Manikya Varshney', 'Manikya Varshney (2022)', 'Graduate Students > Volunteers', 'phd')[0] == 'not_a_student'
    assert guard('ucsd', 'Ann Lee', 'Ann Lee', 'Researchers', None)[0] == 'not_a_student'
    assert guard('ucsd', 'Ann Lee', 'Ann Lee', 'Alumni Former MS researchers', None) is None   # a level word keeps the section
    assert guard('ethz', 'Ann Lee', 'Ann Lee', 'PhD Students', 'phd') is None


# ---- 3. masters heading
def test_masters_heading_gives_masters():
    for nm in ('Inês Borges Pereira', 'Alex Hess'):
        b = dict(quote=f'Master Project Students {nm}', head='Master Project Students', role='phd', role_basis='section_heading')
        assert LA.heading_masters_role(b) == 'masters'
        assert LA.round3_role_years(nm, b, None, 'none')[0]['role'] == 'masters'
    assert LA.heading_masters_role(dict(head='MS students', role='phd', role_basis='section_heading')) == 'masters'
    for head in ('M.S. and Undergraduate Students', 'Master and PhD Students', 'PhD Students > Master University of Southampton', 'PhD Students'):
        assert LA.heading_masters_role(dict(head=head, role='phd', role_basis='section_heading')) is None, head
    assert LA.heading_masters_role(dict(head='Master Students', role='masters', role_basis='section_heading')) is None


# ---- 4. alumni role from the later status
UCSD_LI = ('Students Current students: Xuanda Yang (PhD student), Zilu Li (PhD student, with Ravi Ramamoorthi ) Alumni: Trevor Hedstrom (Qualcomm), '
           'Yiwei Zhang (PhD student @ Waterloo), Shiyang Jia , Xinyuan Liang (Adobe), Mallikarjun Swamy (Samsung) ERSP students: We collaborate')


def test_alumni_role_from_later_status_is_withheld():
    for nm, q, basis in (('Yiwei Zhang', 'Yiwei Zhang (PhD', 'entry'), ('Xinyuan Liang', 'Xinyuan Liang (Adobe)', 'section_heading')):
        b = dict(quote=q, head='Students', role='phd', role_basis=basis, alumni=False)
        b2, _, _ = LA.round3_role_years(nm, b, None, 'none', UCSD_LI)
        assert b2['role'] is None and b2['alumni'] is True, nm
    cur = dict(quote='Xuanda Yang (PhD', head='Students', role='phd', role_basis='entry', alumni=False)
    assert LA.round3_role_years('Xuanda Yang', cur, None, 'none', UCSD_LI)[0]['role'] == 'phd'   # a current student keeps the role
    deg = dict(quote='Jane Roe (PhD 2020), now at Adobe', head='Alumni > PhD students', role='phd', role_basis='section_heading', alumni=True)
    assert LA.round3_role_years('Jane Roe', deg, [None, 2020], 'stated_in_entry', 'Alumni PhD students Jane Roe (PhD 2020), now at Adobe')[0]['role'] == 'phd'
    stated = dict(quote='Joe Doe (PhD, 2019) now at X', head='Alumni', role='phd', role_basis='entry', alumni=True)
    assert LA.round3_role_years('Joe Doe', stated, [None, 2019], 'stated_in_entry', 'Alumni Joe Doe (PhD, 2019) now at X')[0]['role'] == 'phd'   # a degree stated for this lab


# ---- 5. coauthor on a paper list
def test_coauthor_on_paper_list_is_not_a_member():
    q = 'Zexiang Xu ICLR 2025 [ www , pdf , code ]'
    assert guard('cornell', 'Zexiang Xu', q, 'Alumni', None)[0] == 'not_a_student'
    assert guard('cornell', 'Ann Lee', 'Ann Lee, Bob Roe et al.', 'Alumni', None)[0] == 'not_a_student'
    t = 'Alumni Jane Roe (PhD 2020), now at Google. Zexiang Xu , Jin Sun , Noah Snavely NeurIPS 2024 [ www , pdf ] Next'
    assert guard('cornell', 'Zexiang Xu', 'Zexiang Xu , Jin Sun', 'Alumni', None, t)[0] == 'not_a_student'
    assert guard('cornell', 'Jane Roe', 'Jane Roe (PhD 2020), now at Google.', 'Alumni', 'phd', t) is None


# ---- 6. thesis committees beyond 600 characters
def test_thesis_committee_list_beyond_600_chars():
    filler = ' '.join(f'Person{i} Name{i} (Applied Math)' for i in range(40))
    t = 'My students Ann Lee PhD 2020. Thesis committees Current Jiajun Bao (Applied Math) ' + filler + ' Yunxiang Zhang (Operations Research) Ann Zhang (Computer Science)'
    assert len(t) - t.find('Thesis committees') > 800
    for nm, q in (('Yunxiang Zhang', 'Yunxiang Zhang (Operations Research)'), ('Ann Zhang', 'Ann Zhang (Computer Science)'), ('Jiajun Bao', 'Jiajun Bao (Applied Math)')):
        assert guard('cornell', nm, q, 'Current', None, t)[0] == 'not_a_student', nm
    assert LA.lookback_nonmember_list(t, 'Ann Lee PhD 2020') is False
    # a student heading after the committee list frees the entries below it
    t2 = t + ' My PhD students Jane Roe (2024)'
    assert guard('cornell', 'Jane Roe', 'Jane Roe (2024)', 'My PhD students', 'phd', t2) is None
    # an entry that also appears outside the committee list is kept
    t3 = 'Advisees Ann Zhang (Computer Science) ' + t
    assert LA.lookback_nonmember_list(t3, 'Ann Zhang (Computer Science)') is False


# ---- 7. years
def test_from_year_is_a_start_year():
    assert LA.entry_years('(PhD, from 2022) Tao Zhong', 'Research Students')[0] == [2022, None]
    assert LA.entry_years('(PhD, from 2026)', 'Research Students') == ([2026, None], 'stated_in_entry')
    assert LA.entry_years('(PhD, from 2020 to 2022)', 'Alumni')[0] != [2020, None]
    assert LA.entry_years('Ph.D. - 2021 fall', 'Ph.D. Student')[0] == [2021, None]
    assert LA.entry_years('(PhD 2021)', 'Alumni')[0] == [None, 2021]


def test_graduation_year_under_a_graduated_list_is_an_end_year():
    t = 'phd students Paul Chung Ye Shu phd students graduated Ariana Mirian (Spring 2023) Louis DeKoven (Spring 2019) Neha Chachra (Winter 2016)'
    b = dict(quote='Louis DeKoven (Spring 2019)', head='phd students', role='phd', role_basis='section_heading', alumni=False)
    b2, ys, yb = LA.round3_role_years('Louis DeKoven', b, [2019, None], 'stated_in_entry', t)
    assert ys == [None, 2019] and b2['alumni'] is True
    cur = dict(quote='Paul Chung', head='phd students', role='phd', role_basis='section_heading', alumni=False)
    assert LA.round3_role_years('Paul Chung', cur, [2024, None], 'stated_in_entry', t)[1] == [2024, None]


def test_stale_page_blocks_the_capture_year():
    t = 'My current Ph.D students Yudong Wu Home | About Me This site was last updated 07/10/17'
    assert LA.page_last_updated_year(t) == 2017
    assert LA.page_last_updated_year('Last updated: October 2024') == 2024
    assert LA.page_last_updated_year('no date here') is None
