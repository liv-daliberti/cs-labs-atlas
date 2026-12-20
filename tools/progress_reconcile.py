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

import atlas_paths as AP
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
    if not isinstance(value, str):
        return False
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
    code_sources = {}
    for record in dataset["schools"]:
        field = record["fields"]["Code found (papers)"]
        if len({o["value"] for o in field["observations"]}) < 2:
            continue
        sid = record["school"]
        source = AP.school_part(sid, "reports") / "paper-code.json"
        if not source.exists():
            code_sources[sid] = {"status": "unavailable"}
            continue
        before = (source.stat().st_mtime_ns, source.stat().st_size)
        raw = source.read_bytes()
        try:
            report = json.loads(raw)
        except json.JSONDecodeError:
            code_sources[sid] = {"status": "invalid_report", "sourceSha256": P.digest(raw), "sourcePath": str(source)}
            continue
        if report.get("school") != sid:
            raise ValueError("Code report school mismatch")
        native_path = inputs / "hierarchy" / sid / "lab_papers.jsonl.gz"  # route-ok: immutable publication-manifest layout, never canonical data
        native = native_path.read_bytes()
        if P.digest(native) != json.loads((output / "publication-inputs.json").read_bytes())["files"]["hierarchy/" + sid + "/lab_papers.jsonl.gz"]["sha256"]:
            raise ValueError("Native publication paper inventory changed")
        fingerprints = native_fingerprints(native)
        papers = json.loads(gzip.decompress((output / "hierarchy" / (sid + ".json.gz")).read_bytes()))["papers"]
        projected = project_code_report(papers, report, fingerprints)
        projected["sourceSha256"] = P.digest(raw)
        projected["nativePackageSha256"] = P.digest(native)
        write_json(output / "code" / (sid + ".json"), projected)
        if before != (source.stat().st_mtime_ns, source.stat().st_size):
            raise ValueError("Code report changed during capture")
        code_sources[sid] = {"status": "projected", "sourcePath": str(source), "sourceSha256": P.digest(raw), "measuredAt": report.get("measured_at")}
    write_json(output / "code-sources.json", code_sources)
    files = [{"path": str(p.relative_to(output)), "bytes": p.stat().st_size, "sha256": file_hash(p)}
             for p in sorted(output.rglob("*")) if p.is_file() and p.name not in ("manifest.json", "manifest.sha256")]
    value = {"schema": "progress-reconciliation-inputs/1", "capturedAt": checkpoint["capturedAt"], "completedAt": now(),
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


def copy_compatible(paper, inventory):
    """An exact-key, quality-confirmed copy can retain a different version year.

    This applies only to collection copies, never paper attribution, appointment
    dates or code-review fingerprints. Matching nonempty DOIs establish the
    identity while both the accepted paper year and copy-version year are kept.
    """
    left, right = normalize_doi(paper.get("doi")), normalize_doi(inventory.get("doi"))
    return left == right if left and right else compatible(paper, inventory)


def identity_digest(value):
    return P.digest(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())


def native_fingerprints(raw):
    identities = defaultdict(set)
    # JSONL separators are physical newlines, not Unicode line-separator
    # characters that can legitimately appear inside a JSON string.
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    row = json.loads(line)
                    key = row.get("work") or row.get("oa")
                    identities[key].add(identity_digest({k: row.get(k) for k in ("work", "oa", "doi", "title", "year")}))
    return {key: identity_digest(sorted(values)) for key, values in identities.items()}


def project_code_report(papers, report, fingerprints):
    """Use the native publisher's exact identity and repository-evidence checks."""
    entries, held = {}, []
    for paper in papers:
        key = paper.get("w") or paper.get("oa")
        row = report.get("papers", {}).get(key)
        if not row or row.get("status") in ("pending", "candidate"):
            continue
        review = row.get("review") or {}
        if (not row.get("fingerprint") or not compatible(paper, row) or row.get("fingerprint") != fingerprints.get(key)
                or row.get("stale_review") or review.get("fingerprint") != row.get("fingerprint")
                or review.get("status") != row.get("status") or not review.get("recorded_at")):
            held.append({"paper": key, "reason": "identity_or_review_evidence_not_current_for_published_paper"})
            continue
        if row["status"] not in ("found", "not_found", "not_applicable", "blocked"):
            continue
        entry = {"status": row["status"], "doi": normalize_doi(paper.get("doi")), "year": paper.get("y"),
                 "checkedAt": review["recorded_at"], "repositories": []}
        if row["status"] == "found":
            for repo in review.get("repositories", []):
                proof = next((e for e in review.get("evidence", []) if e.get("sha256") == repo.get("evidence_sha256")
                              and isinstance(repo.get("url"), str) and repo["url"] in e.get("quote", "") and public_url(e.get("url"))), None)
                if proof and public_url(repo.get("url")) and repo.get("relationship") in ("official", "author", "third_party"):
                    item = {k: repo[k] for k in ("url", "relationship", "commit", "version", "license") if isinstance(repo.get(k), str)}
                    item["sourceUrl"] = proof["url"]
                    entry["repositories"].append(item)
            if not entry["repositories"]:
                held.append({"paper": key, "reason": "confirmed_code_lacks_public_repository_proof"})
                continue
        entries[key] = entry
    return {"measuredAt": report.get("measured_at"), "entries": entries, "held": held}


def reconcile_copies(sid, papers, inventory):
    summary = inventory.get("summary") or {}
    if summary.get("school") != sid or not summary.get("counted_at"):
        raise ValueError("Copy inventory lacks school/date: " + sid)
    keys = [p.get("w") or p.get("oa") for p in papers]
    occurrences = Counter(keys)
    counts = Counter()
    positives, held = {}, []
    records = inventory["papers"]
    by_oa = defaultdict(list)
    for inventory_key, record in records.items():
        oa = record.get("oa")
        if isinstance(oa, str) and oa.startswith("https://openalex.org/W"):
            by_oa[oa].append((inventory_key, record))
    for paper, key in zip(papers, keys):
        if not key or occurrences[key] != 1:
            counts["unobserved"] += 1
            held.append({"paper": key, "reason": "missing_or_ambiguous_exact_key"})
            continue
        record = records.get(key)
        if record is None and paper.get("oa"):
            candidates = by_oa.get(paper["oa"], [])
            if len(candidates) == 1:
                _, record = candidates[0]
                counts["exactOpenAlexAliases"] += 1
            elif len(candidates) > 1:
                held.append({"paper": key, "reason": "ambiguous_openalex_inventory_alias"})
        if record is None:
            counts["unobserved"] += 1
            continue
        counts["matched"] += 1
        if record.get("status") not in ("downloaded", "fulltext_xml"):
            counts["notConfirmed"] += 1
            continue
        if not copy_compatible(paper, record):
            counts["identityConflicts"] += 1
            held.append({"paper": key, "reason": "doi_or_year_conflict", "inventoryStatus": record.get("status")})
            continue
        if record.get("status") in ("downloaded", "fulltext_xml"):
            positives[key] = {"format": "pdf" if record["status"] == "downloaded" else "xml",
                              "countedAt": summary["counted_at"], "doi": normalize_doi(paper.get("doi")), "year": paper.get("y"),
                              "copyVersionYear": record.get("year")}
        else:
            counts["notConfirmed"] += 1
    return {"inventory": "supplied", "countedAt": summary["counted_at"], "papers": len(papers),
            "confirmed": len(positives), "matched": counts["matched"], "unobserved": counts["unobserved"],
            "identityConflicts": counts["identityConflicts"], "notConfirmed": counts["notConfirmed"],
            "exactOpenAlexAliases": counts["exactOpenAlexAliases"],
            "coverage": "complete" if not counts["unobserved"] and not counts["identityConflicts"] else "partial",
            "held": held, "positiveRecords": positives}


def score(row, published, copy, cohort_differences):
    if cohort_differences:
        return {"value": None, "status": "withheld", "reasons": ["Research and published package hashes differ: " + ", ".join(cohort_differences)]}
    c = published["counts"]
    if not c["labs"] or "confirmed" not in copy:
        return {"value": None, "status": "withheld", "reasons": ["Missing score denominator or confirmed-copy observation"]}
    if copy["coverage"] != "complete" and not {"unobserved", "identityConflicts"}.issubset(copy):
        return {"value": None, "status": "withheld", "reasons": ["Missing copy uncertainty accounting"]}
    gates = row.get("gates") or {}
    gates = {k: g for k, g in gates.items() if k in {str(n) for n in range(10)}}
    if set(gates) != {str(n) for n in range(10)} or any(g["gate"] == "error" for g in gates.values()) or not row.get("stage3_total"):
        return {"value": None, "status": "withheld", "reasons": ["Incomplete or errored dated score components"]}
    components = {"students": (c["labs"] - c["labsWithoutQualifyingStudents"]) / c["labs"],
                  "papers": c["labsWithPapers"] / c["labs"], "homes_websites": row["stage3_done"] / row["stage3_total"],
                  "gates": sum(g["gate"] in ("pass", "waived") for g in gates.values()) / 10,
                  "copies": copy["confirmed"] / c["papers"] if c["papers"] else 0}
    weights = {"students": 30, "papers": 20, "homes_websites": 20, "gates": 20, "copies": 10}
    if any(v < 0 or v > 1 for v in components.values()):
        raise ValueError("Invalid score component")
    lower = sum(weights[k] * v for k, v in components.items())
    uncertain = copy.get("unobserved", 0) + copy.get("identityConflicts", 0)
    upper = min(100, lower + 10 * uncertain / c["papers"]) if c["papers"] else lower
    if f"{lower:.1f}" != f"{upper:.1f}":
        return {"value": None, "status": "withheld", "lowerBound": lower, "upperBound": upper,
                "components": components, "reasons": ["Unresolved copy cases can change the displayed score"]}
    return {"value": lower, "lowerBound": lower, "upperBound": upper, "components": components,
            "status": "bounded_rounded" if uncertain else "provisional" if row.get("score_provisional") or not c["papers"] else "dated_components",
            "reasons": row.get("unmeasured_components", []) + ([f"{uncertain} copy cases remain held; all supported outcomes round to the same displayed score"] if uncertain else []) +
                       (["No eligible papers in this package; copy component receives zero verified completion credit"] if not c["papers"] else []),
            "gateDates": {k: g.get("checked_at_utc") for k, g in gates.items()}}


def select(field, value, source, details, explanation):
    field.update(value=str(value), selectedView="reconciled", status="resolved",
                 resolution={"source": source, "details": details, "explanation": explanation})


def newer(left, right):
    def timestamp(value):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (ValueError, AttributeError):
            return -1
    return timestamp(left) >= timestamp(right)


def reconcile(baseline, source_dataset, inputs):
    P.verify(baseline)
    manifest = P.verify(inputs)
    dataset = json.loads(json.dumps(P.read_json(source_dataset)))
    if manifest["baselineManifestSha256"] != dataset["baselineManifestSha256"]:
        raise ValueError("Reconciliation inputs belong to another baseline")
    if file_hash(baseline / "manifest.json") != dataset["baselineManifestSha256"]:
        raise ValueError("Source dataset belongs to another baseline")
    dataset["snapshotId"] = manifest.get("snapshotId", "release-table-gap-20261220.2")
    dataset["publication"] = manifest.get("publication", dataset["publication"])
    dataset["context"]["baselineCapturedAt"] = dataset["capturedAt"]
    dataset["capturedAt"] = manifest["capturedAt"]
    dataset["context"]["reconciliationInputsSha256"] = file_hash(inputs / "manifest.json")
    rows = P.keyed(P.read_json(baseline / "table/snapshot-ranked.json")["rows"], "school")
    updated_measurements = P.read_json(inputs / "measurements.json") if (inputs / "measurements.json").exists() else {}
    for sid, measurement in updated_measurements.items():
        rows[sid] = {**rows[sid], **measurement}
    published = P.keyed(P.read_json(inputs / "hierarchy-index.json" if (inputs / "hierarchy-index.json").exists() else baseline / "release/hierarchy-index.json")["schools"], "id")
    publication_inputs = P.read_json(inputs / "publication-inputs.json")["files"]
    code = json.loads(gzip.decompress((baseline / "release/paper-code.json.gz").read_bytes()))
    code['publication'] = dataset['publication']
    copy_projection = {"schema": 1, "publication": dataset["publication"], "inputManifestSha256": file_hash(inputs / "manifest.json"),
                       "updatedAt": manifest["capturedAt"], "semantics": "Confirmed local copies matched to exact candidate paper identities. Accepted publication dates and copy-version dates remain separate; no reader admission. Missing/unconfirmed records remain unknown.",
                       "schools": {}, "works": {}, "ambiguousKeys": 0}
    held_code_reviews = {}
    code_sources = P.read_json(inputs / "code-sources.json") if (inputs / "code-sources.json").exists() else {}
    for path in sorted((inputs / "code").glob("*.json")):
        update = P.read_json(path)
        held_code_reviews[path.stem] = update["held"]
        for key, entry in update["entries"].items():
            previous = code["works"].get(key)
            if previous and not compatible({"doi": previous.get("doi"), "y": previous.get("year")}, entry):
                held_code_reviews[path.stem].append({"paper": key, "reason": "cross_school_code_identity_conflict"})
                continue
            if previous is None or newer(entry.get("checkedAt"), previous.get("checkedAt")):
                code["works"][key] = entry
    calculations, cohorts, copy_results, all_positives, ambiguous = {}, {}, {}, {}, set()
    for record in dataset["schools"]:
        sid = record["school"]
        shard = json.loads(gzip.decompress((inputs / "hierarchy" / (sid + ".json.gz")).read_bytes()))
        result = reconcile_copies(sid, shard["papers"], P.read_json(baseline / "inventories/copies" / (sid + ".json")))
        copy_results[sid] = result
        for key, positive in result["positiveRecords"].items():
            prior = all_positives.get(key)
            if prior and not copy_compatible({"doi": prior["doi"], "y": prior["year"]}, positive):
                ambiguous.add(key)
            years = sorted({v for v in ([prior.get("year"), positive.get("year"), prior.get("copyVersionYear"), positive.get("copyVersionYear")] + prior.get("observedVersionYears", [])) if v is not None}, key=str) if prior else []
            if not prior or newer(positive["countedAt"], prior["countedAt"]):
                all_positives[key] = positive
            if len(years) > 1 and prior and copy_compatible({"doi": prior["doi"], "y": prior["year"]}, positive):
                all_positives[key] = {**all_positives[key], "year": None, "observedVersionYears": years}
            if prior and not all_positives[key].get('doi'):
                all_positives[key] = {**all_positives[key], 'doi': prior.get('doi') or positive.get('doi') or ''}
    for key in ambiguous:
        all_positives.pop(key, None)
    copy_projection["works"] = all_positives
    copy_projection["ambiguousKeys"] = len(ambiguous)
    for sid, result in copy_results.items():
        for key in sorted(set(result["positiveRecords"]).intersection(ambiguous)):
            result["positiveRecords"].pop(key)
            result["confirmed"] -= 1
            result["identityConflicts"] += 1
            result["held"].append({"paper": key, "reason": "cross_school_key_conflict"})
            result["coverage"] = "partial"
    for record in dataset["schools"]:
        sid, fields = record["school"], record["fields"]
        shard = json.loads(gzip.decompress((inputs / "hierarchy" / (sid + ".json.gz")).read_bytes()))
        papers = shard["papers"]
        counts = published[sid]["counts"]
        if len(papers) != counts["papers"] or len(shard["labs"]) != counts["labs"]:
            raise ValueError("Published shard counts differ from index: " + sid)
        copy = copy_results[sid]
        copy_projection["schools"][sid] = {k: v for k, v in copy.items() if k not in ("positiveRecords", "held")}
        qualifier = "" if copy["coverage"] == "complete" else " (partial inventory)"
        display = f"{100 * copy['confirmed'] / len(papers):.0f}%{qualifier}" if papers and copy["matched"] else "— (no eligible papers)" if not papers else "— (no matching observations)"
        select(fields["Copies"], display, "paper-copies.json", {k: v for k, v in copy.items() if k != "positiveRecords"},
               "Latest frozen inventory projected onto exact published paper keys with DOI/year conflicts held. This is collection coverage, not website reader access.")
        differences = [f for f in ("pis.json", "students.json", "lab_papers.jsonl.gz")
                       if rows[sid].get("source_sha256", {}).get(f) != publication_inputs["hierarchy/" + sid + "/" + f]["sha256"]]
        if (rows[sid].get("pis"), rows[sid].get("pis_with_papers"), rows[sid].get("pis_with_students"), rows[sid].get("unique_papers")) != (
                counts["labs"], counts["labsWithPapers"], counts["labs"] - counts["labsWithoutQualifyingStudents"], counts["papers"]):
            differences.append("scientific_count_mismatch")
        cohorts[sid] = differences
        calculations[sid] = score(rows[sid], published[sid], copy, differences)
        result = calculations[sid]
        value = "—" if result["value"] is None else f"{result['value']:.1f}" + ("*" if result["status"] in ("provisional", "bounded_rounded") else "")
        select(fields["Score"], value, "score-components.json", result,
               "Matching PI/student/paper package hashes are required. Held copy cases supply score bounds: a numeric score is shown only when both bounds round identically, with an asterisk for uncertainty. Otherwise withheld. Gate/home observations retain their dates.")
        if result["status"] == "withheld":
            fields["Score"]["status"] = "unresolved"
        for column in ("PIs", "PIs w/ students", "PIs w/ papers"):
            value = str(counts["labs"]) if column == "PIs" else f"{100 * (counts['labs'] - counts['labsWithoutQualifyingStudents']) / counts['labs']:.1f}%" if column == "PIs w/ students" and counts['labs'] else f"{100 * counts['labsWithPapers'] / counts['labs']:.1f}%" if counts['labs'] else "—"
            select(fields[column], value, "hierarchy-index.json" if updated_measurements else "baseline/release/hierarchy-index.json", counts,
                   "The progress row describes the exact candidate package; historical source-cohort observations remain in evidence.")
        if sid in updated_measurements:
            native = rows[sid]
            total, done = native.get("stage3_total"), native.get("stage3_done")
            home = f"{round(100 * done / total)}% ({done}/{total})" if total else "—"
            select(fields["Lab homes & websites (PIs done)"], home, "measurements.json", {"measuredAt": native['measured_at_utc'], "numerator": done, "denominator": total}, "Fresh native process-inventory measurement; independent scientific acceptance remains separate.")
            def ranges(numbers):
                if not numbers:
                    return '—'
                parts, first, last = [], numbers[0], numbers[0]
                for number in numbers[1:] + [None]:
                    if number is not None and number == last + 1:
                        last = number
                        continue
                    parts.append(str(first) if first == last else f'{first}–{last}')
                    first = last = number
                return ', '.join(parts)
            gates = native['gates']
            passed = ranges([int(k) for k, g in gates.items() if g['gate'] == 'pass'])
            failing = ', '.join(f"{k} ({g.get('open',len(g.get('items',[])))})" for k,g in gates.items() if g['gate'] in ('fail','error')) or '—'
            for column, value in [('Gates passed', passed), ('Gates failing (open items)', failing), ('Stage 0', gates['0']['gate']), ('Stage 1', gates['1']['gate'])]:
                select(fields[column], value, 'measurements.json', {'checkedAt': native['measured_at_utc']}, 'Fresh read-only native gate evaluation, without completing or waiving open cases.')
        statuses = Counter()
        for paper in papers:
            entry = code["works"].get(paper.get("w") or paper.get("oa"))
            statuses[entry["status"] if entry and compatible(paper, entry) else "pending"] += 1
        reviewed = sum(statuses[s] for s in ("found", "not_found", "not_applicable"))
        code["schools"][sid] = {**code["schools"].get(sid, {}), "papers": len(papers), "searched": reviewed,
                                "confirmed": statuses["found"], "statuses": dict(statuses), "projectedAt": manifest["capturedAt"]}
        for column, numerator in (("Code searched (papers)", reviewed), ("Code found (papers)", statuses["found"])):
            select(fields[column], f"{numerator:,}/{len(papers):,}", "paper-code.json.gz", code["schools"][sid],
                   "Recounted the exact published papers against retained and newly validated exact-identity per-paper reviews. Discovery candidates and unsupported aggregate increases receive no credit.")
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
        copy = copy_results[sid]
        if copy["coverage"] == "partial":
            dataset["ledger"].append(P.issue(sid, "Copy inventory coverage", "copy_inventory_partial", [],
                                            f"Retain {copy['unobserved']} unobserved papers and {copy['identityConflicts']} identity conflicts; inspect held records before making completeness claims."))
    copy_report = {"schools": copy_projection["schools"], "cohortDifferences": cohorts,
                   "heldIdentityConflicts": {sid: next(r for r in dataset["schools"] if r["school"] == sid)["fields"]["Copies"]["resolution"]["details"]["held"] for sid in published},
                   "heldCodeReviews": held_code_reviews,
                   "unavailableCodeSources": {sid: {k: v for k, v in value.items() if k != "sourcePath"}
                                              for sid, value in code_sources.items() if value["status"] != "projected"}}
    for sid, source in copy_report["unavailableCodeSources"].items():
        dataset["ledger"].append(P.issue(sid, "Code review source", "code_review_source_unavailable", [],
                                        "Retain existing proven code links; recover a valid per-paper source before promoting the newer aggregate (" + source["status"] + ")."))
    for sid, held in held_code_reviews.items():
        if held:
            dataset["ledger"].append(P.issue(sid, "Code reviews", "code_review_evidence_held", [],
                                            f"Review {len(held)} held per-paper outcomes; details are in copy-reconciliation.json. No unsupported new code links were promoted."))
    dataset["policy"] = "Reconciled local candidate with exact, checksum-bound paper/PI/student packages. Discovery exports are separate unadmitted candidates. Copy counts use frozen inventories with exact identity checks and separate version dates; partial observations stay explicit. Scientific package hashes must agree before scores are recomputed. Empty eligible-paper sets earn zero copy credit. Gates, home reviews and per-paper code evidence retain their source dates. Unresolved cases do not earn completion credit."
    dataset["context"]["discoveryExports"] = manifest["discoverySchools"]
    dataset["context"]["scoreCalculations"] = calculations
    dataset["context"]["copyReconciliation"] = copy_report
    dataset["context"]["refreshedNativeCohorts"] = manifest.get('refreshedSchools', [])
    dataset["context"]["retainedSchoolShards"] = manifest.get('retainedSchoolShards', len(dataset['schools']))
    dataset["schools"].sort(key=lambda r: (calculations[r["school"]]["value"] is None,
                                           -round(calculations[r["school"]]["value"] or 0, 1), r["label"]))
    for rank, record in enumerate(dataset["schools"], 1):
        select(record["fields"]["#"], rank, "score-components.json", {"rank": rank},
               "Ranked by displayed one-decimal score with alphabetical ties; withheld scores follow alphabetically. Historical ranks remain in observations.")
    old_summary = dataset["summary"]
    open_items = [i for i in dataset["ledger"] if i["status"] == "open"]
    dataset["summary"] = {**old_summary, "openItems": len(open_items), "resolvedItems": sum(i["status"] == "resolved" for i in dataset["ledger"]),
                          "byKind": dict(Counter(i["kind"] for i in open_items)), "suppliedCopyInventories": len(copy_projection["schools"]),
                          "baselineFieldMismatches": old_summary["fieldMismatches"],
                          "fieldMismatches": {c: sum(r["fields"][c]["status"] == "unresolved" for r in dataset["schools"]) for c in dataset["columns"]},
                          "scoresRecomputed": sum(r["value"] is not None for r in calculations.values()),
                          "scoresWithheld": sum(r["value"] is None for r in calculations.values())}
    code["reconciliationInputsSha256"] = file_hash(inputs / "manifest.json")
    code["semantics"] += " Reconciled against exact candidate paper keys; validated newer reviews supplement retained evidence. Counts describe the same per-paper index used for links."
    return dataset, copy_projection, copy_report, calculations, code


def verify_candidate(candidate, inputs, baseline):
    """Check consumer agreement, complete download counts and exact runtime indexes."""
    P.verify(baseline)
    P.verify(inputs)
    bundle = P.read_json(candidate / "outputs.json")
    for name, expected in bundle["files"].items():
        if file_hash(candidate / name) != expected:
            raise ValueError("Candidate asset changed: " + name)
    dataset = P.read_json(candidate / "progress-snapshot.json")
    schema = P.read_json(Path(__file__).resolve().parents[1] / "schemas/progress/school-progress-snapshot.schema.json")
    errors = P.schema_check.validate(dataset, schema)
    if errors:
        raise ValueError(str(errors[:5]))
    web = P.read_json(candidate / "school-progress.json")
    with (candidate / "school-progress.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    _, markdown = P.markdown_table((candidate / "school-progress.md").read_text())
    if rows != web["rows"] or rows != markdown:
        raise ValueError("Progress consumer values differ")
    copies = P.read_json(candidate / "paper-copies.json")
    codes = json.loads(gzip.decompress((candidate / "paper-code.json.gz").read_bytes()))
    scores = P.read_json(candidate / "score-components.json")
    found = 0
    for record in dataset["schools"]:
        sid = record["school"]
        papers = json.loads(gzip.decompress((inputs / "hierarchy" / (sid + ".json.gz")).read_bytes()))["papers"]
        states = Counter()
        for paper in papers:
            entry = codes["works"].get(paper.get("w") or paper.get("oa"))
            states[entry["status"] if entry and compatible(paper, entry) else "pending"] += 1
        if codes["schools"][sid]["confirmed"] != states["found"] or codes["schools"][sid]["searched"] != sum(states[s] for s in ("found", "not_found", "not_applicable")):
            raise ValueError("Per-paper code index and summary disagree: " + sid)
        if record["fields"]["Code found (papers)"]["value"] != f"{states['found']:,}/{len(papers):,}":
            raise ValueError("Progress code count differs from the runtime index")
        found += states["found"]
        if not 0 <= copies["schools"][sid]["confirmed"] <= len(papers):
            raise ValueError("Copy count exceeds eligible papers")
        result = scores[sid]
        if result["value"] is not None and f"{result['lowerBound']:.1f}" != f"{result['upperBound']:.1f}":
            raise ValueError("A published numeric score has unresolved rounding")
    discovery_records = lab_records = 0
    for sid, info in dataset["context"]["discoveryExports"].items():
        parent = candidate / "downloads/discovery" / sid
        with (parent / "labs.csv").open(newline="") as handle:
            labs = list(csv.DictReader(handle))
        if len(labs) != info["labs"] or sum(int(r["records"]) > 0 for r in labs) != info["labsWithRecords"]:
            raise ValueError("Discovery lab index differs: " + sid)
        lab_records += len(labs)
        count = 0
        with gzip.open(parent / "bibliography.csv.gz", "rt", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != PUBLIC_COLUMNS:
                raise ValueError("Unexpected public discovery columns")
            for row in reader:
                count += 1
                if row["school"] != sid or row["review_status"] != "discovery_candidate_not_independently_admitted":
                    raise ValueError("Discovery admission status changed")
                if "/n/fs/" in row["source"] or row["source"].startswith(("file:", "/tmp/", "/home/")):
                    raise ValueError("Local path in public discovery source")
        if count != info["records"]:
            raise ValueError("Discovery download count differs: " + sid)
        discovery_records += count
    original_review = P.read_json(baseline / "release/school-progress.json").get("releaseReview")
    if dataset["context"]["releaseReview"] != original_review:
        raise ValueError("Independent review state changed during metadata reconciliation")
    return {"snapshotId": dataset["snapshotId"], "verifiedAt": now(), "schools": len(rows), "matchingColumns": len(web["columns"]),
            "verifiedAssets": len(bundle["files"]), "discoverySchools": len(dataset["context"]["discoveryExports"]),
            "discoveryLabEntries": lab_records, "discoveryRecords": discovery_records, "confirmedCodeSchoolPaperAssociations": found,
            "suppliedCopyInventories": len(copies["schools"]), "schemaViolations": 0, "independentReviewStatePreserved": True}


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
    p = sub.add_parser("verify")
    for name in ("candidate", "inputs", "baseline", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.command == "capture":
        result = capture(args.baseline, args.dataset, args.site, args.output)
        print(json.dumps({"capturedFiles": len(result["files"]), "discoverySchools": len(result["discoverySchools"])}))
    elif args.command == "reconcile":
        dataset, copies, report, scores, code = reconcile(args.baseline, args.dataset, args.inputs)
        P.render(dataset, args.output)
        shutil.copytree(args.inputs / "discovery", args.output / "downloads/discovery")
        (args.output / "paper-copies.json").write_text(json.dumps(copies, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")
        write_json(args.output / "copy-reconciliation.json", report)
        write_json(args.output / "score-components.json", scores)
        (args.output / "paper-code.json.gz").write_bytes(gzip.compress((json.dumps(code, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode(), mtime=0))
        files = {str(p.relative_to(args.output)): file_hash(p) for p in sorted(args.output.rglob("*")) if p.is_file() and p.name != "outputs.json"}
        write_json(args.output / "outputs.json", {"snapshotId": dataset["snapshotId"], "baselineManifestSha256": dataset["baselineManifestSha256"], "datasetSha256": P.digest(P.encoded(dataset)), "localCandidate": True, "files": files})
        print(json.dumps(dataset["summary"]))
    else:
        result = verify_candidate(args.candidate, args.inputs, args.baseline)
        write_json(args.output, result)
        print(json.dumps(result))


if __name__ == "__main__":
    main()
