import listing_rows as R
import school_config as S


def test_printed_hebrew_handbook_roles_preserve_retired_and_unknown_ranks():
    words = S.get('tau')['census']['rank_words']
    assert R.rank_of(["פרופ'"], words) == 'ladder'
    assert R.rank_of(['Prof.'], words) == 'ladder'
    for title in ["פרופ' (אמריטוס)", "פרופ' (בדימוס)", 'מורה בכירה (בדימוס)']:
        assert R.rank_of([title], words) == 'emeritus'
    assert R.rank_of(['מורה בכירה'], words) == 'lecturer'
    assert R.rank_of(['ד"ר'], words) == 'other'
