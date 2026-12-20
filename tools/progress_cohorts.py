"""Capture current native cohorts and project them with the existing Site builder.

Local preparation only: preserve the verified v87 comparison, reader admission,
unaffected native packages and unaffected rendered school shards.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import importlib.util
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as AP
import progress_snapshot as P
import progress_reconcile as R
import stage_gate as G
import home_department_registry as HOMES


def load_recipe():
    folder = Path(__file__).resolve().parents[1] / "reports/schools/easy-wins-20261126"
    for name in ("refresh_onboarding",):
        spec = importlib.util.spec_from_file_location(name, folder / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules["refresh_onboarding"]


def measure_school(task):
    sid, label, folder, commit = task
    recipe = load_recipe()
    for attempt in range(3):
        stamp = R.now()
        gates = {}
        for stage in range(10):
            try:
                value = G.evaluate(sid, stage)
            except Exception as exc:
                value = {"stage": stage, "gate": "error", "error": str(exc)}
            gates[str(stage)] = {**value, "checked_at_utc": stamp, "code_commit": commit}
        try:
            native = recipe.measure_native(sid, gates, Path(folder), recount_copies=False)
            if native["status"] != "measured":
                raise ValueError("Native package unavailable: " + sid)
            native.pop("status")
            row = {**native, "school": sid, "label": label, "gates": gates,
                   "source_code_commit": commit, "fresh_native_measurement": True,
                   "score_provisional": gates['2']['gate'] not in ('pass', 'waived') or not native.get('native_build_receipt_present')}
            R.write_json(Path(folder) / "measurements" / (sid + ".json"), row)
            print(json.dumps({"measuredCohort": sid, "pis": row["pis"], "papers": row["unique_papers"]}), flush=True)
            return sid, row
        except (ValueError, AssertionError):
            if attempt == 2:
                raise


def copy_checked(source, target, expected=None):
    raw = source.read_bytes()
    digest = P.digest(raw)
    if expected and digest != expected:
        raise ValueError("Source differs from its receipt: " + str(source))
    if R.file_hash(source) != digest:
        raise ValueError("Source changed during capture: " + str(source))
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".new")
    temporary.write_bytes(raw)
    temporary.replace(target)
    return {"bytes": len(raw), "sha256": digest}


def align_department_colors(colors, hierarchies, changed):
    """Review presentation labels only; retain all other schools and group choices."""
    computing = {'Computer Science and Technology', 'Cyber Science and Engineering',
                 'Artificial Intelligence and Automation', 'Software Engineering'}
    other = {'Electronic Information and Communications', 'Mechanical Science and Engineering',
             'Electrical and Electronic Engineering', 'Physics', 'Integrated Circuits', 'Mathematics and Statistics',
             'Medicine and Health Management', 'Naval Architecture and Ocean Engineering',
             'Optical and Electronic Information', 'Aerospace Engineering', 'Civil and Hydraulic Engineering',
             'Foreign Languages', 'Life Science and Technology', 'Management', 'State Key Laboratory of Coal Combustion', 'Tongji Hospital'}
    for sid in changed:
        names = {d['name'] for d in hierarchies[sid]['departments']}
        original = colors['schools'][sid]['departments']
        missing = names - set(original)
        if missing and (sid != 'hust' or not missing.issubset(computing | other)):
            raise ValueError('Unreviewed department presentation labels: ' + sid + ': ' + repr(sorted(missing)))
        selected = {name: row for name, row in original.items() if name in names}
        for name in missing:
            selected[name] = {'group': 'field' if name in computing else 'department',
                              'basis': 'Named computing home' if name in computing else 'Named home in another discipline; computing-related PI does not change its home field'}
        colors['schools'][sid]['departments'] = selected
    colors['cohortPresentationReview'] = {'snapshot': 'release-table-gap-20261220.3',
        'scope': 'Display labels only; remove retired labels and classify the explicitly named HUST homes. No appointment, membership or paper-attribution inference.'}
    return colors


def capture(baseline, prior, original_site, site, output, workers=2):
    started = R.now()
    P.verify(baseline)
    previous = P.verify(prior)
    if (output / 'manifest.sha256').exists():
        saved = P.verify(output)
        return {'refreshedSchools': saved['refreshedSchools'], 'retainedSchoolShards': saved['retainedSchoolShards'], 'files': len(saved['files']), 'reused': True}
    output.mkdir(parents=True, exist_ok=True)
    old_inputs = original_site / "outputs/publishing" / P.read_json(baseline / "release/school-progress.json")["publication"] / "inputs"
    original_manifest = P.read_json(prior / "publication-inputs.json")
    baseline_rows = P.keyed(P.read_json(baseline / "table/snapshot-ranked.json")["rows"], "school")
    old_cohorts = P.read_json(baseline.parent / "reconciled/copy-reconciliation.json")["cohortDifferences"]
    changed = [sid for sid, differences in old_cohorts.items() if differences]
    commit = os.environ.get("CS_ATLAS_SNAPSHOT_COMMIT") or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    composite = output / "native-inputs"
    if (composite / "MANIFEST.json").exists():
        native_manifest = P.read_json(composite / "MANIFEST.json")
        if set(native_manifest.get("refreshedSchools", [])) != set(changed):
            raise ValueError("Frozen cohort scope changed")
        for name, entry in native_manifest["files"].items():
            path = composite / name
            if path.stat().st_size != entry["bytes"] or R.file_hash(path) != entry["sha256"]:
                raise ValueError("Frozen native input changed: " + name)
        measurements = {sid: P.read_json(output / "measurements" / (sid + ".json")) for sid in changed}
        print(json.dumps({"reusedFrozenNativeCohorts": changed}), flush=True)
    else:
        measurements, jobs = {}, []
        for sid in changed:
            checkpoint = output / 'measurements' / (sid + '.json')
            previous_row = P.read_json(checkpoint) if checkpoint.exists() else None
            if previous_row and previous_row.get('source_code_commit') == commit and all(
                    Path(previous_row['sources'][name]).is_file() and R.file_hash(Path(previous_row['sources'][name])) == sha
                    for name, sha in previous_row['source_sha256'].items()):
                measurements[sid] = previous_row
            else:
                jobs.append((sid, baseline_rows[sid]['label'], str(output), commit))
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("fork")) as pool:
            measurements.update(dict(pool.map(measure_school, jobs)))
        composite = output / "native-inputs"
        for name, entry in original_manifest["files"].items():
            if name.startswith(("hierarchy/", "charters/")):
                copy_checked(old_inputs / name, composite / name, entry["sha256"])
        shared = json.loads(AP.data("home-departments.json").read_text())
        homes = [row for row in P.read_json(composite / "hierarchy/home-departments.json") if row.get("school") not in changed]
        reviews = P.read_json(composite / "hierarchy/zero-paper-review.json")
        incoming_reviews = P.read_json(AP.data("zero-paper-review.json"))
        for sid in changed:
            row = measurements[sid]
            for name in ("pis.json", "students.json", "report.json", "lab_papers.jsonl.gz", "student_papers.jsonl.gz"):
                expected = row["source_sha256"].get(name)
                copy_checked(AP.data(name, sid), composite / "hierarchy" / sid / name, expected)  # route-ok: frozen publication layout
            local = AP.data("home-departments-school.json", sid)
            local_rows = P.read_json(local) if local.exists() else []
            if local.exists():
                copy_checked(local, composite / 'hierarchy' / sid / 'home-departments.json', row['source_sha256'].get('home-departments-school.json'))  # route-ok: frozen publication layout
            homes.extend(HOMES.merge_rows(shared, local_rows, sid))
            copy_checked(AP.SCHOOL_CONFIGS / (sid + ".toml"), composite / "charters" / (sid + ".toml"))
            for name in ("lab-websites.json", "gap-evidence.json", "publication-holds.json"):
                source = AP.data(name, sid) if name == 'lab-websites.json' else AP.reviewed_path(name, sid)
                target = composite / "hierarchy" / sid / name  # route-ok: frozen publication layout
                if source.exists():
                    copy_checked(source, target, row["source_sha256"].get(name))
                elif target.exists():
                    target.unlink()
            reviews[sid] = incoming_reviews.get(sid, {})
        R.write_json(composite / "hierarchy/home-departments.json", homes)
        R.write_json(composite / "hierarchy/zero-paper-review.json", reviews)
        import zero_paper_ledger as zero
        old_h, old_schools = zero.H, zero.SCHOOLS
        try:
            zero.H, zero.SCHOOLS = composite / "hierarchy", list(baseline_rows)
            # Native diagnosis is read-only outside this captured input directory.
            import contextlib
            with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
                zero.main()
        finally:
            zero.H, zero.SCHOOLS = old_h, old_schools
        files = {str(p.relative_to(composite)): {"bytes": p.stat().st_size, "sha256": R.file_hash(p)} for p in composite.rglob("*") if p.is_file()}
        native_manifest = {**original_manifest, "publication": "interim-cohorts-20261220.3", "schools": list(baseline_rows),
                           "refreshedSchools": changed, "retainedInputManifestSha256": R.file_hash(prior / "publication-inputs.json"),
                           "inProgress": True, "reviewComplete": False, "files": files}
        for sid in changed:
            report = P.read_json(composite / 'hierarchy' / sid / 'report.json')  # route-ok: frozen publication layout
            code = report.get('provenance', {}).get('code', {})
            if not code.get('commit') or (code.get('dirty') and not code.get('diff_sha256')):
                raise ValueError('Native source provenance is incomplete: ' + sid)
            native_manifest['sources'][sid] = {'builtAt': report.get('builtAt'), 'code': code}
        R.write_json(composite / "MANIFEST.json", native_manifest)
    # Scope generation needs every retained public asset, including small
    # university shards absent from the source archive's large-object chunks.
    for name, expected in P.read_json(prior / "asset-index.json")["assets"].items():
        target = site / 'atlas' / name
        if target.is_file() and R.file_hash(target) == expected:
            continue
        copy_checked(original_site / "atlas" / name, target, expected)
    node = Path(getattr(AP, 'NODE', AP.ENV / 'site-node')) / 'bin/node'
    subprocess.run([str(node), str(site / 'scripts/source-atlas-assets.mjs'), 'restore'], cwd=site, check=True)
    data = site / "atlas/data"
    shutil.copytree(prior / "hierarchy", data / "cs-hierarchy", dirs_exist_ok=True)
    (data / "cs-hierarchy/index.json").write_bytes((baseline / "release/hierarchy-index.json").read_bytes())
    (site / "atlas/data.json").write_bytes((prior / "asset-index.json").read_bytes())
    (site / "atlas/downloads").mkdir(parents=True, exist_ok=True)
    old_index = P.read_json(baseline / "release/hierarchy-index.json")
    for school in old_index["schools"]:
        if school["id"] not in changed:
            continue
        for relative in ("data/universities/" + school["uni"] + ".json.gz", "data/collection-" + school["id"] + ".json.gz"):
            source = original_site / "atlas" / relative
            if source.exists():
                copy_checked(source, site / "atlas" / relative)
    env = {**os.environ, "ATLAS_INTERIM_MANIFEST": str(composite / "MANIFEST.json"), 'ATLAS_RELEASES_DIR': str(AP.RELEASES),
           "PYTHONPATH": str(site / "scripts") + os.pathsep + str(Path(__file__).resolve().parent)}
    subprocess.run([sys.executable, str(site / "scripts/build-cs-hierarchy.py"), *changed], cwd=site, env=env, check=True)
    palette = site / 'scripts/department-map-colors.json'
    hierarchy_data = {sid: json.loads(gzip.decompress((data / 'cs-hierarchy' / (sid + '.json.gz')).read_bytes())) for sid in changed}
    R.write_json(palette, align_department_colors(P.read_json(palette), hierarchy_data, changed))
    subprocess.run([sys.executable, str(site / 'scripts/build-school-catalog.py'),
                    '--hierarchy', str(composite / 'hierarchy')], cwd=site, env=env, check=True)
    subprocess.run([sys.executable, str(site / 'scripts/build-cs-scope.py')], cwd=site, env=env, check=True)
    index = P.read_json(data / 'cs-hierarchy/index.json')
    catalog = P.read_json(data / 'cs-hierarchy/schools.json')
    indexed = {s['id']: s['counts'] for s in index['schools']}
    if {s['id']: s['published'] for s in catalog['schools']} != indexed:
        raise ValueError('School catalog differs from the refreshed hierarchy')
    if P.read_json(site / 'atlas/data.json')['assets']['data/cs-hierarchy/schools.json'] != R.file_hash(data / 'cs-hierarchy/schools.json'):
        raise ValueError('School catalog asset digest is stale')
    subprocess.run([str(node), str(site / 'scripts/source-atlas-assets.mjs'), 'pack'], cwd=site, env=env, check=True)
    # Every unaffected school shard remains exactly the earlier verified bytes.
    for sid in baseline_rows:
        if sid not in changed and R.file_hash(data / "cs-hierarchy" / (sid + ".json.gz")) != R.file_hash(prior / "hierarchy" / (sid + ".json.gz")):
            raise ValueError("Unaffected school changed: " + sid)
    shutil.copytree(prior / "discovery", output / "discovery")
    shutil.copytree(prior / "code", output / "code")
    shutil.copytree(data / "cs-hierarchy", output / "hierarchy", dirs_exist_ok=True)
    (output / "hierarchy-index.json").write_bytes((data / "cs-hierarchy/index.json").read_bytes())
    (output / "asset-index.json").write_bytes((site / "atlas/data.json").read_bytes())
    (output / "publication-inputs.json").write_bytes((composite / "MANIFEST.json").read_bytes())
    R.write_json(output / "measurements.json", measurements)
    code_sources = P.read_json(prior / "code-sources.json")
    for sid in changed:
        source = AP.school_part(sid, "reports") / "paper-code.json"
        if not source.exists():
            code_sources[sid] = {"status": "unavailable"}
            continue
        raw = source.read_bytes()
        report = json.loads(raw)
        native = (composite / "hierarchy" / sid / "lab_papers.jsonl.gz").read_bytes()  # route-ok: frozen publication layout
        papers = json.loads(gzip.decompress((data / "cs-hierarchy" / (sid + ".json.gz")).read_bytes()))
        projected = R.project_code_report(papers["papers"], report, R.native_fingerprints(native))
        projected.update(sourceSha256=P.digest(raw), nativePackageSha256=P.digest(native))
        R.write_json(output / "code" / (sid + ".json"), projected)
        code_sources[sid] = {"status": "projected", "sourceSha256": P.digest(raw), "measuredAt": report.get("measured_at")}
    R.write_json(output / "code-sources.json", code_sources)
    files = [{"path": str(p.relative_to(output)), "bytes": p.stat().st_size, "sha256": R.file_hash(p)} for p in sorted(output.rglob("*")) if p.is_file() and p not in (output/'manifest.json', output/'manifest.sha256')]
    value = {**{k: v for k, v in previous.items() if k != "files"}, "schema": "progress-reconciliation-inputs/1",
             "snapshotId": "release-table-gap-20261220.3", "publication": native_manifest["publication"],
             "capturedAt": started, 'completedAt': R.now(), "refreshedSchools": changed, "retainedSchoolShards": len(baseline_rows) - len(changed), "files": files}
    R.write_json(output / "manifest.json", value)
    (output / "manifest.sha256").write_text(R.file_hash(output / "manifest.json") + "\n")
    return {"refreshedSchools": changed, "retainedSchoolShards": value["retainedSchoolShards"], "files": len(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "prior", "original-site", "site", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    print(json.dumps(capture(args.baseline, args.prior, args.original_site, args.site, args.output, args.workers)), flush=True)


if __name__ == "__main__":
    main()
