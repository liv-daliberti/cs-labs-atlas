"""Progress reconciliation must preserve evidence and prevent false agreement."""
import csv
import gzip
import io
import json
from pathlib import Path

import pytest

import progress_snapshot as ps
import schema_check


@pytest.fixture
def baseline(tmp_path):
    columns = ["#", "School", "Score", "PIs", "PIs w/ students", "PIs w/ papers",
               "Lab homes & websites (PIs done)", "Copies", "Live", "Gates passed",
               "Gates failing (open items)", "Code searched (papers)", "Code found (papers)",
               "Stage 0", "Stage 1", "Roster years open / partial"]
    def row(label, rank):
        return dict(zip(columns, [str(rank), label, "80", "2", "50.0%", "100.0%", "100% (2/2)",
                                  "50%", "✅", "0–4", "5 (1)", "1/2", "1/2", "pass", "pass", "2 / 1"]))
    published = [row("MIT", 1), row("Other", 2)]
    md_rows = [dict(r) for r in published]
    md_rows[0]["PIs"] = "3"
    md_rows[0]["Copies"] = "67%"
    md_rows[1]["Copies"] = "0%"
    published[1]["Copies"] = "—"
    discovery = "Discovery export (2016–2026)"
    for i, r in enumerate(md_rows):
        r[discovery] = "[exported: 2/3 labs; 9 matches](../discovery/README.md)" if i == 0 else "—"
    def native(sid, label):
        return {"school": sid, "label": label, "pis": 3, "pis_with_papers": 3, "pis_with_students": 1,
                "unique_papers": 3, "measured_at_utc": "2026-12-19T12:00:00Z",
                "copies": {"local": 2, "counted_at": "2026-12-19T11:00:00Z"},
                "paper_code": {"measured_at": "2026-12-19T10:00:00Z", "summary": {"papers": 3, "searched": 1, "found": 1}},
                "gates": {"0": {"checked_at_utc": "2026-12-18T00:00:00Z"}}}
    tracking = {"rows": [native("mit", "MIT"), native("other", "Other")],
                "stage01_summary": {"all_configured": {"incomplete_department_years": 3}}}
    review = {"reviewComplete": False, "schools": {"mit": {"audits": {"homes": {
        "sample": 50, "pass": 49, "pending": 1, "fail": 0, "pendingNames": ["Pending Person"],
        "reviewedAt": "2026-12-20T01:00:00Z"}}}}}
    progress = {"rows": published, "publication": "v87-fixture", "measuredAt": "2026-12-20T02:00:00Z", "releaseReview": review}
    files = {
        "table/table.md": ("Context before table\n\n" + ps.table_text(columns + [discovery], md_rows)).encode(),
        "table/table.csv": ps.csv_text(columns, [{k: r[k] for k in columns} for r in md_rows]).encode(),
        "table/snapshot-ranked.json": ps.encoded(tracking),
        "release/observations/snapshot-ranked.json": ps.encoded(tracking),
        "release/school-progress.json": ps.encoded(progress),
        "release/hierarchy-index.json": ps.encoded({"schools": [{"id": sid, "counts": {
            "labs": 2, "labsWithoutQualifyingStudents": 1, "labsWithPapers": 2, "papers": 2}} for sid in ["mit", "other"]]}),
        "release/paper-code.json.gz": gzip.compress(ps.encoded({"schools": {"mit": {"measuredAt": "2026-12-16T00:00:00Z", "searched": 1, "confirmed": 1, "report": "supplied"}}})),
        "release/paper-copies.json": ps.encoded({"schools": {"mit": {"inventory": "supplied", "confirmed": 1, "countedAt": "2026-12-07T00:00:00Z"}}}),
    }
    entries = []
    for name, raw in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        entries.append({"path": name, "bytes": len(raw), "sha256": ps.digest(raw)})
    manifest = {"snapshotId": "fixture.1", "capturedAt": "2026-12-20T03:00:00Z", "files": entries,
                "linkedNotes": {"../discovery/README.md": "linked-notes/source.md"}}
    raw = ps.encoded(manifest)
    (tmp_path / "manifest.json").write_bytes(raw)
    (tmp_path / "manifest.sha256").write_text(ps.digest(raw) + "\n")
    return tmp_path


def test_conflicts_keep_both_values_and_default_is_explicit(baseline):
    dataset = ps.build(baseline)
    field = dataset["schools"][0]["fields"]["PIs"]
    assert field["value"] == "2"
    assert field["selectedView"] == "release_v87"
    assert field["status"] == "unresolved"
    assert {o["value"] for o in field["observations"]} == {"2", "3"}
    assert any(i["field"] == "PIs" and i["kind"] == "value_mismatch" for i in dataset["ledger"])


def test_unknown_inventory_is_not_zero(baseline):
    dataset = ps.build(baseline)
    field = dataset["schools"][1]["fields"]["Copies"]
    assert field["value"] == "—"
    assert field["observations"][0]["measurement"]["numerator"] is None
    assert any(i["school"] == "other" and i["kind"] == "inventory_not_supplied" for i in dataset["ledger"])


def test_equal_display_does_not_hide_denominator_difference(baseline):
    dataset = ps.build(baseline)
    fields = dataset["schools"][0]["fields"]
    assert fields["PIs w/ papers"]["value"] == "100.0%"
    assert any(i["school"] == "mit" and i["field"] == "PIs w/ papers" and i["kind"] == "denominator_mismatch" for i in dataset["ledger"])


def test_measurement_dates_are_not_replaced_by_capture(baseline):
    dataset = ps.build(baseline)
    field = dataset["schools"][0]["fields"]["Copies"]
    assert [o["measurement"]["observedAt"] for o in field["observations"]] == ["2026-12-07T00:00:00Z", "2026-12-19T11:00:00Z", "2026-12-19T11:00:00Z"]
    code = dataset["schools"][0]["fields"]["Code found (papers)"]
    assert code["observations"][0]["measurement"]["observedAt"] == "2026-12-16T00:00:00Z"


def test_discoveries_stay_unresolved_and_links_are_not_advertised_as_hosted(baseline):
    dataset = ps.build(baseline)
    field = dataset["schools"][0]["fields"]["Discovery export (2016–2026)"]
    assert field["status"] == "unresolved"
    assert field["links"][0]["target"] == "../discovery/README.md"
    assert field["links"][0]["status"] == "not_packaged_for_website"
    assert field["observations"][0]["measurement"]["observedAt"] is None
    assert "discovery_candidates" in field["observations"][0]["measurement"]["basis"]
    assert dataset["summary"]["discoveryExports"] == 1


def test_pending_audit_names_and_incomplete_status_survive(baseline):
    dataset = ps.build(baseline)
    assert dataset["context"]["releaseReview"]["reviewComplete"] is False
    assert dataset["schools"][0]["independentReview"]["audits"]["homes"]["pendingNames"] == ["Pending Person"]
    assert dataset["context"]["aiDisclosureBackfill"] == "in_progress"


def test_csv_json_markdown_are_generated_from_identical_values(baseline, tmp_path):
    dataset = ps.build(baseline)
    output = tmp_path / "rendered"
    ps.render(dataset, output)
    website = ps.read_json(output / "school-progress.json")
    csv_rows = list(csv.DictReader(io.StringIO((output / "school-progress.csv").read_text())))
    _, md_rows = ps.markdown_table((output / "school-progress.md").read_text())
    assert website["rows"] == csv_rows == md_rows
    assert website["reconciliation"]["localCandidate"] is True
    assert website["dateKind"] == "reconciliation_capture_not_remeasurement"


def test_render_is_independent_of_original_mutable_sources(baseline, tmp_path):
    dataset = ps.build(baseline)
    output = tmp_path / "first"
    ps.render(dataset, output)
    (baseline / "table/table.md").unlink()
    other = tmp_path / "second"
    ps.render(ps.read_json(output / "progress-snapshot.json"), other)
    assert {p.name: p.read_bytes() for p in output.iterdir()} == {p.name: p.read_bytes() for p in other.iterdir()}


def test_tampered_baseline_is_rejected(baseline):
    (baseline / "table/table.md").write_text("changed")
    with pytest.raises(ValueError, match="Frozen input changed"):
        ps.build(baseline)


def test_tampered_manifest_is_rejected(baseline):
    (baseline / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="manifest changed"):
        ps.verify(baseline)


def test_duplicate_schools_are_rejected():
    with pytest.raises(ValueError, match="Duplicate school"):
        ps.keyed([{"school": "mit"}, {"school": "mit"}], "school")


def test_escaped_pipes_round_trip():
    columns = ["#", "School", "Notes"]
    rows = [{"#": "1", "School": "Example", "Notes": "a | b"}]
    assert ps.markdown_table(ps.table_text(columns, rows)) == (columns, rows)


def test_existing_outputs_cannot_be_replaced(baseline, tmp_path):
    with pytest.raises(FileExistsError):
        ps.render(ps.build(baseline), tmp_path)
    with pytest.raises(FileExistsError):
        ps.freeze(Path("unused"), Path("unused"), Path("unused"), tmp_path, "test")


def test_contract_rejects_missing_measurement_denominator(baseline):
    dataset = ps.build(baseline)
    schema = ps.read_json(Path(ps.__file__).parents[1] / "schemas/progress/school-progress-snapshot.schema.json")
    assert schema_check.validate(dataset, schema) == []
    del dataset["schools"][0]["fields"]["Copies"]["observations"][0]["measurement"]["denominator"]
    assert any("denominator" in message for _, message in schema_check.validate(dataset, schema))


def test_render_rejects_duplicate_columns(baseline, tmp_path):
    dataset = ps.build(baseline)
    dataset["columns"].append("School")
    with pytest.raises(ValueError, match="Duplicate progress column"):
        ps.render(dataset, tmp_path / "invalid")


def test_render_rejects_duplicate_school_keys(baseline, tmp_path):
    dataset = ps.build(baseline)
    dataset["schools"][1]["school"] = "mit"
    with pytest.raises(ValueError, match="Duplicate school identity"):
        ps.render(dataset, tmp_path / "invalid")


def test_render_rejects_missing_school_field(baseline, tmp_path):
    dataset = ps.build(baseline)
    del dataset["schools"][0]["fields"]["Copies"]
    with pytest.raises(ValueError, match="School fields differ"):
        ps.render(dataset, tmp_path / "invalid")


def test_freeze_rejects_a_concurrent_source_change(baseline, tmp_path, monkeypatch):
    report = baseline / "table"
    site = tmp_path / "site"
    receipt = tmp_path / "receipt.json"
    receipt.write_bytes(ps.encoded({"siteCommit": "frozen-commit"}))
    for name in ("onboarding-snapshot.json", "validation.json", "website-publication.json", "README.md"):
        (report / name).write_text("{}")
    paths = ["atlas/data/school-progress.json", "atlas/downloads/school-progress.csv",
             "atlas/downloads/school-progress.md", "atlas/data/cs-hierarchy/index.json",
             "atlas/data/cs-hierarchy/schools.json", "atlas/data/paper-copies.json",
             "atlas/data/paper-code.json.gz", "atlas/data/publication.json",
             "atlas/downloads/release-snapshot.json", "atlas/downloads/release-changelog.md",
             "deployment/release.json", "atlas/assets/publication.js", "scripts/current_school_progress.py",
             "outputs/publishing/v87-fixture/progress-observations/snapshot-ranked.json",
             "outputs/publishing/v87-fixture/progress-observations/table.csv"]
    for name in paths:
        path = site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"publication":"v87-fixture"}')
    monkeypatch.setattr(ps, "git_state", lambda _: {"commit": "frozen-commit", "status": ""})
    original = Path.read_bytes
    reads = 0
    def changing_read(path):
        nonlocal reads
        raw = original(path)
        if path == report / "table.md":
            reads += 1
            if reads == 2:
                return raw + b"concurrent edit"
        return raw
    monkeypatch.setattr(Path, "read_bytes", changing_read)
    output = tmp_path / "never-completed"
    with pytest.raises(ValueError, match="Input changed during capture"):
        ps.freeze(report, site, receipt, output, "concurrent")
    assert not output.exists()
    assert not list(tmp_path.glob(".progress-freeze-*"))


def test_freeze_refuses_wrong_site_version(tmp_path, monkeypatch):
    receipt = tmp_path / "receipt.json"
    receipt.write_bytes(ps.encoded({"siteCommit": "expected"}))
    monkeypatch.setattr(ps, "git_state", lambda _: {"commit": "wrong", "status": ""})
    with pytest.raises(ValueError, match="match the publication receipt"):
        ps.freeze(tmp_path, tmp_path, receipt, tmp_path / "output", "wrong")
