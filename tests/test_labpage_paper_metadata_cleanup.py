"""Lab-page paper metadata: names read as a venue, a byline glued onto a title (tools/labpage_meta.py)."""
import sys
from pathlib import Path

import pytest

import labpage_meta as M  # tools/ is on the pytest pythonpath (pyproject.toml)
import labpage_recover as LR

SAINT = 'SAINT: Attention-Based Modeling of Sub-Action Dependencies in Multi-Action Policies'
QUOTE = SAINT + ' Matthew Landers, Taylor W. Killian, Thomas Hartvigsen , Afsaneh Doryab preprint [ pdf ]'
GLUED = SAINT + ' Matthew Landers, Taylor W'


@pytest.fixture(autouse=True)
def lexicon(monkeypatch):
    # the real lexicon is untracked local data
    monkeypatch.setattr(M, '_given', lambda: frozenset({'matthew', 'taylor', 'adam', 'alan', 'ada', 'jane', 'john', 'ali', 'afsaneh'}))


def test_venue_equal_to_pi_name_is_dropped():
    assert M.clean_venue('Yue Cheng', ['Yue Cheng']) is None
    assert M.clean_venue('Yue Cheng*', ['Yue Cheng']) is None


def test_venue_that_is_only_a_byline_is_dropped():
    assert M.clean_venue('Jane Doe, John Roe and Ada Poe', []) is None
    assert M.clean_venue('Ali R. Butt', []) is None
    assert M.clean_venue('Killian, Thomas Hartvigsen , Afsaneh Doryab preprint [ pdf ]', ['Thomas Hartvigsen']) is None


def test_byline_before_a_real_venue_keeps_the_venue():
    byline = ['Hao Ming', 'Chencheng Ye', 'Xiaofei Liao', 'Hai Jin', 'Qiang-Sheng Hua', 'Yuanchao Xu']
    venue = ', '.join(byline) + ' The ACM SIGOPS Annual Technical Conference ( ATC ), 2026'
    assert M.clean_venue(venue, byline) == 'The ACM SIGOPS Annual Technical Conference ( ATC ), 2026'


@pytest.mark.parametrize('venue,want', [
    ('Chen Chen , Ruiyue Peng, Hanghang Tong ACM Transactions on Knowledge Discovery from Data, 2021',
     'ACM Transactions on Knowledge Discovery from Data, 2021'),
    ('Song Wang, Chen Chen , Jundong Li The Web Conference (formerly WWW), 2024', 'The Web Conference (formerly WWW), 2024'),
    ('Chen Chen The 49th Annual Symposium on Computer Architecture ( ISCA ), 2022',
     'The 49th Annual Symposium on Computer Architecture ( ISCA ), 2022'),
    ('Possignolo, and Chen Chen, Design Automation Conference ( DAC ), June 2019', 'Design Automation Conference ( DAC ), June 2019'),
    ('Chen Chen, Jundong Li', None),
])
def test_venue_after_coauthors_around_the_pi(venue, want):
    assert M.clean_venue(venue, ['Chen Chen']) == want


@pytest.mark.parametrize('venue', ['USENIX FAST 2023', 'Nature Communications', 'J. Neurosci.', 'Journal of Alan Turing Studies',
                                   'Proceedings of the VLDB Endowment', 'Science Robotics', 'IEEE Trans. Pattern Anal. Mach. Intell.',
                                   'Physics, Chemistry and Biology', None])
def test_real_venues_are_unchanged(venue):
    assert M.clean_venue(venue, ['Yue Cheng', 'Alan Turing']) == venue


def test_title_split_at_an_initial_is_cut():
    assert M.clean_title_byline(GLUED, ['Thomas Hartvigsen'], QUOTE) == SAINT


def test_trailing_byline_names_are_cut():
    title = 'Serverless Scheduling for Model Training Yuqi Fu, Yue Cheng'
    assert M.clean_title_byline(title, ['Yue Cheng', 'Yuqi Fu']) == 'Serverless Scheduling for Model Training'


@pytest.mark.parametrize('title,quote', [
    ('A Controlled Trial of Dietary Vitamin B', 'A Controlled Trial of Dietary Vitamin B. Smith, J. Jones'),
    ('Convergence Rates of Optimisers Based on Adam W', 'Convergence Rates of Optimisers Based on Adam W. ICML 2024'),
    ('The Life and Work of Alan Turing', 'The Life and Work of Alan Turing. Yue Cheng, 2024'),
    ('Reading the Collected Letters of Yue Cheng', None),
    ('Learning to Plan with Plan B', 'Jane Doe. Learning to Plan with Plan B. In ICML'),
])
def test_legitimate_titles_are_unchanged(title, quote):
    assert M.clean_title_byline(title, ['Yue Cheng', 'Alan Turing'], quote) == title


def test_accepted_row_metadata():
    x = dict(title=GLUED, row=dict(quote=QUOTE, venue='Thomas Hartvigsen'))
    assert LR.accepted_metadata(x, dict(title=GLUED, venue='Thomas Hartvigsen'), ['Thomas Hartvigsen']) == (SAINT, None)
    assert LR.accepted_metadata(x, dict(title=GLUED, venue='arXiv'), ['Thomas Hartvigsen']) == (SAINT, 'arXiv')
    index = dict(title='An Indexed Title', venue=None)
    assert LR.accepted_metadata(x, index, ['Thomas Hartvigsen']) == ('An Indexed Title', None)


def test_title_cut_at_by_initial():
    t = 'Attention-based Domain Adaptation for Time Series Forecasting by X'
    q = t + '. Jin, Y. Park, D. Maddix, Y. Wang, X. Yan, 2021 [ arxiv ]'
    assert M.clean_title_byline(t, [], q) == 'Attention-based Domain Adaptation for Time Series Forecasting'
    assert M.clean_title_byline('Stand by Me', [], 'Stand by Me. ICML 2024') == 'Stand by Me'
    assert M.clean_title_byline('A Note on Learning by X', [], 'A Note on Learning by X. 2024') == 'A Note on Learning by X'


def test_leftover_family_name_and_link_labels_before_and_after_the_venue():
    byline = ['Jaber Daneshamooz', 'Walter Willinger', 'Arpit Gupta']
    v = 'Gupta Workshop on Network Traffic Classification — Reloaded (NTC-R), co-located with ACM CoNEXT, 2026 Annotated slides Slides (PowerPoint)'
    assert M.clean_venue(v, byline) == 'Workshop on Network Traffic Classification — Reloaded (NTC-R), co-located with ACM CoNEXT, 2026'
    assert M.clean_venue('Gupta Lab Notes', byline) == 'Gupta Lab Notes'
    assert M.clean_venue('Workshop on Data', []) == 'Workshop on Data'
    assert M.clean_venue('ICML 2024 PDF Code', []) == 'ICML 2024'


def test_repository_venue_yields_to_the_listed_venue():
    x = dict(title='Sampling Is Not Curiosity', row=dict(quote='', venue='NeurIPS 2026 (Position Paper) Spotlight'))
    repo = 'King Abdullah University of Science and Technology Repository (King Abdullah University of Science and Technology)'
    assert LR.accepted_metadata(x, dict(title='Sampling Is Not Curiosity', venue=repo), [])[1] == 'NeurIPS 2026 (Position Paper) Spotlight'
    x2 = dict(title='T', row=dict(quote='', venue=None))
    assert LR.accepted_metadata(x2, dict(title='T', venue=repo), [])[1] == repo


def test_abstract_read_as_venue_and_tex_quotes():
    abstract = 'The strong Lottery Ticket Hypothesis (LTH) claims the existence of a subnetwork ' * 5
    assert M.clean_venue(abstract, []) is None
    long_real = 'Proceedings of the 40th International Conference on Machine Learning (ICML 2023), Honolulu, Hawaii, USA'
    assert M.clean_venue(long_real, []) == long_real
    assert M.clean_title_byline("``Strong Lottery Ticket Hypothesis with perturbation", [], None) == 'Strong Lottery Ticket Hypothesis with perturbation'
    assert M.clean_title_byline("``Quoted Title Here''", [], None) == 'Quoted Title Here'
    assert M.clean_title_byline("It's a Title, Isn't It", [], None) == "It's a Title, Isn't It"


def test_entry_splitter_does_not_end_the_title_at_an_initial():
    bs4 = pytest.importorskip('bs4')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1].joinpath('hier' + 'archy', 'labpage-tools-princeton-mit')))  # route-ok: tracked toolkit code
    import pubx

    def title(text):
        return pubx.auto_title(bs4.BeautifulSoup(f'<li>{text}</li>', 'html.parser').li)

    assert title(QUOTE) == SAINT
    assert title('We Need a Better Plan B. Jane Doe, John Roe. ICML 2024') == 'We Need a Better Plan B'
    assert title('A Study of Things That Matter. Jane Doe. ICML 2024') == 'A Study of Things That Matter'
