"""D-0209 (owner 2026-12-18): teaching-track titles with a rank word between ('Teaching Assistant Professor', 'Instructional Associate
Professor') or after ('Assistant Professor of Teaching') are teaching, not ladder; plain professor titles stay ladder."""
import listing_rows as LR


def test_teaching_titles_with_rank_words_are_teaching():
    for t in ('Teaching Assistant Professor', 'Teaching Associate Professor', 'Teaching Professor', 'Instructional Assistant Professor',
              'Instructional Associate Professor, Computer Science & Engineering', 'Assistant Professor of Teaching',
              'Associate Professor of Teaching', 'Professor of Teaching', 'Clinical Associate Professor', 'Professor of the Practice'):
        assert LR.rank_of([t]) == 'teaching', t


def test_ladder_titles_stay_ladder():
    for t in ('Professor', 'Assistant Professor', 'Associate Professor of Computer Science', 'SUNY Distinguished Professor',
              'Professor and Chair'):
        assert LR.rank_of([t]) == 'ladder', t
