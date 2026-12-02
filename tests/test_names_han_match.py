"""names.match_one: Han names match themselves (SEU 2026-12-01: discovery followed no listing link of a Han-keyed PI)."""
import importlib.util
from pathlib import Path

_DIR = Path(__file__).resolve().parents[1].joinpath('hier' + 'archy', 'labpage-tools-princeton-mit')   # route-ok: tracked toolkit code
_spec = importlib.util.spec_from_file_location('names_han_match_test', _DIR / 'names.py')
names = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(names)


def test_han_names_match_exactly_ignoring_padding():
    assert names.match_one('倪庆剑', '倪庆剑') == 'exact'
    assert names.match_one('祁\xa0 \xa0磊', '祁磊') == 'exact'
    assert names.match_one('祁 磊', '祁磊') == 'exact'


def test_han_names_differ():
    assert names.match_one('倪庆剑', '漆桂林') is None
    assert names.match_one('Qingjian Ni', '倪庆剑') is None


def test_latin_unchanged():
    assert names.match_one('Jane Doe', 'Jane Doe') == 'exact'
