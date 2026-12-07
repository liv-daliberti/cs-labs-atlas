"""Recover known missing full texts into the original school stores.

The native guarded collector works under each school's staged directory; verified
objects are placed as regular files in its existing objects directory.
"""

import argparse
import collections
import concurrent.futures
import contextlib
import csv
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import ftp_common as F
import collector_quality as Q
import robots_papers as RP

SCHOOLS = "epfl mit cmu jhu princeton stanford berkeley oxford uwashington toronto cambridge uchicago harvard tsinghua gatech purdue utaustin uiuc hkust vt michigan ethz cornell umd washu sjtu nus nyu cuhk zju ntu northeastern ustc ucsd pku whu uestc seu kaist hit northwestern tau edinburgh mpg".split()
LOCAL = ("downloaded", "fulltext_xml")
# Owner decision D-0110: this recovery campaign may use primary storage down to 100 GiB free.
MIN_FREE_GIB = 100


def log(**kw):
    print(json.dumps(kw, ensure_ascii=False, default=str), flush=True)


def atomic(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def ro(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=120)
    db.row_factory = sqlite3.Row
    return db


def guard(root, limit=MIN_FREE_GIB):
    free = shutil.disk_usage(root).free / (1 << 30)
    if free < limit:
        raise RuntimeError(f"download storage has {free:.1f} GiB free, below {limit} GiB floor")
    return free


def recovery_store(run, school):
    # The native identity checker infers the school from the catalog directory name.
    return P.store(school) / "staged" / run.name / school


def require_project_run(run):
    if not run.resolve().is_relative_to(P.ROOT.resolve()):
        raise ValueError("Recovery control files must stay in the project; papers use the original school stores")


def wrapper():
    w = Q._load("collector_wrapper", P.vendor("cmu_tools") / "collector_wrapper.py")
    import copy_quality

    Q.install(w, copy_quality)
    RP.install(w)
    return w


def live_schools():
    ids = set(subprocess.check_output(["squeue", "-u", os.environ["USER"], "-h", "-o", "%i"], text=True).split())
    live = []
    for s in SCHOOLS:
        p = P.store(s) / "loop-state.json"
        try:
            if str(json.loads(p.read_text()).get("slurm_job")) in ids:
                live.append(s)
        except (OSError, ValueError):
            pass
    return live


# Recorded without the URL being asked (2026-12-06): a shared cooldown, a robots.txt that could not be read, or the Handle resolver paused by other
# repositories' broken handles. Open again once; a run that carries the marker below applied this rule, so its rows are final. Hosts that refused us
# ('Repeated access or network failures' anywhere else, 403, bot challenges) are not reopened.
NEVER_ASKED = (
    "(coalesce(detail,'') like 'source_paused:%cooling down%' or coalesce(detail,'') like 'source_paused: HTTP 429; retry later%' "
    "or coalesce(detail,'') like 'source_paused: robots policy unavailable%' "
    "or (coalesce(detail,'') like 'source_paused: Repeated access%' and url like '%://hdl.handle.net/%'))"
)
NEVER_ASKED_MARKER = "NEVER-ASKED-REOPENED.json"
RESTRICTED_SITE = re.compile(r"research-collection\.ethz\.ch/|hdl\.handle\.net/20\.500\.11850/|doi\.org/10\.3929/ethz", re.I)  # collector_wrapper.RESTRICTED
# 2026-12-07: from the campus network a journal publisher may serve its licensed copy. Of 117 publisher files campaign 3 took without a recorded
# licence, OpenAlex listed 68 as not open at the publisher. A publisher's own link is asked only when the candidate carries a licence.
SUBSCRIPTION_HOST = re.compile(
    r"(?:^|\.)(?:acm\.org|ieee\.org|computer\.org|sciencedirect\.com|elsevier\.com|els-cdn\.com|cell\.com|thelancet\.com|springer\.com|nature\.com|wiley\.com|"
    r"tandfonline\.com|sagepub\.com|cambridge\.org|oup\.com|silverchair\.com|silverchair-cdn\.com|jstor\.org|science\.org|annualreviews\.org|"
    r"informs\.org|aps\.org|iop\.org|siam\.org|pnas\.org|degruyter\.com|emerald\.com|worldscientific\.com|direct\.mit\.edu|ams\.org|asme\.org|"
    r"ascelibrary\.org|asce\.org|aip\.org|scitation\.org|acs\.org|rsc\.org|karger\.com|lww\.com|jamanetwork\.com|bmj\.com|optica\.org|osapublishing\.org|"
    r"spiedigitallibrary\.org|igi-global\.com|inderscience\.com|inderscienceonline\.com|liebertpub\.com|royalsocietypublishing\.org|nejm\.org|aiaa\.org|"
    r"iospress\.com|iospress\.nl)$", re.I)


def licensed_copy_risk(candidate):
    host = urlsplit(candidate["url"] or "").hostname or ""
    return bool(SUBSCRIPTION_HOST.search(host)) and not (candidate["license"] or "").strip()



def choose_pending(db, work_ids):
    """Only never-attempted source candidates; existing denials and challenges remain respected.
    With ATLAS_ROBOTS_PAPERS=1 a URL whose every attempt was a robots.txt refusal counts as never attempted."""
    refusal = f" and coalesce(a.detail,'') not like '%{RP.REFUSED}%'" if RP.enabled() else ""
    out = collections.defaultdict(list)
    for offset in range(0, len(work_ids), 200):
        part = work_ids[offset : offset + 200]
        sql = (
            "select c.* from candidates c where c.work_id in ("
            + ",".join("?" * len(part))
            + ") and not exists (select 1 from attempts a where a.work_id=c.work_id and a.url=c.url" + refusal + " and not " + NEVER_ASKED.replace("detail", "a.detail").replace(" url ", " a.url ") + ")"
        )
        for r in db.execute(sql, part):
            u = r["url"] or ""
            if urlsplit(u).scheme in ("https", "http") and urlsplit(u).hostname and not RESTRICTED_SITE.search(u) and not licensed_copy_risk(r):
                out[r["work_id"]].append(dict(r))
    return out


def previous_attempts(run, school):
    """Carry URL outcomes across batches, including refusals that were never published. A robots.txt refusal from a run
    that applied the strict rule is open again once ATLAS_ROBOTS_PAPERS=1; one from a relaxed run is final."""
    manifest = run / "PRIOR-RUNS.json"
    attempted = set()
    for previous in json.loads(manifest.read_text()) if manifest.exists() else []:
        path = recovery_store(Path(previous), school) / "catalog.sqlite"
        if path.exists():
            with contextlib.closing(ro(path)) as db:
                reopen = RP.enabled() and not (Path(previous) / "ROBOTS-RELAXED.json").exists()
                where = f" where coalesce(detail,'') not like '%{RP.REFUSED}%'" if reopen else " where 1"
                if not (Path(previous) / NEVER_ASKED_MARKER).exists():
                    where += " and not " + NEVER_ASKED
                attempted.update(tuple(r) for r in db.execute("select work_id,url from attempts" + where))
    return attempted


def goal_papers(run, school, papers):
    """An optional campaign baseline limits work to globally missing, not-yet-recovered papers."""
    marker = run / "GOAL.json"
    if not marker.exists():
        return papers
    goal = json.loads(marker.read_text())
    recovered = set(goal.get("recovered_components", []))
    with contextlib.closing(ro(Path(goal["baseline"]))) as db:
        eligible = {
            r["paper_key"]
            for r in db.execute(
                "select m.paper_key,m.component from missing m join components c on c.id=m.component "
                "where m.school=? and c.baseline_available=0", (school,)
            )
            if r["component"] not in recovered
        }
        # 2026-12-07: a school in ADDED-SCHOOLS.json also has its later papers tried (a list rebuilt after the freeze), unless any school had the text.
        added = Path(goal["baseline"]).with_name("ADDED-SCHOOLS.json")
        if added.exists() and school in json.loads(added.read_text()):
            import recover_campaign as C  # it imports this module

            aliases = dict(db.execute("select token,component from aliases"))
            closed = recovered | {r["id"] for r in db.execute("select id from components where baseline_available=1")}
            for key, r in papers.items():
                components = {aliases.get(t, t) for t in C.tokens(r, school)}
                if components and not components & closed:
                    eligible.add(key)
    return {key: r for key, r in papers.items() if key in eligible}


def preparation_order(run):
    """Start campaign preparation with the largest most recently observed source queues."""
    if not (run / "GOAL.json").exists():
        return SCHOOLS
    counts = {}
    manifest = run / "PRIOR-RUNS.json"
    for previous in json.loads(manifest.read_text()) if manifest.exists() else []:
        path = Path(previous) / "PREPARED.json"
        if path.exists():
            counts.update({r["school"]: int(r.get("unattempted_works") or 0)
                           for r in json.loads(path.read_text())["schools"]})
    return sorted(SCHOOLS, key=lambda s: -counts.get(s, 0))


def dispatch_order(run):
    """Keep original shard numbers while starting large prepared campaign batches first."""
    order = list(enumerate(SCHOOLS))
    if (run / "GOAL.json").exists():
        sizes = {}
        for school in SCHOOLS:
            path = run / f"PREPARED-{school}.json"
            sizes[school] = json.loads(path.read_text())["selected"] if path.exists() else 0
        order.sort(key=lambda pair: -sizes[pair[1]])
    return order


def targeted_state(school, papers):
    """Use the same exact-ID/DOI rules, but quality-check only possible lab-paper matches."""
    ids = set()
    dois = set()
    for r in papers.values():
        for e in [r] + list(r.get("editions") or []):
            ids.update(x for x in [e.get("work"), f"{school}_oa_{F.oa_short(e.get('oa'))}"] if x)
            if e.get("doi"):
                dois.add(F.ndoi(e["doi"]))
        if r.get("arxiv"):
            dois.add("10.48550/arxiv." + r["arxiv"])
    store = P.store(school)
    if not (store / "catalog.sqlite").exists():
        return dict(status={}, doi={}, title={}, local=set(), alias={})
    db = ro(store / "catalog.sqlite")
    aliases = F.alias_map(db)
    matches = [(i, d, st) for i, d, st in F.works_rows(db, "id, doi, status") if i in ids or F.ndoi(d) in dois]
    canonical = {aliases.get(i, i) for i, _, _ in matches}
    status = {}
    for i in canonical:
        row = db.execute("select status from works where id=?", (i,)).fetchone()
        if row:
            status[i] = F.CQ.catalog_status(db, store, i, row[0])[0]
    bydoi = {}
    for i, d, _ in matches:
        i = aliases.get(i, i)
        if d and (F.ndoi(d) not in bydoi or status.get(i) in LOCAL):
            bydoi[F.ndoi(d)] = i
    for alias, c in aliases.items():
        if c in status:
            status[alias] = status[c]
    db.close()
    return dict(status=status, doi=bydoi, title={}, local=set(), alias=aliases)


def prepare(a):
    started = time.monotonic()
    guard(P.ROOT)
    w = wrapper()
    info = []
    active = set(live_schools())
    scope = a.run / "REGISTRATION-SCOPE.json"
    owned = set(json.loads(scope.read_text())["schools"]) if scope.exists() else set(SCHOOLS)
    a.report.mkdir(parents=True, exist_ok=True)
    atomic(a.run / NEVER_ASKED_MARKER, dict(rule="NEVER_ASKED", since="2026-12-06"))
    if RP.enabled():
        atomic(a.run / "ROBOTS-RELAXED.json", dict(rule=RP.ENV, decision="owner 2026-12-06"))
    for s in preparation_order(a.run):
        marker = a.run / f"PREPARED-{s}.json"
        if marker.exists():
            info.append(json.loads(marker.read_text()))
            continue
        if time.monotonic() - started > a.budget:
            return 75
        papers = goal_papers(a.run, s, F.lab_papers(s))
        log(stage="resolving_known_papers", school=s, papers=len(papers))
        state = targeted_state(s, papers)
        missing = [(key, r, F.match_work(s, r, state)) for key, r in papers.items() if not F.is_local(s, r, state)]
        count = dict(
            school=s,
            known_papers=len(papers),
            missing_papers=len(missing),
            not_in_catalog=sum(not x[2] for x in missing),
            active_loop=s in active,
            outside_registration_scope=s not in owned,
            selected=0,
            unattempted_works=0,
        )
        # Keep an exact paper list even for schools another collector already owns.
        with (a.report / f"missing-{s}.csv").open("w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["school", "paper_key", "atlas_work_id", "title", "year", "doi", "pis", "catalog_work"])
            wr.writerows(
                (
                    s,
                    k,
                    r.get("atlasWorkId"),
                    r.get("title"),
                    r.get("year"),
                    r.get("doi"),
                    json.dumps(r.get("pis") or [], ensure_ascii=False),
                    wid,
                )
                for k, r, wid in missing
            )
        if s in owned and s not in active and s not in a.exclude:
            source = ro(P.store(s) / "catalog.sqlite")
            by_id = {wid: r for _, r, wid in missing if wid}
            pending = choose_pending(source, list(by_id))
            prior = previous_attempts(a.run, s)
            pending = {
                wid: [r for r in locs if (wid, r["url"]) not in prior]
                for wid, locs in pending.items()
            }
            pending = {wid: locs for wid, locs in pending.items() if locs}
            count["unattempted_works"] = len(pending)

            # Prioritize public repositories and open proceedings; all other candidates still use native policy checks.
            def priority(wid):
                urls = [r["url"] for r in pending[wid]]
                public = any(
                    any(
                        h in u
                        for h in (
                            "storage.googleapis.com/arxiv",
                            "pmc-oa-opendata",
                            "openreview.net",
                            "aclanthology.org",
                            "proceedings.mlr.press",
                            "openaccess.thecvf.com",
                            "usenix.org",
                        )
                    )
                    for u in urls
                )
                return (not public, -int(by_id[wid].get("year") or 0), wid)

            selected = sorted(pending, key=priority)[: a.limit]
            out = recovery_store(a.run, s)
            out.mkdir(parents=True, exist_ok=True)
            dst = w.c.base.connect(out)
            dst.execute(
                "create table if not exists assets(work_id text,kind text,url text,path text,sha256 text,bytes integer,version text,license text,metadata_source text,downloaded_at text,identity_check text,primary key(work_id,kind,url))"
            )
            cols = [r[1] for r in dst.execute("pragma table_info(works)")]
            for wid in selected:
                r = dict(source.execute("select * from works where id=?", (wid,)).fetchone())
                r.update(
                    status="queued",
                    file_path=None,
                    sha256=None,
                    byte_count=None,
                    pages=None,
                    download_url=None,
                    downloaded_at=None,
                    identity_check=None,
                )
                dst.execute(
                    "insert or ignore into works(" + ",".join(cols) + ") values(" + ",".join("?" * len(cols)) + ")",
                    [r.get(c) for c in cols],
                )
                for loc in pending[wid]:
                    dst.execute(
                        "insert or ignore into candidates values(?,?,?,?,?,?)",
                        [
                            loc.get(k)
                            for k in ["work_id", "url", "landing_url", "license", "version", "metadata_source"]
                        ],
                    )
            dst.commit()
            dst.close()
            source.close()
            import store_layout

            store_layout.ensure(out)
            count["selected"] = len(selected)
        atomic(marker, count)
        info.append(count)
        atomic(
            a.report / "PREPARATION.json",
            dict(schools=info, storage=str(a.run), storage_free_GiB=guard(P.ROOT), active_schools=sorted(active)),
        )
        log(prepared=count)
    atomic(
        a.run / "PREPARED.json",
        dict(
            schools=info,
            selected=sum(r["selected"] for r in info),
            missing_school_paper_pairs=sum(r["missing_papers"] for r in info),
            control_root=str(a.run),
            storage="original_school_stores",
            project_free_GiB=shutil.disk_usage(P.ROOT).free / (1 << 30),
            storage_free_GiB=guard(P.ROOT),
            code_commit=os.environ.get("CS_ATLAS_SNAPSHOT_COMMIT"),
        ),
    )


def eligible_result(result):
    return bool(
        result.get("kind") in ("pdf", "xml")
        and result.get("identity_check")
        and result["identity_check"] != "provider_link_only_review_pending"
    )


def fetch(a):
    school = SCHOOLS[a.shard]
    marker = a.run / f"FETCH-{school}.json"
    if marker.exists():
        return
    prep = json.loads((a.run / f"PREPARED-{school}.json").read_text())
    if not prep["selected"]:
        atomic(marker, dict(school=school, selected=0))
        return
    w = wrapper()
    out = recovery_store(a.run, school)
    db = w.c.base.connect(out)
    pending = choose_pending(
        db, [r[0] for r in db.execute("select id from works where status not in ('downloaded','fulltext_xml')")]
    )
    allowed = {urlsplit(r["url"]).hostname for locs in pending.values() for r in locs}
    allowed |= {urlsplit(r.get("landing_url") or "").hostname for locs in pending.values() for r in locs}
    client = w.c.PublicClient(out, allowed - {None})
    jobs = []
    for wid, locs in pending.items():
        work = dict(db.execute("select id,title,doi,year from works where id=?", (wid,)).fetchone())
        work["locations"] = locs
        jobs.append(work)
    # Interleave hosts so a single repository does not occupy every worker.
    groups = collections.defaultdict(list)
    for r in jobs:
        groups[urlsplit(r["locations"][0]["url"]).hostname].append(r)
    queue = []
    while groups:
        for host in list(groups):
            queue.append(groups[host].pop())
            if not groups[host]:
                del groups[host]
    start = time.monotonic()
    launched = 0
    finished = 0

    def status():
        counts = dict(db.execute("select status,count(*) from works group by status"))
        eligible = db.execute(
            "select count(distinct work_id) from assets where identity_check is not null and identity_check != '' and identity_check != 'provider_link_only_review_pending'"
        ).fetchone()[0]
        value = dict(
            school=school,
            selected=prep["selected"],
            works=counts,
            verified=eligible,
            attempted_this_job=finished,
            staging=str(out),
            seconds=round(time.monotonic() - start),
        )
        atomic(a.report / f"STATUS-{school}.json", value)
        log(progress=value)

    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        active = {}
        while launched < len(queue) or active:
            while launched < len(queue) and len(active) < a.workers and time.monotonic() - start < a.budget:
                guard(P.ROOT)
                work = queue[launched]
                active[pool.submit(w.c.process_work, work, client, out)] = work["id"]
                launched += 1
            if not active:
                break
            complete, _ = concurrent.futures.wait(active, timeout=5, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in complete:
                wid = active.pop(future)
                try:
                    result = future.result()
                except Exception as exc:
                    result = dict(
                        work_id=wid, kind=None, attempts=[("recovery_worker", "unavailable", type(exc).__name__)]
                    )
                w.c.save_result(db, result)
                db.commit()
                finished += 1
                if finished % 10 == 0:
                    status()
    status()
    db.close()
    if launched < len(queue):
        return 75
    atomic(marker, dict(school=school, selected=prep["selected"]))


def verify_file(path, digest):
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != digest:
        raise ValueError("downloaded object checksum mismatch")


def place_canonical(src, dst, digest):
    """Keep verified bytes in the original objects directory as a regular file."""
    verify_file(src, digest)
    if dst.exists() and not dst.is_symlink():
        verify_file(dst, digest)
        return "existing_object"
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name("." + dst.name + f".{os.getpid()}.{time.time_ns()}.part")
    try:
        try:
            os.link(src, tmp)
            method = "hard_link"
        except OSError:
            shutil.copy2(src, tmp)
            method = "copy"
        verify_file(tmp, digest)
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)
    assert not dst.is_symlink()
    return method


def export(a):
    with (a.report / ".export.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        return export_locked(a)


def export_locked(a):
    rows = []
    status = []
    for s in SCHOOLS:
        f = recovery_store(a.run, s) / "catalog.sqlite"
        if not f.exists():
            continue
        with contextlib.closing(ro(f)) as db:
            for r in db.execute(
                "select w.id,w.title,w.doi,w.year,w.status,a.path as file_path,a.sha256,a.bytes as byte_count,a.url as download_url,a.identity_check from works w join assets a on a.work_id=w.id where a.kind in ('pdf','xml')"
            ):
                row = dict(r)
                row["school"] = s
                row["path"] = str(f.parent / row.pop("file_path"))
                row["verified"] = int(
                    bool(row["identity_check"]) and row["identity_check"] != "provider_link_only_review_pending"
                )
                rows.append(row)
        p = a.report / f"STATUS-{s}.json"
        if p.exists():
            status.append(json.loads(p.read_text()))
    fields = [
        "school",
        "id",
        "title",
        "doi",
        "year",
        "status",
        "sha256",
        "byte_count",
        "download_url",
        "identity_check",
        "path",
        "verified",
    ]
    tmp = a.report / "recovered-papers.tmp.csv"
    with tmp.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(rows)
    tmp.replace(a.report / "recovered-papers.csv")
    value = dict(
        control_root=str(a.run),
        storage="original_school_stores",
        downloaded=len(rows),
        verified=sum(r["verified"] for r in rows),
        bytes=sum(r["byte_count"] or 0 for r in rows),
        schools_complete=len(list(a.run.glob("FETCH-*.json"))),
        schools=len(SCHOOLS),
        per_school=status,
    )
    atomic(a.report / "STATUS.json", value)
    log(summary=value)


def publish(a):
    """Register verified regular files in the original school objects directory."""
    school = SCHOOLS[a.shard]
    fetch_done_at_start = (a.run / f"FETCH-{school}.json").exists()
    scope = a.run / "REGISTRATION-SCOPE.json"
    if not scope.exists() or school not in json.loads(scope.read_text())["schools"]:
        return
    store = P.store(school)
    staged = recovery_store(a.run, school)
    if not (staged / "catalog.sqlite").exists():
        return
    import copy_quality as CQ

    # The native writer is called under our existing catalog lock; its wrapper would acquire that lock twice.
    Q._load("collect_princeton_fulltext", P.vendor("homogenizing_scripts") / "collect_princeton_fulltext.py")
    writer = Q._load(
        "recovery_catalog_writer", P.vendor("homogenizing_scripts") / "collect_princeton_fulltext_expanded.py"
    )
    with contextlib.closing(ro(staged / "catalog.sqlite")) as src:
        rows = [
            dict(r)
            for r in src.execute(
                "select w.id,w.title,w.doi,w.year,w.status,w.pages,a.* from works w join assets a on a.work_id=w.id where a.kind in ('pdf','xml') and a.identity_check is not null and a.identity_check != 'provider_link_only_review_pending'"
            )
        ]
        if not rows:
            atomic(a.run / f"PUBLISH-{school}.json", dict(fetch_done=fetch_done_at_start, verified=0))
            return
        migrated_backup = (
            store / "backups" / "catalog.recovery-before-unification-20261204-catalog-before-recovery.sqlite"
        )
        backup_marker = staged / "canonical-backup.json"
        if backup_marker.exists():
            backup = Path(json.loads(backup_marker.read_text())["path"])
        elif "20261204" in a.run.name and migrated_backup.exists():  # a later campaign backs up the catalog it starts from
            backup = migrated_backup
            atomic(backup_marker, dict(path=str(backup)))
        else:
            backup = F.backup_catalog(store, "before-fulltext-recovery")
            atomic(backup_marker, dict(path=str(backup)))
        outcomes = []
        dst = sqlite3.connect(store / "catalog.sqlite", timeout=120)
        dst.row_factory = sqlite3.Row
        for r in rows:
            with F.catalog_lock(store):
                current = dst.execute("select id,title,doi,status from works where id=?", (r["id"],)).fetchone()
                if (
                    not current
                    or F.nt(current["title"]) != F.nt(r["title"])
                    or F.ndoi(current["doi"]) != F.ndoi(r["doi"])
                ):
                    outcomes.append(dict(id=r["id"], status="catalog_identity_changed"))
                    continue
                status, _ = CQ.catalog_status(dst, store, r["id"], current["status"])
                if status in LOCAL:
                    outcomes.append(dict(id=r["id"], status="already_local"))
                    continue
                path = staged / r["path"]
                if not path.resolve().is_relative_to(store.resolve()):
                    raise ValueError("paper object is outside its original school store")
                rel = Path("objects") / (r["sha256"] + "." + r["kind"])
                placed = place_canonical(path, store / rel, r["sha256"])
                attempts = [
                    tuple(t)
                    for t in src.execute(
                        "select url,status,detail from attempts where work_id=? and status in ('downloaded','fulltext_xml') order by id",
                        (r["id"],),
                    )
                ]
                result = dict(
                    work_id=r["id"],
                    kind=r["kind"],
                    file_path=str(rel),
                    sha256=r["sha256"],
                    bytes=r["bytes"],
                    pages=r.get("pages"),
                    download_url=r["url"],
                    downloaded_at=r["downloaded_at"],
                    identity_check=r["identity_check"],
                    license=r["license"],
                    version=r["version"],
                    metadata_source=r["metadata_source"],
                    attempts=attempts,
                )
                writer.save_result(dst, result)
                receipt = dict(
                    storage="canonical_object",
                    source=str(path),
                    canonical_path=str(store / rel),
                    sha256=r["sha256"],
                    backup=str(backup),
                    identity=r["identity_check"],
                )
                dst.execute(
                    "insert or replace into receipts values(?,?)",
                    ("missing-fulltext-20261204:" + r["id"], json.dumps(receipt)),
                )
                dst.commit()
                outcomes.append(dict(id=r["id"], status="registered", **receipt, placed=placed))
        dst.close()
    previous = a.report / f"REGISTERED-{school}.json"
    # A continuation keeps the first registration receipts rather than relabeling them already-local.
    old = json.loads(previous.read_text())["rows"] if previous.exists() else []
    combined = {r["id"]: r for r in old}
    for r in outcomes:
        if combined.get(r["id"], {}).get("status") != "registered":
            combined[r["id"]] = r
    atomic(previous, dict(school=school, rows=list(combined.values())))
    atomic(a.run / f"PUBLISH-{school}.json", dict(fetch_done=fetch_done_at_start, verified=len(rows)))
    log(published=school, counts=dict(collections.Counter(r["status"] for r in outcomes)))


def school_done(run, school):
    marker = run / f"PUBLISH-{school}.json"
    return (
        (run / f"FETCH-{school}.json").exists()
        and marker.exists()
        and json.loads(marker.read_text()).get("fetch_done", False)
    )


def dispatch(a):
    """At most four school jobs; completion markers and a finite attempt limit make restarts safe."""
    try:
        free = guard(P.ROOT)
    except RuntimeError:
        free = shutil.disk_usage(P.ROOT).free / (1 << 30)
        atomic(
            a.report / "STORAGE_STATUS.json",
            dict(
                status="waiting_for_primary_storage_headroom",
                free_GiB=free,
                required_GiB=MIN_FREE_GIB,
                storage="original_school_stores",
            ),
        )
        export(a)
        args = [
            "--parsable",
            "--begin=now+10minutes",
            "--chdir=" + str(P.CODE),
            "--job-name=known-fulltext-watch",
            "--partition=all",
            "--cpus-per-task=1",
            "--mem=4G",
            "--time=00:15:00",
            "--exclude=node302,node014,node805,node808",
            "--output=" + str(a.run / "logs/watch-%j.out"),
            str(P.FULLTEXT_PUSH / "recover-missing.slurm"),
            "dispatch",
        ]
        subprocess.run(["sbatch", "--test-only"] + args, check=True)
        log(waiting_for_space=free, next_watch=subprocess.check_output(["sbatch"] + args, text=True).strip())
        return
    atomic(
        a.report / "STORAGE_STATUS.json",
        dict(status="ready", free_GiB=free, required_GiB=MIN_FREE_GIB, storage="original_school_stores"),
    )
    path = a.run / "DISPATCH.json"
    state = json.loads(path.read_text()) if path.exists() else {}
    live = set(subprocess.check_output(["squeue", "-u", os.environ["USER"], "-h", "-o", "%i"], text=True).split())
    if not (a.run / "PREPARED.json").exists():
        pp = a.run / "PREPARE-JOBS.json"
        preparation = (
            json.loads(pp.read_text())
            if pp.exists()
            else dict(job=json.loads((a.run / "JOBS.json").read_text())["prepare"], attempts=1)
        )
        if preparation["job"] not in live and preparation["attempts"] < 8:
            args = [
                "--parsable",
                "--chdir=" + str(P.CODE),
                "--job-name=known-fulltext-prepare",
                "--partition=all",
                "--cpus-per-task=4",
                "--mem=16G",
                "--time=00:59:00",
                "--exclude=node302,node014,node805,node808",
                "--output=" + str(a.run / "logs/prepare-%j.out"),
                str(P.FULLTEXT_PUSH / "recover-missing.slurm"),
                "prepare",
            ]
            subprocess.run(["sbatch", "--test-only"] + args, check=True)
            preparation = dict(
                job=subprocess.check_output(["sbatch"] + args, text=True).strip().split(";")[0],
                attempts=preparation["attempts"] + 1,
            )
        atomic(pp, preparation)
        if preparation["job"] not in live and preparation["attempts"] >= 8:
            atomic(
                a.report / "ATTENTION.json",
                dict(reason="Target preparation exhausted eight attempts; inspect the preparation logs."),
            )
            return
    slots = 4 - sum(r["job"] in live for r in state.values())
    script = str(P.FULLTEXT_PUSH / "recover-missing.slurm")
    for i, school in dispatch_order(a.run):
        prep = a.run / f"PREPARED-{school}.json"
        if not prep.exists() or not json.loads(prep.read_text())["selected"] or school_done(a.run, school):
            continue
        old = state.get(school, {})
        if old.get("job") in live or old.get("attempts", 0) >= 8 or slots <= 0:
            continue
        args = [
            "--parsable",
            "--chdir=" + str(P.CODE),
            "--job-name=known-fulltext-recovery",
            "--partition=all",
            "--cpus-per-task=4",
            "--mem=16G",
            "--time=00:59:00",
            "--exclude=node302,node014,node805,node808",
            "--export=ALL,RECOVERY_SHARD=" + str(i),
            "--output=" + str(a.run / "logs/fetch-%j.out"),
            script,
            "fetch",
        ]
        subprocess.run(["sbatch", "--test-only"] + args, check=True)
        job = subprocess.check_output(["sbatch"] + args, text=True).strip().split(";")[0]
        state[school] = dict(job=job, attempts=old.get("attempts", 0) + 1)
        slots -= 1
        log(submitted=school, job=job)
    atomic(path, state)
    export(a)
    if (a.run / "PREPARED.json").exists():
        ready = json.loads((a.run / "PREPARED.json").read_text())["schools"]
        needed = [r["school"] for r in ready if r["selected"]]
        if all(school_done(a.run, s) for s in needed):
            atomic(a.run / "COMPLETE.json", dict(schools=needed, report=str(a.report)))
            return
        if all(school_done(a.run, s) or state.get(s, {}).get("attempts", 0) >= 8 for s in needed):
            atomic(
                a.report / "ATTENTION.json",
                dict(reason="Some school workers exhausted eight attempts; inspect logs and dispatch manifest."),
            )
            return
    args = [
        "--parsable",
        "--begin=now+3minutes",
        "--chdir=" + str(P.CODE),
        "--job-name=known-fulltext-watch",
        "--partition=all",
        "--cpus-per-task=1",
        "--mem=4G",
        "--time=00:15:00",
        "--exclude=node302,node014,node805,node808",
        "--output=" + str(a.run / "logs/watch-%j.out"),
        script,
        "dispatch",
    ]
    subprocess.run(["sbatch", "--test-only"] + args, check=True)
    log(next_watch=subprocess.check_output(["sbatch"] + args, text=True).strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["prepare", "fetch", "export", "publish", "dispatch"])
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--limit", type=int, default=250)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--budget", type=int, default=2700)
    p.add_argument("--exclude", nargs="*", default=["purdue", "uiuc"])
    a = p.parse_args()
    require_project_run(a.run)
    a.run.mkdir(parents=True, exist_ok=True)
    a.report.mkdir(parents=True, exist_ok=True)
    return globals()[a.stage](a) or 0


if __name__ == "__main__":
    sys.exit(main())
