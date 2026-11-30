from listing_formats import ucsd_cse_info_cols
from listing_rows import rank_of


def test_faculty_membership_category_does_not_supply_a_professor_rank():
    import tomllib
    from pathlib import Path

    charter = tomllib.loads((Path(__file__).resolve().parents[1] / 'schools' / 'ucsd.toml').read_text())
    ranks = charter['census']['rank_words']
    assert rank_of(['Full'], ranks) == 'other'
    assert rank_of(['Faculty'], ranks) == 'other'
    assert rank_of(['Associate Professor'], ranks) == 'ladder'
    assert rank_of(['Associate Teaching Professor'], ranks) == 'teaching'
    assert rank_of(['Professor of Practice'], ranks) == 'teaching'


def test_historical_alumni_do_not_become_faculty_in_the_capture_year():
    html = '''
    <h2 class="block-title">Faculty</h2>
    <div class="faculty__info__col"><a href="/active"><h2>Active Person</h2></a>Professor<br>Office</div>
    <h2 class="block-title">Faculty Alumni</h2>
    <div class="faculty__info__col"><a href="/former"><h2>Former Person</h2></a>Professor<br>1996 - 2007</div>
    <div class="faculty__info__col"><a href="/another"><h2>Another Former</h2></a>Assistant Professor<br>2003 - 2006</div>
    <h2 class="block-title">Adjunct</h2>
    <div class="faculty__info__col"><a href="/adjunct"><h2>Adjunct Person</h2></a>Adjunct Professor<br>Office</div>
    <h2 class="block-title">Affiliated</h2>
    <div class="faculty__info__col"><a href="/affiliate"><h2>Affiliate Person</h2></a>Affiliate Professor (ECE)<br>Office</div>
    <h2 class="block-title">Emeritus</h2>
    <div class="faculty__info__col"><a href="/emeritus"><h2>Emeritus Person</h2></a>Professor Emeritus<br>Office</div>
    '''
    rows = ucsd_cse_info_cols(html)
    assert {r['name_listed']: r['titles'] for r in rows} == {
        'Active Person': ['Professor'],
        'Adjunct Person': ['Adjunct Professor'],
        'Affiliate Person': ['Affiliate Professor (ECE)'],
        'Emeritus Person': ['Professor Emeritus'],
    }
