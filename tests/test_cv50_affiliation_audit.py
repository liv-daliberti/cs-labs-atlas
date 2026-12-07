"""A PI must never inherit an unmarked coauthor's university from page one."""
import cv50_affiliation_audit as A


def case():
    return dict(rank=10, school='uiuc', pi='Bo Li', pi_record={'names': ['Bo Li']})


def row():
    return dict(pi='Bo Li', title='Testing private language models', byline=['Bo Li'], evidence={'basis': 'page1_open'})


def test_unmarked_chicago_author_cannot_borrow_uiuc_coauthor():
    text = ('Testing private language models\n'
            'Chulin Xie                         Bo Li\n'
            'University of Illinois             University of Chicago\n'
            'Urbana-Champaign\nAbstract\n')
    result, reason = A.qualify(row(), case(), [{'text': text}])
    assert result is None
    assert reason == 'original_pdf_pi_school_binding_unconfirmed'


def test_explicit_wrong_author_marker_is_held():
    text = ('Testing private language models\nChulin Xie1   Bo Li2\n'
            '1 University of Illinois Urbana-Champaign\n2 University of Chicago\n')
    assert A.qualify(row(), case(), [{'text': text}])[0] is None


def test_original_marker_binding_is_retained():
    text = ('Testing private language models\nBo Li1\n'
            '1 University of Illinois Urbana-Champaign\n2 University of Chicago\n')
    document = dict(text=text, url='https://example.edu/paper.pdf', sha256='a' * 64, source_file='/original.pdf')
    result, reason = A.qualify(row(), case(), [document])
    assert reason == 'explicit_original_binding'
    assert result['evidence']['quotes'][1].startswith('1 University of Illinois')


def test_primary_contradiction_overrides_structured_metadata():
    value = row(); value['evidence']['basis'] = 'openalex_authorship'
    value['evidence']['openalex_work'] = dict(id='https://openalex.org/W1', authorships=[dict(
        raw_author_name='Bo Li', raw_affiliation_strings=['University of Illinois Urbana-Champaign'],
        institutions=[dict(id='https://openalex.org/' + A.INST['uiuc'], display_name='University of Illinois Urbana-Champaign')])])
    assert A.qualify(value, case(), [])[0] is not None
    text = 'Testing private language models\nBo Li2\n1 University of Illinois Urbana-Champaign\n2 University of Chicago\n'
    assert A.qualify(value, case(), [{'text': text}])[0] is None


def test_old_arxiv_first_version_cannot_prove_later_affiliation():
    value = row(); value['year'] = 2024
    text = 'Testing private language models\nBo Li1\n1 University of Illinois Urbana-Champaign\n'
    document = dict(text=text, url='https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/1701/1701.12345v1.pdf')
    assert A.qualify(value, case(), [document])[0] is None
