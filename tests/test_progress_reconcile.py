import csv
import gzip

import pytest

import progress_reconcile as R
from test_progress_snapshot import baseline  # noqa: F401 - shared frozen fixture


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


def test_copy_uncertainty_only_allows_a_score_when_rounded_bounds_agree():
    row = {"gates": {str(i): {"gate": "pass"} for i in range(10)}, "stage3_done": 1, "stage3_total": 1}
    pub = {"counts": {"labs": 1, "papers": 10000, "labsWithoutQualifyingStudents": 0, "labsWithPapers": 1}}
    copy = {"coverage": "partial", "confirmed": 5000, "unobserved": 0, "identityConflicts": 1}
    result = R.score(row, pub, copy, [])
    assert result["status"] == "bounded_rounded"
    assert f"{result['lowerBound']:.1f}" == f"{result['upperBound']:.1f}" == "95.0"
    copy["identityConflicts"] = 100
    assert R.score(row, pub, copy, [])["value"] is None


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


def test_native_jsonl_allows_unicode_line_separator_inside_title():
    record = {"work": "paper", "oa": None, "doi": None, "title": "Title\u2028continues", "year": 2020}
    raw = gzip.compress(R.P.encoded(record))
    # encoded() is pretty JSON, so construct the actual one-record JSONL bytes.
    import json
    raw = gzip.compress((json.dumps(record, ensure_ascii=False) + "\n").encode())
    expected = R.identity_digest([R.identity_digest(record)])
    assert R.native_fingerprints(raw) == {"paper": expected}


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


def test_end_to_end_reconciliation_keeps_originals_and_shared_outputs(baseline, tmp_path):
    source = R.P.build(baseline)
    dataset_path = tmp_path / "source-dataset.json"
    dataset_path.write_bytes(R.P.encoded(source))
    code_path = baseline / "release/paper-code.json.gz"
    code = {"schools": {}, "works": {}, "semantics": "Exact test review projection."}
    code_path.write_bytes(gzip.compress(R.P.encoded(code)))
    for sid in ["mit", "other"]:
        inv = {"summary": {"school": sid, "counted_at": "2026-12-19T00:00:00Z"},
               "papers": {sid + "-a": {"status": "downloaded"}, sid + "-b": {"status": "queued"}}}
        path = baseline / "inventories/copies" / (sid + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(R.P.encoded(inv))
    baseline_manifest = R.P.read_json(baseline / "manifest.json")
    baseline_manifest["files"] = [{"path": str(p.relative_to(baseline)), "bytes": p.stat().st_size, "sha256": R.file_hash(p)}
                                  for p in baseline.rglob("*") if p.is_file() and p.name not in ("manifest.json", "manifest.sha256", "source-dataset.json")]
    (baseline / "manifest.json").write_bytes(R.P.encoded(baseline_manifest))
    (baseline / "manifest.sha256").write_text(R.file_hash(baseline / "manifest.json"))
    source = R.P.build(baseline)
    dataset_path.write_bytes(R.P.encoded(source))
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    publication_files = {}
    for sid in ["mit", "other"]:
        for name in ["pis.json", "students.json", "lab_papers.jsonl.gz"]:
            publication_files["hierarchy/" + sid + "/" + name] = {"sha256": "a" * 64}
        shard = {"labs": [{}, {}], "papers": [{"w": sid + "-a"}, {"w": sid + "-b"}]}
        path = inputs / "hierarchy" / (sid + ".json.gz")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(R.P.encoded(shard)))
    (inputs / "publication-inputs.json").write_bytes(R.P.encoded({"files": publication_files}))
    manifest = {"baselineManifestSha256": source["baselineManifestSha256"], "capturedAt": "2026-12-20T05:00:00Z", "discoverySchools": {},
                "files": [{"path": str(p.relative_to(inputs)), "bytes": p.stat().st_size, "sha256": R.file_hash(p)} for p in inputs.rglob("*") if p.is_file()]}
    (inputs / "manifest.json").write_bytes(R.P.encoded(manifest))
    (inputs / "manifest.sha256").write_text(R.file_hash(inputs / "manifest.json"))
    before = dataset_path.read_bytes()
    dataset, copies, report, scores, codes = R.reconcile(baseline, dataset_path, inputs)
    assert dataset_path.read_bytes() == before
    assert copies["schools"]["mit"]["confirmed"] == 1
    assert dataset["summary"]["suppliedCopyInventories"] == 2
    assert scores["mit"]["status"] == "withheld"
    assert all(r["fields"]["Score"]["value"] == "—" for r in dataset["schools"])
    assert any(i["status"] == "resolved" for i in dataset["ledger"])
    assert dataset["context"]["releaseReview"]["reviewComplete"] is False
    output = tmp_path / "views"
    R.P.render(dataset, output)
    web = R.P.read_json(output / "school-progress.json")
    _, md = R.P.markdown_table((output / "school-progress.md").read_text())
    assert web["rows"] == list(csv.DictReader((output / "school-progress.csv").open())) == md
