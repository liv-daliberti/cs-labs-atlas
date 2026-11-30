"""Round-2 membership guards (2026-11-29 hand rounds: CUHK, UCSD, Cornell, ETH Zurich)."""
import labpage_audit as LA  # noqa: E402


def test_pi_own_name_is_not_a_student():
    p = dict(pi='Henrik I. Christensen', names=['Henrik I. Christensen'])
    q = 'Raheema , Julian; Christensen , Henrik Iskov (2024). Autonomous Exploration; Jing-Yan Liao, Henrik Iskov Christensen (2024). OSM vs HD Maps'
    assert LA.is_pis_own_name(p, 'Henrik Iskov', q)
    assert LA.is_pis_own_name(p, 'Henrik Christensen')
    assert not LA.is_pis_own_name(p, 'Henrik Ivanov', 'Henrik Ivanov, PhD student')   # a different student sharing a given name and the initial
    assert not LA.is_pis_own_name(p, 'Hongzhan Yu', 'Hongzhan Yu , Seth Farrell')
    assert LA.round2_member_guard('ucsd', p, 'Henrik Iskov', dict(quote=q, head='Alumni'))[0] == 'not_a_student'


def test_non_student_own_section_headings():
    p = dict(pi='X Y')
    for head, nm in (('Current staff members', 'Tenghui Lin'), ('Staff > Senior Research Staff', 'Anton Kratz'), ('Administration', 'Natalie Araya'),
                     ('Project and Research Assistance', 'Stephanie Marino'), ('Past Visitors', 'Petr Listov'), ('Postdoctoral researchers', 'Verena Haeberle'),
                     ('Thesis committees Current', 'Ann Lee'), ("Other students I've been recently working with", 'Ann Lee'), ('Collaborators', 'Ann Lee')):
        r = LA.round2_member_guard('cuhk', p, nm, dict(head=head, role='phd', quote=nm))
        assert r and r[0] == 'not_a_student', head


def test_student_headings_still_pass():
    p = dict(pi='X Y')
    for head in ('Ph.D. Students', 'Current Students', 'Alumni > Doctoral Students', 'Graduate Students and Postdocs', 'Master Students'):
        assert LA.round2_member_guard('cuhk', p, 'Ann Lee', dict(head=head, role='phd', quote='Ann Lee')) is None, head
    # a visitor stays allowed through the explicit visiting path only
    assert LA.round2_member_guard('cuhk', p, 'Ann Lee', dict(head='Visitors', role='visiting', quote='Ann Lee')) is None
    assert LA.round2_member_guard('cuhk', p, 'Ann Lee', dict(head='Visitors', role='phd', quote='Ann Lee'))[0] == 'not_a_student'


def test_other_institution_cohort_heading():
    r = LA.round2_member_guard('cuhk', dict(pi='Yu Cheng'), 'Zhanpeng Shi', dict(head='Ph.D. Students @Shanghai Innovation Institute', role='phd', quote='Zhanpeng Shi'))
    assert r and r[0] == 'site_at_other_institution'
    assert LA.cohort_institution_heading('cuhk', 'Ph.D. Students at Shanghai Jiao Tong University')
    assert LA.cohort_institution_heading('cuhk', 'Ph.D. Students @CUHK') is None
    assert LA.cohort_institution_heading('cuhk', 'Ph.D. Students') is None
    assert LA.cohort_institution_heading('cuhk', 'Alumni @ Google') is None


def test_merged_names():
    assert LA.is_merged_name('Yulun Yao Suraaj Kanniwadi Hanxi')
    assert not LA.is_merged_name('Yulun Yao')
    assert not LA.is_merged_name('Mohammad Ali van der Berg')   # particles do not count
    assert not LA.is_merged_name('Jean-Pierre Marie Dupont')
    r = LA.round2_member_guard('cornell', dict(pi='Andrew Myers'), 'Yulun Yao Suraaj Kanniwadi Hanxi', dict(head='Current students', role='phd'))
    assert r and r[0] == 'name_unresolved'


def test_mphil_entry_is_masters():
    q = '冼樂浚, Lok-Tsun Sinn, Jimmy (M.Phil., 2016) " Measuring Shape Similarity'
    assert LA.degree_role('Lok-Tsun Sinn', dict(role='phd', quote=q)) == 'masters'
    assert LA.degree_role('Kin-Ming Wong', dict(role='phd', quote='王健明, Kin-Ming Wong (Ph.D., 2018) " Spherical')) is None
    assert LA.degree_role('Ann Lee', dict(role='postdoc', quote='Ann Lee (MSc, 2016)')) is None


def test_round2b_publication_line_split_postdoc_heading_and_lookback_lists():
    import labpage_audit as LA
    p = {'pi': 'Henrik I. Christensen', 'names': []}
    pub = {'quote': 'Henrik Iskov (2024). Autonomous Exploration and Mapping Payload Integrated on a Quadruped Robot . ISRR-2024. PDF', 'head': 'Graduated - PhDs', 'role': 'phd'}
    assert LA.round2_member_guard('ucsd', p, 'Henrik Iskov', pub)[0] == 'not_a_student'
    ok = {'quote': 'Graduated - PhDs Jane Roe (2024), now at Google', 'head': 'Graduated - PhDs', 'role': 'phd'}
    assert LA.round2_member_guard('ucsd', p, 'Jane Roe', ok) is None
    q = {'pi': 'Florian Dörfler', 'names': []}
    split = {'quote': 'Postd octoral researchers Ilia Shilov Feiran Zhao Verena Häberle', 'head': 'researchers', 'role': None}
    assert LA.round2_member_guard('ethz', q, 'Verena Häberle', split)[0] == 'not_a_student'
    mixed = {'quote': 'Postdocs: Ilia Shilov. PhD Students: Verena Häberle', 'head': 'PhD Students', 'role': 'phd'}
    assert LA.round2_member_guard('ethz', q, 'Verena Häberle', mixed) is None
    b = {'pi': 'David Bindel', 'names': []}
    row = {'quote': 'Samuel Speas (Applied Math)', 'head': 'Current', 'role': None}
    page = 'Students: Ana Lee (CS) Thesis committees Current Samuel Speas (Applied Math) Mohammad Mousavi (Mechanical Engineering)'
    assert LA.round2_member_guard('cornell', b, 'Samuel Speas', row, page_text=lambda: page)[0] == 'not_a_student'
    own = 'Thesis committees Past: Zed Old. My PhD students: Samuel Speas (Applied Math)'
    assert LA.round2_member_guard('cornell', b, 'Samuel Speas', row, page_text=lambda: own) is None
    g = {'pi': 'Paul Gölz', 'names': []}
    ww = "Other students I've been recently working with: Shayan Ranjbarzadeh (ORIE 3rd year),"
    r2 = {'quote': 'Shayan Ranjbarzadeh (ORIE 3rd year),', 'head': '4th year ORIE PhD', 'role': 'phd'}
    assert LA.round2_member_guard('cornell', g, 'Shayan Ranjbarzadeh', r2, page_text=lambda: ww)[0] == 'not_a_student'
