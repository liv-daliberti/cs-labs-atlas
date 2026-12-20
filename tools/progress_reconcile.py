"""Reconcile discovery metadata, exact-paper copies and scoped progress counts locally."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

import progress_snapshot as P


DISCOVERY = "Discovery export (2016–2026)"
PUBLIC_COLUMNS = ["school", "pi", "lab", "title", "year", "publication_date", "type", "doi", "url",
                  "openalex_id", "dblp_pid", "source_status", "review_status", "source_reported_native_record",
                  "source", "source_sha256", "listing_url", "source_url", "official_profile_url"]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(P.encoded(value))
    temporary.replace(path)


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for raw in iter(lambda: f.read(2 ** 20), b""):
            h.update(raw)
    return h.hexdigest()


def public_url(value):
    try:
        url = urlsplit(value or "")
        return url.scheme in ("http", "https") and bool(url.hostname) and not url.username and not url.password
    except ValueError:
        return False


def sanitize_discovery(row, sid):
    value = {k: row.get(k, "") for k in PUBLIC_COLUMNS}
    value.update(school=sid, source_status=row.get("status", ""),
                 review_status="discovery_candidate_not_independently_admitted",
                 source_reported_native_record=row.get("already_in_canonical", ""))
    for key in PUBLIC_COLUMNS:
        if key.endswith("url") and not public_url(value[key]):
            value[key] = ""
    return value


def discovery_plan(dataset):
    groups = defaultdict(list)
    for record in dataset["schools"]:
        field = record["fields"][DISCOVERY]
        if not field["links"]:
            continue
        original = next(o["value"] for o in field["observations"] if o["view"] == "tracking_markdown")
        match = re.search(r"exported:\s*([\d,]+)/([\d,]+) labs;\s*([\d,]+) matches", original)
        if not match:
            raise ValueError("Unrecognized discovery inventory: " + record["school"])
        nonempty, labs, pairs = [int(s.replace(",", "")) for s in match.groups()]
        link = field["links"][0]["target"]
        groups[link].append({"school": record["school"], "label": record["label"],
                             "labs": labs, "labsWithRecords": nonempty, "records": pairs})
    return groups


def csv_gzip_writer(stack, path, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = stack.enter_context(path.open("wb"))
    compressed = stack.enter_context(gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0))
    text = stack.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline=""))
    writer = csv.DictWriter(text, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    return writer


def capture_discovery_group(parent, expected, output):
    """Stream a batch once; exclude local paths, raw quotes and all full-paper bytes."""
    csv.field_size_limit(16 * 1024 * 1024)
    coverage_path, record_path = parent / "pi-coverage.csv", parent / "all-pi-papers.csv"
    before = {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in (coverage_path, record_path)}
    with coverage_path.open(newline="") as handle:
        coverage = list(csv.DictReader(handle))
    source_schools = defaultdict(list)
    for row in coverage:
        source_schools[row["school"]].append(row)
    mapping, result = {}, {}
    for item in expected:
        candidates = []
        for source, rows in source_schools.items():
            counts = (len(rows), sum(int(r["total_discovered"]) > 0 for r in rows),
                      sum(int(r["total_discovered"]) for r in rows))
            if counts == (item["labs"], item["labsWithRecords"], item["records"]):
                candidates.append(source)
        if len(candidates) != 1:
            raise ValueError("Discovery counts differ from frozen table: " + item["school"])
        source = candidates[0]
        mapping[source] = item["school"]
        result[item["school"]] = {**item, "sourceSchool": source, "statuses": {},
                                  "independentlyAudited": False, "exhaustive": False,
                                  "includesFullPapers": False, "reviewStatus": "attribution_and_completeness_under_review"}
    statuses = defaultdict(Counter)
    counts = Counter()
    with ExitStack() as stack:
        writers = {sid: csv_gzip_writer(stack, output / "discovery" / sid / "bibliography.csv.gz", PUBLIC_COLUMNS)
                   for sid in result}
        for source, sid in mapping.items():
            lab_rows = [{"school": sid, "pi": r["pi"], "lab": r["lab"], "records": r["total_discovered"],
                         "source_supported": r["source_supported"], "needs_review": r["needs_review"],
                         "reported_native_records": r["already_in_canonical"],
                         "review_status": "labels_and_attribution_not_independently_certified"} for r in source_schools[source]]
            (output / "discovery" / sid / "labs.csv").write_text(P.csv_text(list(lab_rows[0]), lab_rows))
        with record_path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                sid = mapping.get(row["school"])
                if sid is None:
                    continue
                writers[sid].writerow(sanitize_discovery(row, sid))
                counts[sid] += 1
                statuses[sid][row.get("status", "unknown")] += 1
    for sid, item in result.items():
        if counts[sid] != item["records"]:
            raise ValueError("Discovery record count differs from lab index: " + sid)
        item["statuses"] = dict(statuses[sid])
        write_json(output / "discovery" / sid / "summary.json", item)
    if any((p.stat().st_mtime_ns, p.stat().st_size) != value for p, value in before.items()):
        raise ValueError("Discovery source changed during capture")
    return {"schools": result, "sources": [{"path": str(p), "bytes": p.stat().st_size,
                                             "mtimeNs": p.stat().st_mtime_ns, "sha256": file_hash(p)} for p in before]}


def capture(baseline, dataset_path, site, output):
    manifest = P.verify(baseline)
    dataset = P.read_json(dataset_path)
    if dataset["baselineManifestSha256"] != P.digest((baseline / "manifest.json").read_bytes()):
        raise ValueError("Dataset does not belong to baseline")
    if P.git_state(site) != manifest["site"]:
        raise ValueError("Site no longer matches frozen v87")
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "capture-checkpoint.json"
    checkpoint = P.read_json(checkpoint_path) if checkpoint_path.exists() else {"capturedAt": now(), "groups": {}}
    assets = P.read_json(site / "atlas/data.json")["assets"]
    publication = dataset["publication"]
    inputs = site / "outputs/publishing" / publication / "inputs"
    raw = (inputs / "MANIFEST.json").read_bytes()
    if P.digest(raw) != manifest["publicationReceipt"]["inputManifestSha256"]:
        raise ValueError("Original publication inputs changed")
    (output / "publication-inputs.json").write_bytes(raw)
    (output / "asset-index.json").write_bytes((site / "atlas/data.json").read_bytes())
    for record in dataset["schools"]:
        sid = record["school"]
        name = "data/cs-hierarchy/" + sid + ".json.gz"
        raw = (site / "atlas" / name).read_bytes()
        if P.digest(raw) != assets[name]:
            raise ValueError("Published paper shard changed: " + sid)
        path = output / "hierarchy" / (sid + ".json.gz")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    origin = {f["path"]: Path(f["sourcePath"]) for f in manifest["files"]}
    for link, expected in discovery_plan(dataset).items():
        frozen_note = manifest["linkedNotes"][link]
        parent = origin[frozen_note].parent
        key = P.digest(link.encode())[:16]
        saved = checkpoint["groups"].get(key)
        if saved:
            for source in saved["sources"]:
                p = Path(source["path"])
                if (p.stat().st_mtime_ns, p.stat().st_size) != (source["mtimeNs"], source["bytes"]):
                    raise ValueError("Checkpoint discovery source changed")
            for name, expected_hash in saved["outputs"].items():
                if file_hash(output / name) != expected_hash:
                    raise ValueError("Checkpoint output changed: " + name)
            continue
        saved = capture_discovery_group(parent, expected, output)
        saved["outputs"] = {str(p.relative_to(output)): file_hash(p) for sid in saved["schools"]
                            for p in sorted((output / "discovery" / sid).iterdir())}
        checkpoint["groups"][key] = saved
        write_json(checkpoint_path, checkpoint)
        print(json.dumps({"capturedDiscoverySchools": [r["school"] for r in expected]}), flush=True)
    files = [{"path": str(p.relative_to(output)), "bytes": p.stat().st_size, "sha256": file_hash(p)}
             for p in sorted(output.rglob("*")) if p.is_file() and p.name not in ("manifest.json", "manifest.sha256")]
    value = {"schema": "progress-reconciliation-inputs/1", "capturedAt": checkpoint["capturedAt"],
             "baselineManifestSha256": dataset["baselineManifestSha256"], "files": files,
             "discoverySchools": {sid: info for batch in checkpoint["groups"].values() for sid, info in batch["schools"].items()}}
    write_json(output / "manifest.json", value)
    (output / "manifest.sha256").write_text(file_hash(output / "manifest.json") + "\n")
    return value


def normalize_doi(value):
    return re.sub(r"^https?://(?:dx\.)?doi\.org/", "", str(value or "").strip(), flags=re.I).lower()


def compatible(paper, inventory):
    return (not (paper.get("doi") and inventory.get("doi")) or normalize_doi(paper["doi"]) == normalize_doi(inventory["doi"])) and (
        not (paper.get("y") and inventory.get("year")) or str(paper["y"]) == str(inventory["year"]))


def reconcile_copies(sid, papers, inventory):
    summary = inventory.get("summary") or {}
    if summary.get("school") != sid or not summary.get("counted_at"):
        raise ValueError("Copy inventory lacks school/date: " + sid)
    keys = [p.get("w") or p.get("oa") for p in papers]
    occurrences = Counter(keys)
    counts = Counter()
    positives, held = {}, []
    records = inventory["papers"]
    for paper, key in zip(papers, keys):
        if not key or occurrences[key] != 1:
            counts["unobserved"] += 1
            held.append({"paper": key, "reason": "missing_or_ambiguous_exact_key"})
            continue
        record = records.get(key)
        if record is None:
            counts["unobserved"] += 1
            continue
        counts["matched"] += 1
        if not compatible(paper, record):
            counts["identityConflicts"] += 1
            held.append({"paper": key, "reason": "doi_or_year_conflict", "inventoryStatus": record.get("status")})
            continue
        if record.get("status") in ("downloaded", "fulltext_xml"):
            positives[key] = {"format": "pdf" if record["status"] == "downloaded" else "xml",
                              "countedAt": summary["counted_at"], "doi": normalize_doi(paper.get("doi")), "year": paper.get("y")}
        else:
            counts["notConfirmed"] += 1
    return {"inventory": "supplied", "countedAt": summary["counted_at"], "papers": len(papers),
            "confirmed": len(positives), "matched": counts["matched"], "unobserved": counts["unobserved"],
            "identityConflicts": counts["identityConflicts"], "notConfirmed": counts["notConfirmed"],
            "coverage": "complete" if not counts["unobserved"] and not counts["identityConflicts"] else "partial",
            "held": held, "positiveRecords": positives}


def score(row, published, copy, cohort_differences):
    if cohort_differences:
        return {"value": None, "status": "withheld", "reasons": ["Research and published package hashes differ: " + ", ".join(cohort_differences)]}
    c = published["counts"]
    if not c["labs"] or not c["papers"] or copy["coverage"] != "complete":
        return {"value": None, "status": "withheld", "reasons": ["Missing denominator or incomplete exact-paper copy inventory"]}
    gates = row.get("gates") or {}
    gates = {k: g for k, g in gates.items() if k in {str(n) for n in range(10)}}
    if set(gates) != {str(n) for n in range(10)} or any(g["gate"] == "error" for g in gates.values()) or not row.get("stage3_total"):
        return {"value": None, "status": "withheld", "reasons": ["Incomplete or errored dated score components"]}
    components = {"students": (c["labs"] - c["labsWithoutQualifyingStudents"]) / c["labs"],
                  "papers": c["labsWithPapers"] / c["labs"], "homes_websites": row["stage3_done"] / row["stage3_total"],
                  "gates": sum(g["gate"] in ("pass", "waived") for g in gates.values()) / 10,
                  "copies": copy["confirmed"] / c["papers"]}
    weights = {"students": 30, "papers": 20, "homes_websites": 20, "gates": 20, "copies": 10}
    if any(v < 0 or v > 1 for v in components.values()):
        raise ValueError("Invalid score component")
    return {"value": sum(weights[k] * v for k, v in components.items()), "components": components,
            "status": "provisional" if row.get("score_provisional") else "dated_components",
            "reasons": row.get("unmeasured_components", []),
            "gateDates": {k: g.get("checked_at_utc") for k, g in gates.items()}}


def select(field, value, source, details, explanation):
    field.update(value=str(value), selectedView="reconciled", status="resolved",
                 resolution={"source": source, "details": details, "explanation": explanation})


def reconcile(baseline, source_dataset, inputs):
    manifest = P.verify(inputs)
    dataset = json.loads(json.dumps(P.read_json(source_dataset)))
    if manifest["baselineManifestSha256"] != dataset["baselineManifestSha256"]:
        raise ValueError("Reconciliation inputs belong to another baseline")
    dataset["snapshotId"] = "release-table-gap-20261220.2"
    dataset["context"]["reconciliationInputsSha256"] = file_hash(inputs / "manifest.json")
    rows = P.keyed(P.read_json(baseline / "table/snapshot-ranked.json")["rows"], "school")
    published = P.keyed(P.read_json(baseline / "release/hierarchy-index.json")["schools"], "id")
    publication_inputs = P.read_json(inputs / "publication-inputs.json")["files"]
    code = json.loads(gzip.decompress((baseline / "release/paper-code.json.gz").read_bytes()))
    copy_projection = {"schema": 1, "publication": dataset["publication"], "inputManifestSha256": file_hash(inputs / "manifest.json"),
                       "updatedAt": manifest["capturedAt"], "semantics": "Confirmed local copies matched to exact v87 papers; no reader admission. Missing/unconfirmed records remain unknown.",
                       "schools": {}, "works": {}, "ambiguousKeys": 0}
    calculations, cohorts, unresolved_codes = {}, {}, []
    for record in dataset["schools"]:
        sid, fields = record["school"], record["fields"]
        shard = json.loads(gzip.decompress((inputs / "hierarchy" / (sid + ".json.gz")).read_bytes()))
        papers = shard["papers"]
        counts = published[sid]["counts"]
        if len(papers) != counts["papers"] or len(shard["labs"]) != counts["labs"]:
            raise ValueError("Published shard counts differ from index: " + sid)
        copy = reconcile_copies(sid, papers, P.read_json(baseline / "inventories/copies" / (sid + ".json")))
        copy_projection["schools"][sid] = {k: v for k, v in copy.items() if k not in ("positiveRecords", "held")}
        for key, positive in copy["positiveRecords"].items():
            prior = copy_projection["works"].get(key)
            if prior and not compatible({"doi": prior["doi"], "y": prior["year"]}, positive):
                raise ValueError("Cross-school copy identity conflict: " + key)
            if not prior or prior["countedAt"] < positive["countedAt"]:
                copy_projection["works"][key] = positive
        qualifier = "" if copy["coverage"] == "complete" else " (partial inventory)"
        display = f"{100 * copy['confirmed'] / len(papers):.0f}%{qualifier}" if papers and copy["matched"] else "— (no matching observations)"
        select(fields["Copies"], display, "paper-copies.json", {k: v for k, v in copy.items() if k != "positiveRecords"},
               "Latest frozen inventory projected onto exact published paper keys with DOI/year conflicts held. This is collection coverage, not website reader access.")
        differences = [f for f in ("pis.json", "students.json", "lab_papers.jsonl.gz")
                       if rows[sid].get("source_sha256", {}).get(f) != publication_inputs["hierarchy/" + sid + "/" + f]["sha256"]]
        cohorts[sid] = differences
        calculations[sid] = score(rows[sid], published[sid], copy, differences)
        result = calculations[sid]
        value = "—" if result["value"] is None else f"{result['value']:.1f}" + ("*" if result["status"] == "provisional" else "")
        select(fields["Score"], value, "score-components.json", result,
               "Recomputed only for matching PI/student/paper package hashes and complete exact-paper inventory; otherwise withheld. Gate and home observations retain their dates.")
        if result["status"] == "withheld":
            fields["Score"]["status"] = "unresolved"
        for column in ("PIs", "PIs w/ students", "PIs w/ papers"):
            select(fields[column], fields[column]["observations"][0]["value"], "baseline/release/hierarchy-index.json", counts,
                   "The canonical website progress row describes the frozen published package; differing research-cohort observations remain in evidence.")
        for column in ("Code searched (papers)", "Code found (papers)"):
            original = fields[column]["observations"][0]
            select(fields[column], original["value"], "baseline/release/paper-code.json.gz", code["schools"].get(sid, {}),
                   "Retained exact published-paper review projection. A newer research aggregate cannot supply missing per-paper code-link evidence.")
            values = {o["value"] for o in fields[column]["observations"]}
            if len(values) > 1 and not differences:
                fields[column]["status"] = "unresolved"
                unresolved_codes.append({"school": sid, "field": column,
                                         "reason": "Newer same-cohort research aggregate requires exact per-paper reviewed evidence before promotion."})
        discovery = manifest["discoverySchools"].get(sid)
        if discovery:
            select(fields[DISCOVERY], f"exported: {discovery['labsWithRecords']:,}/{discovery['labs']:,} labs; {discovery['records']:,} matches; review pending",
                   "downloads/discovery/" + sid + "/summary.json", discovery,
                   "Validated compressed discovery metadata and all-lab index; candidates remain outside admitted paper totals.")
            fields[DISCOVERY]["links"] = [{"target": "downloads/discovery/" + sid + "/bibliography.csv.gz", "frozenNote": None, "status": "packaged_candidate"},
                                           {"target": "downloads/discovery/" + sid + "/labs.csv", "frozenNote": None, "status": "packaged_candidate"}]
    for item in dataset["ledger"]:
        if item["school"] not in published:
            continue
        field = next(r for r in dataset["schools"] if r["school"] == item["school"])["fields"].get(item["field"])
        if item["kind"] in ("value_mismatch", "denominator_mismatch", "inventory_not_supplied", "missing_from_release") and field and field["status"] == "resolved":
            item["status"] = "resolved"
            item["resolution"] = field["resolution"]
    for sid, result in calculations.items():
        if result["status"] == "withheld" and not any(i["school"] == sid and i["field"] == "Score" and i["status"] == "open" for i in dataset["ledger"]):
            dataset["ledger"].append(P.issue(sid, "Score", "score_withheld", [], "; ".join(result["reasons"])))
    copy_report = {"schools": copy_projection["schools"], "cohortDifferences": cohorts,
                   "heldIdentityConflicts": {sid: next(r for r in dataset["schools"] if r["school"] == sid)["fields"]["Copies"]["resolution"]["details"]["held"] for sid in published},
                   "unresolvedNewerCodeCounts": unresolved_codes}
    dataset["policy"] = "Reconciled local candidate for the exact v87 paper/PI/student packages. Discovery exports are separate unadmitted candidates. Copy counts use newer frozen inventories with exact identity checks; partial observations stay explicit. Scientific package hashes must agree before scores are recomputed. Gates, home reviews and per-paper code evidence retain their source dates. Unresolved cases do not earn completion credit."
    dataset["context"]["discoveryExports"] = manifest["discoverySchools"]
    dataset["context"]["scoreCalculations"] = calculations
    dataset["context"]["copyReconciliation"] = copy_report
    old_summary = dataset["summary"]
    open_items = [i for i in dataset["ledger"] if i["status"] == "open"]
    dataset["summary"] = {**old_summary, "openItems": len(open_items), "resolvedItems": sum(i["status"] == "resolved" for i in dataset["ledger"]),
                          "byKind": dict(Counter(i["kind"] for i in open_items)), "suppliedCopyInventories": len(copy_projection["schools"]),
                          "scoresRecomputed": sum(r["value"] is not None for r in calculations.values()),
                          "scoresWithheld": sum(r["value"] is None for r in calculations.values())}
    return dataset, copy_projection, copy_report, calculations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("capture")
    p.add_argument("--site", type=Path, required=True)
    p = sub.add_parser("reconcile")
    p.add_argument("--inputs", type=Path, required=True)
    for p in sub.choices.values():
        p.add_argument("--baseline", type=Path, required=True)
        p.add_argument("--dataset", type=Path, required=True)
        p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "capture":
        result = capture(args.baseline, args.dataset, args.site, args.output)
        print(json.dumps({"capturedFiles": len(result["files"]), "discoverySchools": len(result["discoverySchools"])}))
    else:
        dataset, copies, report, scores = reconcile(args.baseline, args.dataset, args.inputs)
        P.render(dataset, args.output)
        shutil.copytree(args.inputs / "discovery", args.output / "downloads/discovery")
        write_json(args.output / "paper-copies.json", copies)
        write_json(args.output / "copy-reconciliation.json", report)
        write_json(args.output / "score-components.json", scores)
        print(json.dumps(dataset["summary"]))


if __name__ == "__main__":
    main()
