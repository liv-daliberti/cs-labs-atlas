import csv
import gzip

import pytest

import progress_reconcile as R


def inventory(papers):
    return {"summary": {"school": "mit", "counted_at": "2026-12-19T00:00:00Z"}, "papers": papers}


def test_copies_use_only_exact_keys_and_hold_identity_conflicts():
    papers = [{"w": "a", "doi": "10.1/a", "y": 2020}, {"w": "b", "doi": "10.1/b", "y": 2021}, {"w": "c", "y": 2022}]
    result = R.reconcile_copies("mit", papers, inventory({
        "a": {"status": "downloaded", "doi": "https://doi.org/10.1/A", "year": 2020},
        "b": {"status": "downloaded", "doi": "10.1/other", "year": 2021},
        "doi:10.1/c": {"status": "downloaded", "year": 2022}}))
    assert result["confirmed"] == 1
    assert result["identityConflicts"] == 1
    assert result["unobserved"] == 1
    assert result["coverage"] == "partial"
    assert set(result["positiveRecords"]) == {"a"}


def test_inventory_dates_and_school_are_required():
    with pytest.raises(ValueError, match="school/date"):
        R.reconcile_copies("other", [], inventory({}))


def test_explicit_unique_openalex_alias_qualifies_but_doi_alone_does_not():
    paper = {"w": "native", "oa": "https://openalex.org/W1", "doi": "10.1/a", "y": 2020}
    record = {"oa": "https://openalex.org/W1", "doi": "10.1/a", "year": 2020, "status": "downloaded"}
    result = R.reconcile_copies("mit", [paper], inventory({"doi:10.1/a": record}))
    assert result["confirmed"] == 1 and result["exactOpenAlexAliases"] == 1
    record.pop("oa")
    assert R.reconcile_copies("mit", [paper], inventory({"doi:10.1/a": record}))["confirmed"] == 0


def test_ambiguous_openalex_aliases_are_held():
    paper = {"w": "native", "oa": "https://openalex.org/W1"}
    records = {k: {"oa": paper["oa"], "status": "downloaded"} for k in ["first", "second"]}
    result = R.reconcile_copies("mit", [paper], inventory(records))
    assert result["confirmed"] == 0 and result["unobserved"] == 1
    assert result["held"][0]["reason"] == "ambiguous_openalex_inventory_alias"


def test_zero_confirmed_and_unknown_are_distinct():
    papers = [{"w": "a", "y": 2020}]
    known = R.reconcile_copies("mit", papers, inventory({"a": {"status": "queued", "year": 2020}}))
    unknown = R.reconcile_copies("mit", papers, inventory({}))
    assert known["coverage"] == "complete"
    assert unknown["coverage"] == "partial"
    assert known["confirmed"] == unknown["confirmed"] == 0
    assert unknown["unobserved"] == 1


def test_duplicate_or_missing_work_keys_never_count_twice():
    result = R.reconcile_copies("mit", [{"w": "a"}, {"w": "a"}, {}], inventory({"a": {"status": "downloaded"}}))
    assert result["confirmed"] == 0
    assert result["unobserved"] == 3


def test_score_is_withheld_when_package_hashes_differ():
    result = R.score({}, {}, {}, ["pis.json"])
    assert result["status"] == "withheld" and result["value"] is None


def test_score_uses_exact_components_and_keeps_dates():
    gates = {str(i): {"gate": "pass", "checked_at_utc": "2026-12-19T00:00:00Z"} for i in range(10)}
    row = {"gates": gates, "stage3_done": 1, "stage3_total": 2}
    pub = {"counts": {"labs": 2, "papers": 4, "labsWithoutQualifyingStudents": 1, "labsWithPapers": 2}}
    result = R.score(row, pub, {"coverage": "complete", "confirmed": 3}, [])
    assert result["value"] == 72.5
    assert result["gateDates"]["3"] == "2026-12-19T00:00:00Z"
    assert R.score(row, pub, {"coverage": "partial"}, [])["value"] is None


def test_public_export_excludes_paths_quotes_and_reviewers():
    row = {"title": "Example", "status": "source_supported", "source_file": "/private/paper.pdf",
           "listing_quote": "private source excerpt", "reviewer": "worker", "url": "https://example.edu/paper",
           "source_url": "file:///private/source", "already_in_canonical": "true"}
    public = R.sanitize_discovery(row, "mit")
    assert set(public) == set(R.PUBLIC_COLUMNS)
    assert public["url"] == "https://example.edu/paper"
    assert public["source_url"] == ""
    assert public["review_status"] == "discovery_candidate_not_independently_admitted"
    assert not {"source_file", "listing_quote", "reviewer"}.intersection(public)


def test_code_projection_requires_native_identity_and_quoted_public_repository():
    paper = {"w": "paper1", "doi": "10.1/a", "y": 2020}
    review = {"status": "found", "fingerprint": "identity", "recorded_at": "2026-12-19T00:00:00Z",
              "repositories": [{"url": "https://github.com/example/code", "relationship": "author", "evidence_sha256": "a" * 64}],
              "evidence": [{"url": "https://example.edu/paper", "sha256": "a" * 64, "quote": "Code: https://github.com/example/code"}]}
    row = {"status": "found", "fingerprint": "identity", "doi": "10.1/a", "year": 2020, "review": review}
    report = {"papers": {"paper1": row}}
    result = R.project_code_report([paper], report, {"paper1": "identity"})
    assert result["entries"]["paper1"]["repositories"][0]["sourceUrl"] == "https://example.edu/paper"
    assert not R.project_code_report([paper], report, {"paper1": "different"})["entries"]
    review["evidence"][0]["quote"] = "No repository quotation"
    assert not R.project_code_report([paper], report, {"paper1": "identity"})["entries"]


def test_discovery_capture_preserves_empty_labs_and_checks_counts(tmp_path):
    parent = tmp_path / "original"
    parent.mkdir()
    coverage = [{"school": "source_alias", "pi": "A", "lab": "A lab", "total_discovered": "1", "source_supported": "1", "needs_review": "0", "already_in_canonical": "0"},
                {"school": "source_alias", "pi": "B", "lab": "B lab", "total_discovered": "0", "source_supported": "0", "needs_review": "0", "already_in_canonical": "0"}]
    (parent / "pi-coverage.csv").write_text(R.P.csv_text(list(coverage[0]), coverage))
    records = [{"school": "source_alias", "pi": "A", "lab": "A lab", "title": "Paper", "status": "source_supported"}]
    (parent / "all-pi-papers.csv").write_text(R.P.csv_text(list(records[0]), records))
    expected = [{"school": "mit", "label": "MIT", "labs": 2, "labsWithRecords": 1, "records": 1}]
    output = tmp_path / "captured"
    result = R.capture_discovery_group(parent, expected, output)
    assert result["schools"]["mit"]["independentlyAudited"] is False
    lab_rows = list(csv.DictReader((output / "discovery/mit/labs.csv").open()))
    assert len(lab_rows) == 2 and lab_rows[1]["records"] == "0"
    with gzip.open(output / "discovery/mit/bibliography.csv.gz", "rt") as handle:
        public = list(csv.DictReader(handle))
    assert public[0]["school"] == "mit"
    expected[0]["records"] = 2
    with pytest.raises(ValueError, match="counts differ"):
        R.capture_discovery_group(parent, expected, tmp_path / "invalid")
