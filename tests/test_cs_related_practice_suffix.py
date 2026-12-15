"""A professor's own Practice qualifier survives bounded source-rank parsing."""
import pytest

import cs_related_school as C


def evidence(text, name='Alex Example', single_person=False):
    pages = [('BME', 'https://example.edu/people/alex', 'a' * 64, '20261215', text)]
    return C.faculty_evidence(pages, [name], single_person=single_person)


@pytest.mark.parametrize('prefix', ['', 'Associate ', 'Assistant '])
@pytest.mark.parametrize('suffix', ['of the Practice', 'of Practice', 'OF THE PRACTICE'])
@pytest.mark.parametrize('single_person', [False, True])
def test_practice_is_qualified_after_each_professor_rank(prefix, suffix, single_person):
    text = 'Alex Example ' + prefix + 'Professor ' + suffix + ' in Biomedical Engineering'
    rows = evidence(text, single_person=single_person)
    assert len(rows) == 1
    assert rows[0]['ladder'] is False
    assert suffix in rows[0]['quote']


def test_exact_mark_palmeri_headline_retains_qualification():
    text = ('Mark L. Palmeri CV CV Professor of the Practice in the Department of Biomedical Engineering '
            'Biomedical Engineering mark.palmeri@duke.edu')
    rows = evidence(text, name='Mark Palmeri', single_person=True)
    assert len(rows) == 1
    assert rows[0]['ladder'] is False
    assert 'Professor of the Practice' in rows[0]['quote']


@pytest.mark.parametrize('own_title', ['Professor', 'Associate Professor', 'Professor of Engineering'])
@pytest.mark.parametrize('single_person', [False, True])
def test_another_person_practice_title_does_not_downgrade_ordinary_faculty(own_title, single_person):
    text = 'Alex Example ' + own_title + ' Send Email Bella Other Professor of the Practice'
    rows = evidence(text, single_person=single_person)
    assert len(rows) == 1
    assert rows[0]['ladder'] is True
    assert 'Bella Other' not in rows[0]['quote']


def test_later_practice_appointment_does_not_replace_primary_ordinary_role():
    rows = evidence('Alex Example Associate Professor of Engineering and Professor of the Practice in Music',
                    single_person=True)
    assert len(rows) == 1
    assert rows[0]['ladder'] is True
