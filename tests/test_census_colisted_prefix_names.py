from census_build import merge_people


def row(name, year, sha):
    return {"name": name, "observed": str(year), "rank": "ladder", "quote": name, "sha256": sha}


def test_prefix_names_printed_on_one_page_are_two_people():
    # UNC and CU Boulder list 'Daniel Szafir, Danielle Szafir' side by side (2026-12-17)
    rows = [row("Daniel Szafir", 2022, "a"), row("Danielle Szafir", 2022, "a"),
            row("Daniel Szafir", 2023, "b"), row("Danielle Szafir", 2023, "b")]
    groups = merge_people(rows)
    assert sorted(g["names"] for g in groups) == [["Daniel Szafir"], ["Danielle Szafir"]]
    assert all(len(g["rows"]) == 2 for g in groups)


def test_prefix_names_on_different_pages_still_merge():
    rows = [row("Raj Nadakuditi", 2020, "a"), row("Rajesh Nadakuditi", 2021, "b")]
    assert [g["names"] for g in merge_people(rows)] == [["Raj Nadakuditi", "Rajesh Nadakuditi"]]
