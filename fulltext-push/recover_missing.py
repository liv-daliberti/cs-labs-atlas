"""Recover known missing full texts on a filesystem with download headroom.

Use the existing guarded collector unchanged. Canonical registration is a separate
stage; downloaded bytes and catalog backups remain in the explicitly recorded staging root.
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
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import atlas_paths as P
import ftp_common as F
import collector_quality as Q

SCHOOLS = "epfl mit cmu jhu princeton stanford berkeley oxford uwashington toronto cambridge uchicago harvard tsinghua gatech purdue utaustin uiuc hkust vt michigan ethz cornell umd washu sjtu nus nyu cuhk zju ntu northeastern ustc ucsd pku whu uestc seu kaist hit".split()
LOCAL = ("downloaded", "fulltext_xml")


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


def guard(root, limit=250):
    free = shutil.disk_usage(root).free / (1 << 30)
    if free < limit:
        raise RuntimeError(f"download storage has {free:.1f} GiB free, below {limit} GiB floor")
    return free


def wrapper():
    w = Q._load("collector_wrapper", P.vendor("cmu_tools") / "collector_wrapper.py")
    import copy_quality

    Q.install(w, copy_quality)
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


def choose_pending(db, work_ids):
    """Only never-attempted source candidates; existing denials and challenges remain respected."""
    out = collections.defaultdict(list)
    for offset in range(0, len(work_ids), 200):
        part = work_ids[offset : offset + 200]
        sql = (
            "select c.* from candidates c where c.work_id in ("
            + ",".join("?" * len(part))
            + ") and not exists (select 1 from attempts a where a.work_id=c.work_id and a.url=c.url)"
        )
        for r in db.execute(sql, part):
            u = r["url"] or ""
            if urlsplit(u).scheme in ("https", "http") and urlsplit(u).hostname:
                out[r["work_id"]].append(dict(r))
    return out


def prepare(a):
    guard(a.run)
    w = wrapper()
    info = []
    active = set(live_schools())
    a.report.mkdir(parents=True, exist_ok=True)
    for s in SCHOOLS:
        marker = a.run / f"PREPARED-{s}.json"
        if marker.exists():
            info.append(json.loads(marker.read_text()))
            continue
        papers = F.lab_papers(s)
        state = F.catalog_state(s, with_urls=False)
        missing = [(key, r, F.match_work(s, r, state)) for key, r in papers.items() if not F.is_local(s, r, state)]
        count = dict(
            school=s,
            known_papers=len(papers),
            missing_papers=len(missing),
            not_in_catalog=sum(not x[2] for x in missing),
            active_loop=s in active,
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
        if s not in active and s not in a.exclude:
            source = ro(P.store(s) / "catalog.sqlite")
            by_id = {wid: r for _, r, wid in missing if wid}
            pending = choose_pending(source, list(by_id))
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
            out = a.run / "stores" / s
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
            dict(schools=info, storage=str(a.run), storage_free_GiB=guard(a.run), active_schools=sorted(active)),
        )
        log(prepared=count)
    atomic(
        a.run / "PREPARED.json",
        dict(
            schools=info,
            selected=sum(r["selected"] for r in info),
            missing_school_paper_pairs=sum(r["missing_papers"] for r in info),
            staging_root=str(a.run),
            project_free_GiB=shutil.disk_usage(P.ROOT).free / (1 << 30),
            storage_free_GiB=guard(a.run),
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
    out = a.run / "stores" / school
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
            "select count(*) from works where status in ('downloaded','fulltext_xml') and identity_check != 'provider_link_only_review_pending'"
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
                guard(a.run)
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


def place_reference(src, dst, digest):
    """Keep bytes on staging storage. Never overwrite an existing object."""
    verify_file(src, digest)
    if dst.is_symlink() or dst.exists():
        verify_file(dst, digest)
        return "existing_object"
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        dst.symlink_to(src.resolve())
    except FileExistsError:
        verify_file(dst, digest)
    return "scratch_reference"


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
        f = a.run / "stores" / s / "catalog.sqlite"
        if not f.exists():
            continue
        with contextlib.closing(ro(f)) as db:
            for r in db.execute(
                "select id,title,doi,year,status,file_path,sha256,byte_count,download_url,identity_check from works where status in ('downloaded','fulltext_xml')"
            ):
                row = dict(r)
                row["school"] = s
                row["path"] = str(f.parent / row.pop("file_path"))
                row["verified"] = int(row["identity_check"] != "provider_link_only_review_pending")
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
        staging_root=str(a.run),
        downloaded=len(rows),
        verified=sum(r["verified"] for r in rows),
        bytes=sum(r["byte_count"] or 0 for r in rows),
        schools_complete=len(list(a.run.glob("FETCH-*.json"))),
        schools=len(SCHOOLS),
        per_school=status,
    )
    atomic(a.report / "STATUS.json", value)
    log(summary=value)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["prepare", "fetch", "export"])
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--limit", type=int, default=250)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--budget", type=int, default=2700)
    p.add_argument("--exclude", nargs="*", default=["purdue", "uiuc"])
    a = p.parse_args()
    a.run.mkdir(parents=True, exist_ok=True)
    a.report.mkdir(parents=True, exist_ok=True)
    return globals()[a.stage](a) or 0


if __name__ == "__main__":
    sys.exit(main())
