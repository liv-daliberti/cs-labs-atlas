import listing_rows as R
import school_config as S


def test_printed_chinese_rank_spaces_preserve_classification():
    words = S.get('tsinghua')['census']['rank_words']
    for title in ['教授', '教 授', '副教授', '副教 授']:
        assert R.rank_of([title], words) == 'ladder'
    for title in ['讲师', '讲 师', '助 教']:
        assert R.rank_of([title], words) == 'lecturer'
    assert R.rank_of(['研 究 员'], words) == 'research'
    assert R.rank_of(['教学系列'], words) == 'other'
