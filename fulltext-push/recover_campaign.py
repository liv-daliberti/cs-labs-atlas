"""Monitor distinct new full papers against a frozen missing-paper baseline and refill recovery batches."""

import argparse
import contextlib
import csv
import datetime as dt
import errno
import fcntl
import hashlib
import io
import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path

import atlas_paths as P
import recover_missing as R


class Identities:
    """Exact identifiers, accepted editions and identical bytes form one paper; titles never merge papers."""

    def __init__(self):
        self.parent = {}

    def root(self, key):
        self.parent.setdefault(key, key)
        while self.parent[key] != key:
            self.parent[key] = self.parent[self.parent[key]]
            key = self.parent[key]
        return key

    def join(self, keys):
        roots = sorted({self.root(k) for k in keys if k})
        for key in roots[1:]:
            self.parent[key] = roots[0]
        return roots[0] if roots else None


def tokens(row, school):
    found = set()
    for r in [row] + list(row.get("editions") or []):
        if r.get("atlasWorkId"):
            found.add(r["atlasWorkId"])
        if r.get("oa"):
            found.add("oa:" + R.F.oa_short(r["oa"]))
        if r.get("doi"):
            found.add("doi:" + R.F.ndoi(r["doi"]))
        if r.get("work"):
            found.add("work:" + school + ":" + r["work"])
    if row.get("arxiv"):
        found.add("doi:10.48550/arxiv." + row["arxiv"])
    return found


def missing_tokens(r, school):
    key = r["paper_key"]
    return tokens(
        dict(
            r,
            oa=key if key.startswith("https://openalex.org/") else None,
            work=key if not key.startswith("https://openalex.org/") else None,
        ),
        school,
    )


def read_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def csv_snapshot(path):
    # Read before checking any PDFs: a live exporter replaces the NFS inode every few minutes.
    for attempt in range(5):
        try:
            return list(csv.DictReader(io.StringIO(path.read_text())))
        except OSError as exc:
            if exc.errno != errno.ESTALE or attempt == 4:
                raise
            time.sleep(0.2)


def freeze(a):
    path = a.run / "baseline.sqlite"
    if path.exists():
        return
    graph, available, missing, evidence = Identities(), set(), [], []
    ready = P.HOMOGENIZATION_STUDY / "work/ai-detector-units-20261204/inputs.sqlite"
    with contextlib.closing(R.ro(ready)) as db:
        for r in db.execute("select p.paper_id,p.oa,p.doi from papers p join eligible_fulltext e using(paper_id)"):
            keys = tokens(dict(atlasWorkId=r["paper_id"], oa=r["oa"], doi=r["doi"]), "")
            graph.join(keys)
            available.update(keys)
    for school in R.SCHOOLS:
        source = a.initial_report / f"missing-{school}.csv"
        with source.open(newline="") as f:
            rows = list(csv.DictReader(f))
        missing_keys = {r["paper_key"] for r in rows}
        for key, paper in R.F.lab_papers(school).items():
            keys = tokens(paper, school)
            graph.join(keys)
            # A row absent from the original missing inventory is conservatively treated as already available.
            if key not in missing_keys:
                available.update(keys)
        for r in rows:
            keys = missing_tokens(r, school)
            graph.join(keys)
            missing.append((school, r["paper_key"], r["catalog_work"], min(keys)))
        evidence.append(
            dict(
                school=school,
                path=str(source),
                sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                missing=len(rows),
            )
        )
        R.log(baseline_school=school, missing=len(rows))
    available_roots = {graph.root(k) for k in available}
    temporary = path.with_suffix(".tmp.sqlite")
    temporary.unlink(missing_ok=True)
    with sqlite3.connect(temporary) as db:
        db.executescript(
            "create table aliases(token text primary key,component text);"
            "create table components(id text primary key,baseline_available integer);"
            "create table missing(school text,paper_key text,work_id text,component text);"
            "create index missing_school on missing(school,work_id);"
        )
        db.executemany("insert into aliases values(?,?)", ((k, graph.root(k)) for k in graph.parent))
        components = {graph.root(k) for k in graph.parent}
        db.executemany("insert into components values(?,?)", ((k, int(k in available_roots)) for k in components))
        db.executemany(
            "insert into missing values(?,?,?,?)", ((s, key, wid, graph.root(token)) for s, key, wid, token in missing)
        )
    temporary.replace(path)
    R.atomic(
        a.report / "BASELINE.json",
        dict(
            frozen_at=now(),
            baseline=str(path),
            baseline_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            components=len(components),
            baseline_available=len(available_roots),
            missing_school_paper_records=len(missing),
            ready_input=str(ready),
            evidence=evidence,
            rule="Exact IDs, DOI and accepted edition links; availability in any school excludes a paper. "
            "Rows absent from the original missing inventory are conservatively excluded.",
        ),
    )


FIELDS = ["school", "id", "title", "doi", "year", "status", "sha256", "byte_count", "download_url", "identity_check", "path", "verified"]


def distinct_new(rows, aliases, missing, available, held=frozenset()):
    """Rows have already passed canonical storage and quality checks. held: file hashes an earlier campaign counted (2026-12-07: 60 papers of the
    second campaign were second records, mostly arXiv versions, of papers the first one had counted)."""
    graph, keyed, baseline = Identities(), [], {"sha256:" + h for h in held}
    for row in rows:
        prefix = row["school"] + "_oa_"
        oa = row["id"].removeprefix(prefix)
        oa = ("https://openalex.org/" + oa
              if row["id"].startswith(prefix) and oa.startswith("W") and oa[1:].isdigit() else None)
        components = {
            aliases[t] for t in tokens(dict(doi=row.get("doi"), work=row["id"], oa=oa), row["school"]) if t in aliases
        }
        components.update(missing.get((row["school"], row["id"]), set()))
        if not components:
            continue
        keys = ["component:" + c for c in components] + ["sha256:" + row["sha256"]]
        representative = graph.join(keys)
        baseline.update("component:" + c for c in components if c in available)
        keyed.append((representative, components, row))
    excluded = {graph.root(k) for k in baseline if k in graph.parent}
    groups = {}
    recovered = set()
    for representative, components, row in keyed:
        key = graph.root(representative)
        if key not in excluded:
            groups.setdefault(key, row)
            recovered.update(components)
    return list(groups.values()), sorted(recovered)


def canonical_row(row, connections, cache):
    """Require the actual registered, regular in-store object and native copy eligibility."""
    school = row["school"]
    store = P.store(school)
    if school not in connections:
        connections[school] = R.ro(store / "catalog.sqlite")
    db = connections[school]
    work = db.execute("select status from works where id=?", (row["id"],)).fetchone()
    if not work:
        return None
    for asset in db.execute(
        "select path,identity_check from assets where work_id=? and sha256=?", (row["id"], row["sha256"])
    ):
        if not asset["path"]:
            continue
        path = store / asset["path"]
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(store.resolve()):
            continue
        if not asset["identity_check"] or asset["identity_check"] == "provider_link_only_review_pending":
            continue
        stat = path.stat()
        key = json.dumps(
            [
                school,
                row["id"],
                row["sha256"],
                str(path),
                stat.st_size,
                stat.st_mtime_ns,
                work["status"],
                asset["identity_check"],
            ]
        )
        saved = cache.execute("select eligible from checks where key=?", (key,)).fetchone()
        if saved is None:
            status, _ = R.F.CQ.catalog_status(db, store, row["id"], work["status"])
            eligible = status in R.LOCAL
            if eligible:
                R.verify_file(path, row["sha256"])
            cache.execute("insert into checks values(?,?)", (key, int(eligible)))
        else:
            eligible = bool(saved[0])
        if eligible:
            return dict(row, path=str(path))
    return None


def added_school(school, aliases, available=frozenset()):
    """A school counted besides the frozen baseline's (owner 2026-12-06: Northwestern), listed in the run's ADDED-SCHOOLS.json. Its own loop fills
    its store, which was empty when the campaign began. -> (its catalog's copies, {(school, work): components}); a paper the baseline knows keeps
    that component, so a copy any baseline school already had stays excluded and a paper recovered twice counts once. Papers the baseline already
    had are left out here, so a school with a large store (UIUC, Harvard) does not have every old file hashed again."""
    known = {}
    for paper in R.F.lab_papers(school).values():
        wid = paper.get("work") or R.F.oa_work_id(school, paper)
        known[(school, wid)] = {aliases.get(t, t) for t in tokens(paper, school)}
    with contextlib.closing(R.ro(P.store(school) / "catalog.sqlite")) as db:
        rows = [
            dict(r, school=school, verified="1")
            for r in db.execute(
                "select w.id,w.title,w.doi,w.year,w.status,a.sha256,a.bytes as byte_count,a.url as download_url,a.identity_check "
                "from works w join assets a on a.work_id=w.id where a.kind in ('pdf','xml')"
            )
            if (school, r["id"]) in known and not known[(school, r["id"])] & available
        ]
    return rows, known


def audit(a, rounds):
    with contextlib.closing(R.ro(a.run / "baseline.sqlite")) as db:
        aliases = dict(db.execute("select token,component from aliases"))
        available = {r[0] for r in db.execute("select id from components where baseline_available=1")}
        missing = {}
        for s, wid, component in db.execute("select school,work_id,component from missing where work_id!=''"):
            missing.setdefault((s, wid), set()).add(component)
    rows, connections, source_count = [], {}, 0
    try:
        with sqlite3.connect(a.run / "quality-cache.sqlite") as cache:
            cache.execute("create table if not exists checks(key text primary key,eligible integer)")
            for round_ in rounds:
                path = Path(round_["report"]) / "recovered-papers.csv"
                if not path.exists():
                    continue
                for row in csv_snapshot(path):
                    if row["verified"] == "1":
                        source_count += 1
                        if eligible := canonical_row(row, connections, cache):
                            rows.append(eligible)
                        if source_count % 50 == 0:
                            cache.commit()
            for school in read_json(a.run / "ADDED-SCHOOLS.json", []):
                copies, known = added_school(school, aliases, available)
                missing.update(known)
                for row in copies:
                    source_count += 1
                    if eligible := canonical_row(row, connections, cache):
                        rows.append({k: eligible[k] for k in FIELDS})
                    if source_count % 50 == 0:  # 2026-12-10: a tick killed mid-school kept none of that school's file checks
                        cache.commit()
                cache.commit()
    finally:
        for db in connections.values():
            db.close()
    held = {r["sha256"] for path in read_json(a.run / "PRIOR-PAPERS.json", []) for r in csv_snapshot(Path(path))}
    unique, components = distinct_new(rows, aliases, missing, available, held)
    output = a.report / "new-papers.tmp.csv"
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(unique[0]) if unique else ["school", "id", "path", "sha256"])
        writer.writeheader()
        writer.writerows(unique)
    output.replace(a.report / "new-papers.csv")
    value = dict(
        checked_at=now(),
        target=a.target,
        new_distinct_verified_papers=len(unique),
        remaining=max(0, a.target - len(unique)),
        verified_source_records=source_count,
        canonical_quality_eligible_records=len(rows),
        recovered_components=components,
        storage="original_school_stores",
        minimum_free_GiB=R.MIN_FREE_GIB,
        index=str(a.report / "new-papers.csv"),
        baseline=str(a.run / "baseline.sqlite"),
        rounds=rounds,
    )
    R.atomic(a.report / "PROGRESS.json", value)
    R.log(progress={k: v for k, v in value.items() if k not in ("recovered_components", "rounds")})
    return value


def monitor_slot(environ=os.environ):
    """The monitor's own Slurm slot. 2026-12-10: its audit grew with the count (4 min at 1.6k papers, 33 min at 7.2k) and a
    59-minute tick was killed, so a campaign can set RECOVERY_MONITOR_PARTITION / _ACCOUNT / _TIME (more than 60 minutes needs
    an account's own partition: partition all routes longer jobs away). Unset: the shared 59-minute slot, as before."""
    part = environ.get("RECOVERY_MONITOR_PARTITION")
    return (part, environ.get("RECOVERY_MONITOR_ACCOUNT") or None, environ.get("RECOVERY_MONITOR_TIME", "00:59:00")) if part else None


def submit(script, args, log, *, begin=None, env=None, slot=None):
    """`slot`: (partition, account or None, time); default the shared 59-minute slot of partition all."""
    partition, account, limit = slot or ("all", None, "00:59:00")
    opts = [
        "--parsable",
        "--chdir=" + str(P.CODE),
        "--partition=" + partition,
        "--cpus-per-task=2",
        "--mem=16G",
        "--time=" + limit,
        "--exclude=node302,node014,node805,node808",
        "--output=" + str(log),
    ]
    if account:
        opts.append("--account=" + account)
    if begin:
        opts.append("--begin=" + begin)
    opts += [str(script)] + args
    subprocess.run(["sbatch", "--test-only"] + opts, env=env, check=True)
    return subprocess.check_output(["sbatch"] + opts, env=env, text=True).strip().split(";")[0]


def dispatch_round(round_, limit):
    env = dict(os.environ, RECOVERY_RUN=round_["run"], RECOVERY_REPORT=round_["report"], RECOVERY_LIMIT=str(limit))
    return submit(
        P.FULLTEXT_PUSH / "recover-missing.slurm",
        ["dispatch"],
        Path(round_["run"]) / "logs/campaign-dispatch-%j.out",
        env=env,
    )


def prior_runs(a, rounds):
    """Every run whose URL outcomes must not be repeated: earlier campaigns named by the inventory, then this campaign's rounds."""
    return list(dict.fromkeys(read_json(a.initial_run / "PRIOR-RUNS.json", []) + [r["run"] for r in rounds]))


def coordinate(complete=False):
    """RECOVERY_CAMPAIGN_LEASE and RECOVERY_CAMPAIGN_TASKS (space-separated) name this campaign's lease and queue tasks;
    both are required, so a later campaign never renews or completes another campaign's records."""
    lease = os.environ["RECOVERY_CAMPAIGN_LEASE"]
    tasks = os.environ["RECOVERY_CAMPAIGN_TASKS"].split()
    session = os.environ.get("ATLAS_SESSION")
    if not session:
        raise RuntimeError("Campaign monitoring needs its owning ATLAS_SESSION")
    commit = os.environ["CS_ATLAS_SNAPSHOT_COMMIT"]
    subprocess.run([str(P.CODE / "bin/atlas"), "lease", "acquire", lease,
                    "--session", session], check=True)
    for task in tasks:
        args = [
            str(P.CODE / "bin/atlas"),
            "task",
            "done" if complete else "heartbeat",
            task,
            "--session",
            session,
            "--commit",
            commit,
        ]
        if not complete:
            args += ["--running", "--job", os.environ["SLURM_JOB_ID"]]
        subprocess.run(args, check=True)


def tick(a):
    coordinate()
    freeze(a)
    rounds = read_json(a.run / "ROUNDS.json", [dict(run=str(a.initial_run), report=str(a.initial_report))])
    R.atomic(a.run / "ROUNDS.json", rounds)
    progress = audit(a, rounds)
    if progress["remaining"] == 0:
        R.atomic(a.run / "COMPLETE.json", {k: v for k, v in progress.items() if k != "recovered_components"})
        coordinate(complete=True)
        return
    current = rounds[-1]
    run = Path(current["run"])
    report = Path(current["report"])
    if (report / "ATTENTION.json").exists():
        R.atomic(a.report / "ATTENTION.json", dict(reason="Recovery round needs review", round=current))
        return
    if (run / "COMPLETE.json").exists():
        prepared = read_json(run / "PREPARED.json", {})
        if len(rounds) > 1 and not prepared.get("selected", 0):
            R.atomic(
                a.report / "ATTENTION.json",
                dict(
                    reason="No unattempted known sources remain; discover additional sources",
                    progress=progress["new_distinct_verified_papers"],
                ),
            )
            return
        number = len(rounds)
        run = a.run / "batches" / f"{a.run.name}-r{number:03}"
        report = a.report / f"round-{number:03}"
        run.mkdir(parents=True, exist_ok=True)
        report.mkdir(parents=True, exist_ok=True)
        (run / "logs").mkdir(exist_ok=True)
        R.atomic(run / "PRIOR-RUNS.json", prior_runs(a, rounds))
        R.atomic(
            run / "GOAL.json",
            dict(baseline=str(a.run / "baseline.sqlite"), recovered_components=progress["recovered_components"]),
        )
        R.atomic(run / "REGISTRATION-SCOPE.json", read_json(a.initial_run / "REGISTRATION-SCOPE.json"))
        R.atomic(run / "PREPARE-JOBS.json", dict(job="", attempts=0))
        current = dict(run=str(run), report=str(report))
        rounds.append(current)
        R.atomic(a.run / "ROUNDS.json", rounds)
        current["dispatcher"] = dispatch_round(current, a.limit)
        R.atomic(a.run / "ROUNDS.json", rounds)
    else:
        # Read scheduler state once per monitor cycle, never a tight polling loop.
        live = subprocess.check_output(["squeue", "-u", os.environ["USER"], "-h", "-o", "%i %j"], text=True)
        names = {line.split()[1] for line in live.splitlines() if len(line.split()) > 1}
        if not names.intersection({"known-fulltext-watch", "known-fulltext-recovery", "known-fulltext-prepare"}):
            current["dispatcher"] = dispatch_round(current, a.limit)
            R.atomic(a.run / "ROUNDS.json", rounds)
    job = submit(P.FULLTEXT_PUSH / "recover-campaign.slurm", [], a.run / "logs/monitor-%j.out", begin="now+10minutes", slot=monitor_slot())
    R.atomic(a.run / "MONITOR.json", dict(job=job, checked_at=now(), progress=progress["new_distinct_verified_papers"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--initial-run", type=Path, required=True)
    parser.add_argument("--initial-report", type=Path, required=True)
    parser.add_argument("--target", type=int, default=10000)
    parser.add_argument("--limit", type=int, default=1000)
    a = parser.parse_args()
    for path in (a.run, a.initial_run):
        R.require_project_run(path)
    a.run.mkdir(parents=True, exist_ok=True)
    a.report.mkdir(parents=True, exist_ok=True)
    with (a.run / ".monitor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        tick(a)


if __name__ == "__main__":
    main()
