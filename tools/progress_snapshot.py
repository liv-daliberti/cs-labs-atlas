"""Freeze progress inputs, retain disagreements, and render all views from one dataset.

This is a local preparation tool. It never publishes, recounts research data,
admits discoveries, or changes an existing table. See docs/PROGRESS-SNAPSHOT.md.
"""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import schema_check


SCHEMA = "school-progress-snapshot/1"
EMPTY = {"", "—", "-"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def read_json(path):
    return json.loads(path.read_bytes())


def git_state(repo):
    def run(*args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD"), "status": run("status", "--porcelain")}


def markdown_table(text):
    """Read only the named school table; retain escaped pipes in cell values."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("| # | School |")]
    if len(starts) != 1:
        raise ValueError("Expected exactly one school table")
    def cells(line):
        return [s.strip().replace(r"\|", "|") for s in re.split(r"(?<!\\)\|", line)[1:-1]]
    start = starts[0]
    columns = cells(lines[start])
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate Markdown column")
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        values = cells(line)
        if len(values) != len(columns):
            raise ValueError("Markdown cell count differs from header")
        rows.append(dict(zip(columns, values)))
    return columns, rows


def keyed(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate school identity: " + key)
    return result


def freeze(report, site, receipt_path, output, snapshot_id):
    """Copy only comparison inputs, plus original inventories and linked notes.

    Full papers and bibliography record archives are deliberately not recopied.
    Stable double reads detect concurrent input changes. Existing freezes cannot
    be replaced; failure leaves no completed baseline.
    """
    if output.exists():
        raise FileExistsError(output)
    receipt = read_json(receipt_path)
    release_state = git_state(site)
    if release_state["commit"] != receipt["siteCommit"] or release_state["status"]:
        raise ValueError("Site checkout must be clean and match the publication receipt")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".progress-freeze-", dir=output.parent))
    sources, frozen = {}, {}
    captured = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        def capture(source, relative, role):
            source = source.resolve()
            if relative in frozen:
                return
            raw = source.read_bytes()
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            frozen[relative] = {"path": relative, "role": role, "sourcePath": str(source),
                                "bytes": len(raw), "sha256": digest(raw)}
            sources[source] = digest(raw)
        for name in ("table.md", "table.csv", "snapshot-ranked.json", "onboarding-snapshot.json",
                     "validation.json", "website-publication.json", "README.md"):
            capture(report / name, "table/" + name, "research_tracking")
        release_files = {
            "school-progress.json": "atlas/data/school-progress.json",
            "school-progress.csv": "atlas/downloads/school-progress.csv",
            "school-progress.md": "atlas/downloads/school-progress.md",
            "hierarchy-index.json": "atlas/data/cs-hierarchy/index.json",
            "schools.json": "atlas/data/cs-hierarchy/schools.json",
            "paper-copies.json": "atlas/data/paper-copies.json",
            "paper-code.json.gz": "atlas/data/paper-code.json.gz",
            "publication.json": "atlas/data/publication.json",
            "release-snapshot.json": "atlas/downloads/release-snapshot.json",
            "release-changelog.md": "atlas/downloads/release-changelog.md",
            "reader-release.json": "deployment/release.json",
            "progress-renderer.js": "atlas/assets/publication.js",
            "progress-exporter.py": "scripts/current_school_progress.py",
        }
        for name, path in release_files.items():
            capture(site / path, "release/" + name, "published_v87")
        capture(receipt_path, "release/completion.json", "publication_receipt")
        publication = read_json(stage / "release/school-progress.json")["publication"]
        for name in ("snapshot-ranked.json", "table.csv"):
            capture(site / "outputs/publishing" / publication / "progress-observations" / name,
                    "release/observations/" + name, "release_frozen_observation")
        snapshot = read_json(stage / "table/snapshot-ranked.json")
        rows = keyed(snapshot["rows"], "school")
        for sid, row in rows.items():
            inventory = row.get("copy_recount_path")
            if inventory:
                capture(Path(inventory), "inventories/copies/" + sid + ".json", "table_copy_inventory")
        text = (stage / "table/table.md").read_text()
        linked = {}
        for link in sorted(set(re.findall(r"\]\(([^)]+)\)", text))):
            if "://" in link or link.startswith("#"):
                continue
            source = (report / link.split("#")[0]).resolve()
            if source.is_file():
                relative = "linked-notes/" + digest(str(source).encode())[:16] + source.suffix
                capture(source, relative, "table_linked_note")
                linked[link] = relative
        # A concurrent writer must not leave a silently mixed baseline.
        for path, expected in sources.items():
            if digest(path.read_bytes()) != expected:
                raise ValueError("Input changed during capture: " + str(path))
        if git_state(site) != release_state:
            raise ValueError("Site changed during capture")
        manifest = {"schema": "progress-baseline/1", "snapshotId": snapshot_id,
                    "capturedAt": captured, "site": release_state, "publicationReceipt": receipt,
                    "researchWorkingCopy": git_state(report.parents[2]),
                    "linkedNotes": linked, "files": sorted(frozen.values(), key=lambda x: x["path"]),
                    "scope": "Progress inputs, copy inventories and linked notes only; no new paper admission or publication."}
        raw = encoded(manifest)
        (stage / "manifest.json").write_bytes(raw)
        (stage / "manifest.sha256").write_text(digest(raw) + "\n")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage)
        raise


def verify(baseline):
    raw = (baseline / "manifest.json").read_bytes()
    if digest(raw) != (baseline / "manifest.sha256").read_text().strip():
        raise ValueError("Baseline manifest changed")
    manifest = json.loads(raw)
    for item in manifest["files"]:
        relative = Path(item["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid baseline path")
        raw = (baseline / relative).read_bytes()
        if len(raw) != item["bytes"] or digest(raw) != item["sha256"]:
            raise ValueError("Frozen input changed: " + str(relative))
    return manifest


def measurement(source, observed_at, basis, numerator=None, denominator=None, **extra):
    return {"source": source, "observedAt": observed_at, "basis": basis,
            "numerator": numerator, "denominator": denominator, **extra}


def table_measurement(column, row):
    at = row.get("measured_at_utc")
    default = measurement("table/snapshot-ranked.json", at, "dated_research_observation")
    if column in ("Copies",):
        copy = row.get("copies") or {}
        return measurement("table/snapshot-ranked.json", copy.get("counted_at"), "unique_research_papers",
                           copy.get("local"), row.get("unique_papers"), inventory=row.get("copy_recount_path"))
    if column.startswith("Code "):
        code = row.get("paper_code") or {}
        counts = code.get("summary") or {}
        return measurement("table/snapshot-ranked.json", code.get("measured_at"), "unique_research_papers",
                           counts.get("searched" if column.startswith("Code searched") else "found"), counts.get("papers"))
    if column in ("PIs w/ students", "PIs w/ papers", "PIs"):
        return measurement("table/snapshot-ranked.json", at, "research_pi_census",
                           row.get({"PIs": "pis", "PIs w/ students": "pis_with_students", "PIs w/ papers": "pis_with_papers"}[column]),
                           None if column == "PIs" else row.get("pis"))
    if column == "Lab homes & websites (PIs done)":
        return measurement("table/snapshot-ranked.json", at, "stage3_process_population",
                           row.get("stage3_done"), row.get("stage3_total"))
    if column.startswith("Stage ") or column.startswith("Roster ") or column.startswith("Gates "):
        gates = row.get("gates") or {}
        dates = {k: v.get("checked_at_utc") for k, v in gates.items()}
        return measurement("table/snapshot-ranked.json", None, "recorded_gate_checks", gateDates=dates)
    if column.startswith("Discovery export"):
        return measurement("table/table.md", None, "discovery_candidates_not_admitted_papers",
                           dateStatus="No machine-readable per-export measurement date in this cell")
    return default


def release_measurement(column, row, progress, school, codes, copies, original):
    sid = row["school"]
    counts = school.get("counts") or {}
    at = progress.get("measuredAt")
    if column in ("PIs", "PIs w/ students", "PIs w/ papers"):
        n = counts.get("labs")
        numerator = n if column == "PIs" else (n - counts["labsWithoutQualifyingStudents"] if column == "PIs w/ students" and n is not None else counts.get("labsWithPapers"))
        return measurement("release/hierarchy-index.json", at, "published_pi_package", numerator,
                           None if column == "PIs" else n, dateKind="projection_not_fresh_collection")
    if column.startswith("Code "):
        code = codes.get(sid) or {}
        return measurement("release/paper-code.json.gz", code.get("measuredAt"), "published_unique_papers",
                           code.get("searched" if column.startswith("Code searched") else "confirmed"),
                           counts.get("papers"), inventoryStatus=code.get("report", "not_supplied"))
    if column == "Copies":
        copy = copies.get(sid) or {}
        return measurement("release/paper-copies.json", copy.get("countedAt"), "exact_published_paper_join",
                           copy.get("confirmed") if copy.get("inventory") == "supplied" else None,
                           counts.get("papers"), inventoryStatus=copy.get("inventory", "not_supplied"))
    if column in ("Independent checks", "Unresolved review cases"):
        audits = ((progress.get("releaseReview") or {}).get("schools", {}).get(sid) or {}).get("audits", {})
        return measurement("release/school-progress.json", None, "bounded_independent_audit",
                           auditDates={k: a.get("reviewedAt") for k, a in audits.items()})
    value = table_measurement(column, original)
    value["source"] = "release/observations/snapshot-ranked.json"
    return value


def issue(sid, column, kind, observations, resolution, status="open"):
    return {"id": sid + ":" + column + ":" + kind, "school": sid, "field": column,
            "kind": kind, "status": status, "observations": observations, "requiredResolution": resolution}


def build(baseline):
    manifest = verify(baseline)
    tracking = read_json(baseline / "table/snapshot-ranked.json")
    old_tracking = read_json(baseline / "release/observations/snapshot-ranked.json")
    tracked = keyed(tracking["rows"], "school")
    old = keyed(old_tracking["rows"], "school")
    progress = read_json(baseline / "release/school-progress.json")
    published = keyed(progress["rows"], "School")
    md_columns, md_rows = markdown_table((baseline / "table/table.md").read_text())
    md = keyed(md_rows, "School")
    csv_rows = list(csv.DictReader(io.StringIO((baseline / "table/table.csv").read_text())))
    table_csv = keyed(csv_rows, "School")
    labels = {row["label"]: sid for sid, row in tracked.items()}
    if len(labels) != len(tracked) or not (set(md) == set(published) == set(labels) == set(table_csv)):
        raise ValueError("School cohorts differ; reconcile identities before building")
    schools = keyed(read_json(baseline / "release/hierarchy-index.json")["schools"], "id")
    codes = json.loads(gzip.decompress((baseline / "release/paper-code.json.gz").read_bytes()))["schools"]
    copies = read_json(baseline / "release/paper-copies.json")["schools"]
    columns = md_columns + [c for c in published[next(iter(published))] if c not in md_columns]
    records, ledger = [], []
    for table_row in md_rows:
        label = table_row["School"]
        sid = labels[label]
        source = tracked[sid]
        fields = {}
        for column in columns:
            observations = []
            if column in published[label]:
                observations.append({"view": "release_v87", "value": published[label][column],
                                     "measurement": release_measurement(column, source, progress, schools.get(sid, {}), codes, copies, old.get(sid, {}))})
            if column in table_row:
                observations.append({"view": "tracking_markdown", "value": table_row[column],
                                     "measurement": table_measurement(column, source)})
            if column in table_csv[label]:
                observations.append({"view": "tracking_csv", "value": table_csv[label][column],
                                     "measurement": table_measurement(column, source)})
            different = len({o["value"] for o in observations}) > 1
            table_only = column not in published[label]
            substantive_table_only = table_only and table_row.get(column) not in EMPTY
            status = "unresolved" if different or substantive_table_only else ("release_only" if column not in table_row else "tracking_only" if table_only else "agreed")
            selected = observations[0]
            links = [{"target": target, "frozenNote": manifest["linkedNotes"].get(target),
                      "status": "not_packaged_for_website"}
                     for target in re.findall(r"\]\(([^)]+)\)", selected["value"])]
            display = re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1 (source link retained in evidence)", selected["value"])
            fields[column] = {"value": display, "selectedView": selected["view"], "status": status,
                              "observations": observations, "links": links}
            if different or substantive_table_only:
                kind = "missing_from_release" if substantive_table_only else "value_mismatch"
                resolution = ("Review and package discovery metadata; do not admit candidate papers." if column.startswith("Discovery") else
                              "Reconcile source dates, exact eligible inventory and denominators before changing either observation.")
                ledger.append(issue(sid, column, kind, observations, resolution))
            denominators = {o["measurement"]["denominator"] for o in observations if o["measurement"]["denominator"] is not None}
            if len(denominators) > 1:
                ledger.append(issue(sid, column, "denominator_mismatch", observations,
                                    "Identify and retain each eligible cohort; equal displayed percentages do not resolve a denominator difference."))
        copy = copies.get(sid) or {}
        if copy.get("inventory") != "supplied":
            ledger.append(issue(sid, "Copies", "inventory_not_supplied", fields["Copies"]["observations"],
                                "Supply and validate an exact eligible-paper inventory. Unknown is not zero."))
        for column in ("Stage 0", "Stage 1", "Roster years open / partial"):
            ledger.append(issue(sid, column, "hidden_from_website", fields[column]["observations"],
                                "Render the existing field on the website; the release downloads already contain it."))
        review = (progress.get("releaseReview") or {}).get("schools", {}).get(sid)
        if review:
            for label, audit in review.get("audits", {}).items():
                if audit.get("pending") or audit.get("fail"):
                    observation = {"view": "release_v87", "value": json.dumps(audit, ensure_ascii=False),
                                   "measurement": measurement("release/school-progress.json", audit.get("reviewedAt"),
                                                              "independent_50_case_audit", audit.get("pass"), audit.get("sample"))}
                    ledger.append(issue(sid, "Independent checks: " + label, "incomplete_independent_review", [observation],
                                        "Resolve or explicitly retain every named pending/failed case. Partial audits do not complete a stage."))
            if review.get("provisionalWebsiteKinds"):
                observation = {"view": "release_v87", "value": "; ".join(review["provisionalWebsiteKinds"]),
                               "measurement": measurement("release/school-progress.json", None, "provisional_website_classifications")}
                ledger.append(issue(sid, "Website classifications", "provisional_classifications", [observation],
                                    "Keep each provisional classification explicit until source review supports a final decision."))
        records.append({"school": sid, "label": label, "fields": fields, "independentReview": review,
                        "researchMeasurement": {"measuredAt": source.get("measured_at_utc"), "sourceHashes": source.get("source_sha256", {})}})
    table_text = (baseline / "table/table.md").read_text()
    discovery_note = next((l for l in table_text.splitlines() if "Bibliography discovery exports" in l), "")
    ledger.extend([
        issue("all", "Historical roster summary", "missing_website_summary", [],
              "Expose the recorded roster gaps with their dates; Stage 1 pass is not full historical coverage."),
        issue("all", "AI disclosure coverage", "missing_coverage_dashboard", [],
              "Define school/lab full-text-version denominators and pending/blocked coverage; existing AI badges do not complete Stage 12."),
    ])
    counts = {}
    for item in ledger:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    summary = {"schools": len(records), "openItems": len(ledger), "byKind": counts,
               "discoveryExports": sum(any(k.startswith("Discovery export") and f["value"] not in EMPTY for k, f in r["fields"].items()) for r in records),
               "suppliedCopyInventories": sum((copies.get(r["school"]) or {}).get("inventory") == "supplied" for r in records),
               "fieldMismatches": {c: sum(r["fields"][c]["status"] == "unresolved" and len({o["value"] for o in r["fields"][c]["observations"]}) > 1 for r in records) for c in columns}}
    return {"schema": SCHEMA, "snapshotId": manifest["snapshotId"], "baselineManifestSha256": digest((baseline / "manifest.json").read_bytes()),
            "capturedAt": manifest["capturedAt"], "publication": progress["publication"],
            "policy": "Existing published values are retained as display defaults pending reconciliation, not accepted as newer or more correct. All conflicting observations remain explicit. Discovery-only fields are local candidates. No gates, admissions or reviews are completed by this transformation.",
            "columns": columns, "schools": records, "ledger": ledger, "summary": summary,
            "context": {"stage01Summary": tracking.get("stage01_summary"), "discoveryNote": discovery_note,
                        "aiDisclosureBackfill": "in_progress", "releaseReview": progress.get("releaseReview"),
                        "linkedNotes": manifest["linkedNotes"]}}


def markdown_cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def table_text(columns, rows):
    return "\n".join(["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"] +
                     ["| " + " | ".join(markdown_cell(row[c]) for c in columns) + " |" for row in rows]) + "\n"


def csv_text(columns, rows):
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return handle.getvalue()


def render(dataset, output):
    """Render only from the shared dataset; never reread a mutable report or site."""
    if output.exists():
        raise FileExistsError(output)
    if dataset["schema"] != SCHEMA:
        raise ValueError("Unsupported progress schema")
    schema = read_json(Path(__file__).resolve().parents[1] / "schemas/progress/school-progress-snapshot.schema.json")
    errors = schema_check.validate(dataset, schema)
    if errors:
        raise ValueError("Invalid progress dataset: " + str(errors[:5]))
    columns = dataset["columns"]
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate progress column")
    keyed(dataset["schools"], "school")
    keyed(dataset["schools"], "label")
    keyed(dataset["ledger"], "id")
    if any(set(record["fields"]) != set(columns) for record in dataset["schools"]):
        raise ValueError("School fields differ from declared columns")
    output.mkdir(parents=True)
    columns = dataset["columns"] + ["Reconciliation"]
    rows = []
    for record in dataset["schools"]:
        row = {c: record["fields"][c]["value"] for c in dataset["columns"]}
        count = sum(i["school"] == record["school"] and i["status"] == "open" for i in dataset["ledger"])
        row["Reconciliation"] = f"{count} open items; see reconciliation ledger" if count else "No recorded gap"
        rows.append(row)
    metadata = {"snapshotId": dataset["snapshotId"], "baselineManifestSha256": dataset["baselineManifestSha256"],
                "datasetSha256": digest(encoded(dataset)), "capturedAt": dataset["capturedAt"],
                "localCandidate": True}
    website = {"schema": 1, "publication": dataset["publication"], "measuredAt": dataset["capturedAt"],
               "dateKind": "reconciliation_capture_not_remeasurement", "columns": columns, "rows": rows,
               "scoreDefinition": dataset["policy"], "reconciliation": metadata,
               "fieldEvidenceFile": "progress-snapshot.json", "context": dataset["context"]}
    (output / "progress-snapshot.json").write_bytes(encoded(dataset))
    (output / "school-progress.json").write_bytes(encoded(website))
    (output / "school-progress.csv").write_text(csv_text(columns, rows))
    note = ("Local reconciliation candidate. Captured " + dataset["capturedAt"] + "; this is not a fresh research measurement.\n\n" + dataset["policy"] + "\n\n")
    discovery = dataset["context"].get("discoveryExports", {})
    links = ""
    if discovery:
        links = "\nDiscovery downloads are citation candidates with attribution/completeness under review; they contain no full papers.\n\n"
        for sid, info in sorted(discovery.items()):
            links += (f"- {info['label']}: [bibliography](downloads/discovery/{sid}/bibliography.csv.gz), "
                      f"[all-lab index](downloads/discovery/{sid}/labs.csv), [review status](downloads/discovery/{sid}/summary.json).\n")
    (output / "school-progress.md").write_text(note + table_text(columns, rows) + links)
    (output / "reconciliation-ledger.json").write_bytes(encoded(dataset["ledger"]))
    ledger_rows = [{"School": i["school"], "Field": i["field"], "Kind": i["kind"], "Status": i["status"],
                    "Observations": json.dumps(i["observations"], ensure_ascii=False, sort_keys=True), "Required resolution": i["requiredResolution"]}
                   for i in dataset["ledger"]]
    (output / "reconciliation-ledger.csv").write_text(csv_text(["School", "Field", "Kind", "Status", "Observations", "Required resolution"], ledger_rows))
    summary = dataset["summary"]
    report = ("# Release/table reconciliation\n\n" + note +
              f"Schools: {summary['schools']}. Open ledger items: {summary['openItems']}. " +
              f"Discovery exports: {summary['discoveryExports']}. Supplied release copy inventories: {summary['suppliedCopyInventories']}.\n\n" +
              table_text(["Gap", "Count"], [{"Gap": k, "Count": v} for k, v in sorted(summary["byKind"].items())]) + "\n" +
              "Field differences count disagreements, not missing/deleted papers. Overlapping kinds are separate actions, not unique schools.\n\n" +
              table_text(["Field", "Schools with differing values"], [{"Field": k, "Schools with differing values": v} for k, v in sorted(summary["fieldMismatches"].items()) if v]) +
              "\n" + dataset["context"]["discoveryNote"] + "\n\n" +
              "The original table and all linked source notes remain frozen in the baseline. Discovery records are not admitted papers. AI backfill remains in progress.\n")
    (output / "README.md").write_text(report)
    outputs = {p.name: digest(p.read_bytes()) for p in output.iterdir() if p.is_file()}
    (output / "outputs.json").write_bytes(encoded({**metadata, "files": outputs}))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("freeze")
    for name in ("report", "site", "receipt", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--snapshot-id", required=True)
    p = sub.add_parser("build")
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("render")
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("verify")
    p.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        result = freeze(args.report.resolve(), args.site.resolve(), args.receipt.resolve(), args.output.resolve(), args.snapshot_id)
        print(json.dumps({"snapshotId": result["snapshotId"], "files": len(result["files"]), "capturedAt": result["capturedAt"]}))
    elif args.command == "verify":
        result = verify(args.baseline)
        print(json.dumps({"verifiedFiles": len(result["files"]), "snapshotId": result["snapshotId"]}))
    else:
        dataset = build(args.baseline) if args.command == "build" else read_json(args.dataset)
        print(json.dumps(render(dataset, args.output)))


if __name__ == "__main__":
    main()
