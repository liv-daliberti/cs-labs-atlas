"""A reviewed source-name binding may store a page-relative profile link as listed (ZJU redir.php); the builder resolves
entries against the page's original URL, so the evidence profile must resolve identically (2026-12-01 regression)."""
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import census_build as C  # noqa: E402


def test_wayback_relative_profile_resolves_like_entries():
    url = 'https://web.archive.org/web/20260315201406id_/http://www.cs.zju.edu.cn/csen/27003/list.htm'
    rel = '/_upload/tpl/04/be/1214/template1214/redir.php?catalog_id=714638&object_id=714741'
    base = C.wayback_original(url)
    assert base == 'http://www.cs.zju.edu.cn/csen/27003/list.htm'
    joined = urllib.parse.urljoin(base, rel)
    assert joined.startswith('http://www.cs.zju.edu.cn/_upload/')
    assert urllib.parse.urljoin(base, joined) == joined
    assert urllib.parse.urljoin(base, 'https://yaoxiangding.github.io/') == 'https://yaoxiangding.github.io/'
