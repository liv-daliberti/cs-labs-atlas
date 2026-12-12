import hashlib
import json
import sqlite3
import zlib

import pytest

import census_build as C
import listing_formats as F


@pytest.mark.parametrize("link, expected", [("javascript::", None),
                                             ("../info/person.htm", "https://u.edu/info/person.htm")])
def test_reviewed_heading_uses_native_http_profile_interpretation(tmp_path, monkeypatch, link, expected):
    url = "https://u.edu/faculty/all.htm"
    item = {"treename": "全体教师", "showTitle": "张莉", "fields": {"zc": "教授"}, "url": link}
    html = '<ul id="showdatainfo"></ul><script>var ret = ' + json.dumps([item], ensure_ascii=False) + ';</script>'
    raw = html.encode()
    sha = hashlib.sha256(raw).hexdigest()
    entry, = F.beihang_faculty_embedded(html)
    quote = entry["quote_raw"]
    path = tmp_path / "raw.sqlite"
    with sqlite3.connect(path) as db:
        db.execute("create table captures(capture_url,http_status,sha256,raw_zlib,text)")
        db.execute("create table live(url,status,sha256,raw_zlib,text)")
        db.execute("insert into live values(?,?,?,?,?)", (url, 200, sha, zlib.compress(raw), ""))
    monkeypatch.setattr(C.P, "data", lambda *args: path)
    row = {"name": "张莉", "profile": expected, "capture_url": url, "sha256": sha, "quote": quote}
    evidence = {"url": url, "sha256": sha, "format": "beihang_faculty_embedded",
                "name_listed": "张莉", "profile": expected, "quote": quote}
    doc = {"school": "fixture", "source_names": [{"canonical_name": "张莉 [CS]", "evidence": [evidence]}]}
    result, = C.reviewed_source_names("fixture", [row], doc)
    assert result["name"] == "张莉 [CS]"
    assert result["profile"] == expected
