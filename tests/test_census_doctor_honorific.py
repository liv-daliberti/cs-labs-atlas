from census_build import merge_people


def row(name, year, role):
    return {"name": name, "observed": str(year), "rank": role, "quote": name + " " + role}


def test_doctor_title_does_not_bind_distinct_given_names():
    rows = [row("Dr. Annie Wu", 2020, "ladder"),
            row("Dr. Di Wu", 2021, "emeritus"),
            row("Annie Wu", 2022, "ladder")]
    groups = merge_people(rows)
    assert [g["names"] for g in groups] == [["Dr. Annie Wu", "Annie Wu"], ["Dr. Di Wu"]]
    assert groups[0]["rows"] == [rows[0], rows[2]]
    assert groups[1]["rows"] == [rows[1]]


def test_doctor_title_does_not_reduce_full_given_names_to_initials():
    rows = [row("Dr. John Smith", 2020, "ladder"),
            row("Dr Jane Smith", 2021, "adjunct")]
    assert len(merge_people(rows)) == 2
