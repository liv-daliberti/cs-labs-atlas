import json

import listing_formats as F
import listing_rows as R


def test_joint_appointment_qualifier_belongs_to_its_own_record():
    def person(name, qualifier=None):
        row = {"treename": "全体教师", "showTitle": name, "fields": {"zc": "教授"},
               "showAbstract": "private biography and contact@example.edu"}
        if qualifier:
            row["showIntroTitle"] = qualifier
        return row

    html = '<ul id="showdatainfo"></ul><script>var ret = ' + json.dumps(
        [person("张莉", "双聘"), person("王力")], ensure_ascii=False) + ';</script>'
    joint, ordinary = F.beihang_faculty_embedded(html)
    assert joint["titles"] == ["教授", "双聘"]
    assert ordinary["titles"] == ["教授"]
    quote = R.quote_of("", joint, html)
    assert quote and "双聘" in quote and "contact" not in quote and "biography" not in quote
    assert R.rank_of(joint["titles"], {"adjunct": "双聘", "ladder": "教授"}) == "adjunct"
    assert R.quote_of("", joint, html.replace('"showIntroTitle": "双聘"', '"showIntroTitle": ""')) is None
    assert "双聘" not in R.quote_of("", ordinary, html)
