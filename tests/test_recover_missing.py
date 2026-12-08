"""Missing-paper recovery must preserve source denials, object identity and storage headroom."""

import hashlib
import importlib.util
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location(
    "recover_missing", Path(__file__).resolve().parents[1] / "fulltext-push/recover_missing.py"
)
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def test_only_never_attempted_valid_urls_are_selected():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(
        "create table candidates(work_id text,url text);create table attempts(work_id text,url text,status text,detail text);"
    )
    db.executemany(
        "insert into candidates values(?,?)",
        [("a", "https://example.org/new.pdf"), ("a", "https://example.org/blocked.pdf"), ("b", "http:///invalid.pdf")],
    )
    db.execute("insert into attempts values(?,?,?,null)", ("a", "https://example.org/blocked.pdf", "robots_disallow"))
    assert [r["url"] for r in R.choose_pending(db, ["a", "b"])["a"]] == ["https://example.org/new.pdf"]
    assert "b" not in R.choose_pending(db, ["a", "b"])


def test_verified_object_is_a_regular_file_in_original_storage(tmp_path):
    src = tmp_path / "stage.pdf"
    src.write_bytes(b"new verified PDF bytes")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    dest = tmp_path / "canonical/objects" / f"{digest}.pdf"
    assert R.place_canonical(src, dest, digest) == "hard_link"
    assert not dest.is_symlink() and dest.read_bytes() == src.read_bytes()
    assert R.place_canonical(src, dest, digest) == "existing_object"


def test_never_replace_an_existing_wrong_object_or_accept_changed_source(tmp_path):
    src = tmp_path / "stage.pdf"
    src.write_bytes(b"new")
    digest = hashlib.sha256(b"new").hexdigest()
    dest = tmp_path / "old.pdf"
    dest.write_bytes(b"old")
    with pytest.raises(ValueError):
        R.place_canonical(src, dest, digest)
    assert dest.read_bytes() == b"old"
    src.write_bytes(b"changed")
    with pytest.raises(ValueError):
        R.place_canonical(src, tmp_path / "missing.pdf", digest)
    assert not (tmp_path / "missing.pdf").exists()


def test_storage_floor_is_measured_on_download_destination(monkeypatch, tmp_path):
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=99 * (1 << 30)))
    with pytest.raises(RuntimeError, match="100"):
        R.guard(tmp_path)
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=100 * (1 << 30)))
    assert R.guard(tmp_path) == 100
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=212 * (1 << 30)))
    assert R.guard(tmp_path) == 212
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=3000 * (1 << 30)))
    assert R.guard(tmp_path) == 3000


def test_pending_identity_is_never_reported_as_verified():
    assert not R.eligible_result({"kind": "pdf", "identity_check": "provider_link_only_review_pending"})
    assert not R.eligible_result({"kind": None})
    assert R.eligible_result({"kind": "pdf", "identity_check": "title_in_first_three_pages"})
    assert R.eligible_result({"kind": "xml", "identity_check": "doi_in_jats_article_metadata"})


def test_targeted_state_never_quality_checks_unrelated_papers(tmp_path, monkeypatch):
    store = tmp_path / "store"
    store.mkdir()
    db = sqlite3.connect(store / "catalog.sqlite")
    db.execute("create table works(id text,status text)")
    db.executemany(
        "insert into works values(?,?)",
        [("s_oa_W1", "downloaded"), ("doi-match", "downloaded"), ("unrelated", "downloaded")],
    )
    db.commit()
    db.close()
    monkeypatch.setattr(R.P, "store", lambda s: store)
    monkeypatch.setattr(R.F, "alias_map", lambda db: {})
    monkeypatch.setattr(
        R.F,
        "works_rows",
        lambda *args: [
            ("s_oa_W1", "10.1/one", "downloaded"),
            ("doi-match", "10.1/two", "downloaded"),
            ("unrelated", "10.1/other", "downloaded"),
        ],
    )
    checked = []

    def status(db, path, wid, st):
        checked.append(wid)
        return st, None

    monkeypatch.setattr(R.F.CQ, "catalog_status", status)
    papers = {"p": dict(work=None, oa="https://openalex.org/W1", doi="10.1/two")}
    result = R.targeted_state("s", papers)
    assert set(checked) == {"s_oa_W1", "doi-match"}
    assert result["doi"]["10.1/two"] == "doi-match"


def test_publish_registers_xml_reference_and_keeps_existing_registration(tmp_path, monkeypatch):
    import json

    run = tmp_path / "run"
    report = tmp_path / "report"
    report.mkdir()
    run.mkdir()
    school = "sample"
    store = tmp_path / "canonical"
    store.mkdir()
    monkeypatch.setattr(R.P, "store", lambda s: store)
    staged = R.recovery_store(run, school)
    staged.mkdir(parents=True)
    w = R.Q._load(
        "test_recovery_native_writer", R.P.vendor("homogenizing_scripts") / "collect_princeton_fulltext_expanded.py"
    )
    schema = "create table assets(work_id text,kind text,url text,path text,sha256 text,bytes integer,version text,license text,metadata_source text,downloaded_at text,identity_check text,primary key(work_id,kind,url))"
    for directory in [store, staged]:
        db = w.base.connect(directory)
        db.execute(schema)
        db.execute(
            "insert into works(id,title,doi,year,graph_json,status) values(?,?,?,?,?,?)",
            ("work", "Real paper", "10.1/x", 2020, "{}", "queued"),
        )
        db.commit()
        db.close()
    raw = (
        '<article><front><article-meta><article-id pub-id-type="doi">10.1/x</article-id></article-meta></front><body><p>'
        + ("This paper describes the scientific method and measured results in detail. " * 40)
        + "</p></body></article>"
    ).encode()
    digest = hashlib.sha256(raw).hexdigest()
    (staged / "objects").mkdir()
    path = staged / "objects" / f"{digest}.xml"
    path.write_bytes(raw)
    db = w.base.connect(staged)
    result = dict(
        work_id="work",
        kind="xml",
        file_path="objects/" + path.name,
        sha256=digest,
        bytes=len(raw),
        pages=None,
        download_url="https://example.org/p.xml",
        downloaded_at="2026-12-04T00:00:00Z",
        identity_check="doi_in_jats_article_metadata",
        license="CC-BY",
        version="publishedVersion",
        metadata_source="source-proof",
        attempts=[("https://example.org/p.xml", "fulltext_xml", "{}")],
    )
    w.save_result(db, result)
    db.close()
    (run / "REGISTRATION-SCOPE.json").write_text(json.dumps(dict(schools=[school])))
    monkeypatch.setattr(R, "SCHOOLS", [school])
    monkeypatch.setattr(R.P, "store", lambda s: store)
    a = SimpleNamespace(run=run, report=report, shard=0)
    R.export(a)
    assert json.loads((report / "STATUS.json").read_text())["verified"] == 1
    # Match the real Slurm bootstrap: no implicit vendor import path or preloaded base module.
    monkeypatch.setattr(R.sys, "path", [p for p in R.sys.path if "/vendor/" not in p])
    monkeypatch.delitem(R.sys.modules, "collect_princeton_fulltext", raising=False)
    R.publish(a)
    with sqlite3.connect(store / "catalog.sqlite") as db:
        assert R.F.CQ.catalog_status(db, store, "work", "fulltext_xml")[0] == "fulltext_xml"
        assert db.execute("select count(*) from attempts").fetchone()[0] == 1
    assert not (store / "objects" / path.name).is_symlink()
    assert (store / "objects" / path.name).read_bytes() == raw
    assert list((store / "backups").glob("catalog.*.sqlite"))
    (run / f"FETCH-{school}.json").write_text("{}")
    assert not R.school_done(run, school)
    R.publish(a)
    assert R.school_done(run, school)
    rows = json.loads((report / f"REGISTERED-{school}.json").read_text())["rows"]
    assert len(rows) == 1 and rows[0]["status"] == "registered"


def test_legacy_reference_is_replaced_by_a_regular_file(tmp_path):
    src = tmp_path / "src.pdf"
    src.write_bytes(b"verified paper")
    dest = tmp_path / "canonical.pdf"
    dest.symlink_to(src)
    h = hashlib.sha256(src.read_bytes()).hexdigest()
    R.place_canonical(src, dest, h)
    assert not dest.is_symlink() and dest.read_bytes() == src.read_bytes()


def test_control_root_cannot_redirect_recovery_to_another_location(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setattr(R.P, "ROOT", project)
    R.require_project_run(project / "work/run")
    with pytest.raises(ValueError):
        R.require_project_run(other / "run")
    (project / "redirect").symlink_to(other, target_is_directory=True)
    with pytest.raises(ValueError):
        R.require_project_run(project / "redirect/run")


def test_low_primary_disk_headroom_waits_without_starting_downloads(tmp_path, monkeypatch):
    import json

    run = tmp_path / "run"
    report = tmp_path / "report"
    run.mkdir()
    report.mkdir()

    def no_space(path):
        raise RuntimeError("below 100 GiB")

    monkeypatch.setattr(R, "guard", no_space)
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=99 * (1 << 30)))
    monkeypatch.setattr(R, "export", lambda a: None)
    calls = []
    monkeypatch.setattr(R.subprocess, "run", lambda args, **kw: calls.append(args))
    monkeypatch.setattr(R.subprocess, "check_output", lambda args, **kw: calls.append(args) or "12345\n")
    R.dispatch(SimpleNamespace(run=run, report=report))
    assert json.loads((report / "STORAGE_STATUS.json").read_text())["status"] == "waiting_for_primary_storage_headroom"
    assert json.loads((report / "STORAGE_STATUS.json").read_text())["required_GiB"] == 100
    assert calls and all(args[-1] == "dispatch" for args in calls)
    assert not (run / "DISPATCH.json").exists()


def test_in_store_staging_preserves_native_school_identity_context(tmp_path, monkeypatch):
    store = tmp_path / "school-store"
    monkeypatch.setattr(R.P, "store", lambda s: store)
    stage = R.recovery_store(tmp_path / "controls/run", "epfl")
    assert stage.name == "epfl" and stage.is_relative_to(store)


def test_new_batches_preserve_refusals_from_previous_batches(tmp_path, monkeypatch):
    import json

    run = tmp_path / "new"
    run.mkdir()
    previous = tmp_path / "old"
    store = tmp_path / "school-store"
    monkeypatch.setattr(R.P, "store", lambda s: store)
    staged = R.recovery_store(previous, "s")
    staged.mkdir(parents=True)
    with sqlite3.connect(staged / "catalog.sqlite") as db:
        db.execute("create table attempts(work_id text,url text,status text,detail text)")
        db.executemany("insert into attempts values(?,?,?,null)", [("w", "https://a/blocked", "robots_disallow"),
                                                            ("w", "https://a/good", "downloaded")])
    (run / "PRIOR-RUNS.json").write_text(json.dumps([str(previous)]))
    assert R.previous_attempts(run, "s") == {("w", "https://a/blocked"), ("w", "https://a/good")}


def test_campaign_focus_excludes_prior_coverage_and_recovered_components(tmp_path):
    import json

    with sqlite3.connect(tmp_path / "baseline.sqlite") as db:
        db.executescript("create table missing(school text,paper_key text,component text);"
                         "create table components(id text,baseline_available integer);")
        db.executemany("insert into components values(?,?)", [("new", 0), ("done", 0), ("old", 1)])
        db.executemany("insert into missing values('s',?,?)", [("n", "new"), ("d", "done"), ("o", "old")])
    (tmp_path / "GOAL.json").write_text(json.dumps(dict(baseline=str(tmp_path / "baseline.sqlite"),
                                                       recovered_components=["done"])))
    assert R.goal_papers(tmp_path, "s", {"n": {}, "d": {}, "o": {}}) == {"n": {}}


def test_preparation_never_selects_school_outside_registration_scope(tmp_path, monkeypatch):
    import json

    run = tmp_path / "run"
    run.mkdir()
    (run / "REGISTRATION-SCOPE.json").write_text(json.dumps(dict(schools=[])))
    monkeypatch.setattr(R, "SCHOOLS", ["unowned"])
    monkeypatch.setattr(R, "guard", lambda root: 200)
    monkeypatch.setattr(R, "wrapper", lambda: None)
    monkeypatch.setattr(R, "live_schools", lambda: [])
    monkeypatch.setattr(R.F, "lab_papers", lambda s: {})
    monkeypatch.setattr(R, "targeted_state", lambda *args: {})
    R.prepare(SimpleNamespace(run=run, report=tmp_path / "report", exclude=[], limit=1000, budget=2700))
    status = json.loads((run / "PREPARED-unowned.json").read_text())
    assert status["selected"] == 0 and status["outside_registration_scope"]


def test_campaign_prepares_latest_large_queues_first_without_changing_shards(tmp_path, monkeypatch):
    import json

    monkeypatch.setattr(R, "SCHOOLS", ["small", "large", "medium"])
    assert R.preparation_order(tmp_path) == ["small", "large", "medium"]
    old, recent = tmp_path / "old", tmp_path / "recent"
    for p, counts in [(old, [100, 200, 1]), (recent, [1, 1000, 400])]:
        p.mkdir()
        (p / "PREPARED.json").write_text(json.dumps(dict(schools=[
            dict(school=s, unattempted_works=n) for s, n in zip(R.SCHOOLS, counts)])))
    (tmp_path / "PRIOR-RUNS.json").write_text(json.dumps([str(old), str(recent)]))
    (tmp_path / "GOAL.json").write_text("{}")
    assert R.preparation_order(tmp_path) == ["large", "medium", "small"]
    for school, n in zip(R.SCHOOLS, [1, 1000, 400]):
        (tmp_path / f"PREPARED-{school}.json").write_text(json.dumps(dict(selected=n)))
    assert R.dispatch_order(tmp_path) == [(1, "large"), (2, "medium"), (0, "small")]


def test_dispatch_keeps_four_worker_limit_and_correct_shards_when_prioritizing(tmp_path, monkeypatch):
    import json

    run, report = tmp_path / "run", tmp_path / "report"
    run.mkdir()
    report.mkdir()
    schools = ["a", "b", "c", "d", "e"]
    monkeypatch.setattr(R, "SCHOOLS", schools)
    (run / "GOAL.json").write_text("{}")
    ready = [dict(school=s, selected=n) for s, n in zip(schools, [1, 500, 2, 900, 20])]
    (run / "PREPARED.json").write_text(json.dumps(dict(schools=ready)))
    for r in ready:
        (run / f"PREPARED-{r['school']}.json").write_text(json.dumps(r))
    monkeypatch.setattr(R, "guard", lambda path: 200)
    monkeypatch.setattr(R, "export", lambda a: None)
    monkeypatch.setattr(R.subprocess, "run", lambda *args, **kw: None)
    submissions = []

    def output(args, **kw):
        if args[0] == "squeue":
            return ""
        submissions.append(args)
        return str(100 + len(submissions))

    monkeypatch.setattr(R.subprocess, "check_output", output)
    R.dispatch(SimpleNamespace(run=run, report=report))
    state = json.loads((run / "DISPATCH.json").read_text())
    assert list(state) == ["d", "b", "e", "c"]
    assert len(state) == 4
    assert [next(a for a in args if a.startswith("--export=")) for args in submissions[:4]] == [
        "--export=ALL,RECOVERY_SHARD=3", "--export=ALL,RECOVERY_SHARD=1",
        "--export=ALL,RECOVERY_SHARD=4", "--export=ALL,RECOVERY_SHARD=2"]


def test_relaxed_robots_reopens_only_strict_robots_refusals(tmp_path, monkeypatch):
    import json

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("create table candidates(work_id text,url text)")
    db.execute("create table attempts(work_id text,url text,status text,detail text)")
    urls = {"robots": "robots.txt disallows URL", "denied": "403 Client Error: Forbidden"}
    for k, d in urls.items():
        db.execute("insert into candidates values('a',?)", (f"https://repo.example.edu/{k}",))
        db.execute("insert into attempts values('a',?,'unavailable',?)", (f"https://repo.example.edu/{k}", d))
    monkeypatch.setenv(R.RP.ENV, "0")  # strict only when switched off since 2026-12-08 (D-0130)
    assert not R.choose_pending(db, ["a"])
    monkeypatch.setenv(R.RP.ENV, "1")
    assert [r["url"] for r in R.choose_pending(db, ["a"])["a"]] == ["https://repo.example.edu/robots"]

    monkeypatch.setattr(R, "recovery_store", lambda run, school: run / school)
    previous, run = tmp_path / "previous", tmp_path / "run"
    (previous / "s").mkdir(parents=True)
    run.mkdir()
    with sqlite3.connect(previous / "s/catalog.sqlite") as old:
        old.execute("create table attempts(work_id text,url text,status text,detail text)")
        old.executemany("insert into attempts values('a',?,'unavailable',?)", urls.items())
    (run / "PRIOR-RUNS.json").write_text(json.dumps([str(previous)]))
    assert R.previous_attempts(run, "s") == {("a", "denied")}
    (previous / "ROBOTS-RELAXED.json").write_text("{}")
    assert R.previous_attempts(run, "s") == {("a", "denied"), ("a", "robots")}


def test_relaxed_robots_keeps_publisher_login_and_pacing_rules(monkeypatch):
    monkeypatch.setenv(R.RP.ENV, "1")
    import collector_wrapper as shared

    monkeypatch.setattr(shared.c, "Protego", shared.c.Protego)  # restore the strict rules for the other tests
    w = R.wrapper()
    generic = w.c.Protego.parse("User-agent: *\nCrawl-delay: 7\nDisallow: /\n")
    ok = lambda rules, url: rules.can_fetch(url, w.c.base.UA)
    assert ok(generic, "https://repository.hkust.edu.hk/ir/a.pdf")
    assert generic.crawl_delay(w.c.base.UA) == 7
    for url in ("https://www.sciencedirect.com/a.pdf", "https://ieeexplore.ieee.org/a.pdf", "https://doi.org/10.1/x",
                "https://ezproxy.uws.edu.au/a.pdf", "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1", "https://dr.ntu.edu.sg/a.pdf"):
        assert not ok(generic, url), url
    for agent in ("ClaudeBot", "anthropic-ai", "GPTBot"):
        named = w.c.Protego.parse(f"User-agent: {agent}\nDisallow: /\n\nUser-agent: *\nDisallow: /files\n")
        assert ok(named, "https://repo.example.edu/files/a.pdf"), agent
        assert not ok(named, "https://www.sciencedirect.com/files/a.pdf"), agent


def test_never_asked_urls_reopen_once_and_refusals_stay_closed(tmp_path, monkeypatch):
    import json

    monkeypatch.setenv(R.RP.ENV, "0")
    rows = {
        "https://hdl.handle.net/2117/1": "source_paused: Repeated access or network failures",
        "https://a.example.edu/cool.pdf": "source_paused: a.example.edu cooling down for 90s; deferred to a later pass",
        "https://www.biorxiv.org/1.pdf": "source_paused: Repeated access or network failures",
        "https://b.example.edu/403.pdf": "403 Client Error: Forbidden",
        "https://hdl.handle.net/20.500.11850/7": "source_paused: Repeated access or network failures",
    }
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("create table candidates(work_id text,url text)")
    db.execute("create table attempts(work_id text,url text,status text,detail text)")
    db.executemany("insert into candidates values('a',?)", [(u,) for u in rows])
    db.executemany("insert into attempts values('a',?,'unavailable',?)", rows.items())
    assert {r["url"] for r in R.choose_pending(db, ["a"])["a"]} == set(list(rows)[:2])

    monkeypatch.setattr(R, "recovery_store", lambda run, school: run / school)
    previous, run = tmp_path / "previous", tmp_path / "run"
    (previous / "s").mkdir(parents=True)
    run.mkdir()
    with sqlite3.connect(previous / "s/catalog.sqlite") as old:
        old.execute("create table attempts(work_id text,url text,status text,detail text)")
        old.executemany("insert into attempts values('a',?,'unavailable',?)", rows.items())
    (run / "PRIOR-RUNS.json").write_text(json.dumps([str(previous)]))
    assert {u for _, u in R.previous_attempts(run, "s")} == set(list(rows)[2:4])
    (previous / R.NEVER_ASKED_MARKER).write_text("{}")
    assert {u for _, u in R.previous_attempts(run, "s")} == set(rows)
