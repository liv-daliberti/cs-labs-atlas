import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hierarchy' / 'labpage-tools-princeton-mit'))
import names  # noqa: E402


def test_han_names_match_exactly_ignoring_padding():
    assert names.match_one('倪庆剑', '倪庆剑') == 'exact'
    assert names.match_one('祁\xa0 \xa0磊', '祁磊') == 'exact'
    assert names.match_one('祁 磊', '祁磊') == 'exact'


def test_han_names_differ():
    assert names.match_one('倪庆剑', '漆桂林') is None
    assert names.match_one('Qingjian Ni', '倪庆剑') is None


def test_latin_unchanged():
    assert names.match_one('Jane Doe', 'Jane Doe') == 'exact'
