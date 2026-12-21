"""An abstract must not borrow the full journal edition's page count through its title."""
import collections
from copy import deepcopy

from pihier import papers


def test_same_abstract_is_excluded_for_both_labs_before_journal_edition_merge():
    title = 'Documentation-based functional constraint generation for library methods'
    abstract = dict(oa='https://openalex.org/W4293107926', doi='10.1109/icst53961.2022.00056',
                    title=title, year=2022, type='conference-abstract', venue='ICST',
                    byline=['Author One', 'Author Two', 'Author Three'])
    first = dict(abstract, pi='First PI')
    second = dict(abstract, pi='Second PI')
    journal = dict(second, oa='https://openalex.org/W3184717252', doi='10.1002/stvr.1785',
                   year=2021, type='article', venue='Software Testing Verification and Reliability')
    pages = dict(doi={'First PI': {abstract['doi']: (1, True)},
                      'Second PI': {journal['doi']: (14, False)}},
                 title={'First PI': {}, 'Second PI': {papers.norm_title(title): (14, False)}})
    reviews = {abstract['oa']: dict(match={'doi': abstract['doi']}, title=title, year=2022, count=1)}
    counts = collections.Counter()
    kept, _ = papers.drop_not_papers(deepcopy([first, second, journal]),
                                     {'First PI': {}, 'Second PI': {}}, counts, pages, page_reviews=reviews)
    assert kept == [journal]
    assert counts['not_paper:conference_abstract'] == 2
    assert counts['publisher_page_range_overrides'] == 2


def test_review_supplies_missing_extent_without_applying_to_another_work_id():
    row = dict(pi='Ada', oa='https://openalex.org/W1', doi='10.1109/example', title='A Computing Study',
               year=2022, type='conference-abstract', venue='ICST', byline=['Ada', 'Grace', 'Lin'])
    another = dict(row, oa='https://openalex.org/W2')
    review = {row['oa']: dict(match={'doi': row['doi']}, title=row['title'], year=2022, count=1)}
    counts = collections.Counter()
    kept, _ = papers.drop_not_papers(deepcopy([row, another]), {'Ada': {}}, counts, page_reviews=review)
    assert kept == [another]
    assert counts['not_paper:conference_abstract'] == 1
