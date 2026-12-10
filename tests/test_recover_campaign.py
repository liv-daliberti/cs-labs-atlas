"""The ten-thousand-paper target counts new eligible papers, never duplicate files or prior coverage."""

import csv
import errno
import hashlib
import json
import sqlite3
from types import SimpleNamespace

import pytest

import recover_campaign as C


def row(school="s", wid="w", doi="10.1/new", digest="abc"):
    return dict(school=school, id=wid, doi=doi, sha256=digest)


def test_counter_deduplicates_school_copies_editions_and_identical_files():
    rows = [
        row(),
        row("other", "x"),
        row("s", "edition", "10.1/edition", "def"),
        row("s", "separate-id", "10.1/other", "abc"),
    ]
    aliases = {"doi:10.1/new": "paper", "doi:10.1/edition": "paper", "doi:10.1/other": "other-paper"}
    unique, components = C.distinct_new(rows, aliases, {}, set())
    assert len(unique) == 1
    assert set(components) == {"paper", "other-paper"}


def test_counter_excludes_prior_text_even_when_copy_has_another_identifier():
    rows = [row(), row("other", "x", "10.1/old", "abc"), row(wid="unknown", doi="10.1/unmapped", digest="q")]
    aliases = {"doi:10.1/new": "new", "doi:10.1/old": "old"}
    unique, components = C.distinct_new(rows, aliases, {}, {"old"})
    assert not unique and not components


def test_missing_inventory_matches_works_without_dois():
    unique, components = C.distinct_new([row(doi="")], {}, {("s", "w"): {"known-missing"}}, set())
    assert len(unique) == 1 and components == ["known-missing"]


def test_newly_seeded_native_openalex_work_without_doi_uses_frozen_identity():
    rows = [row(wid="s_oa_W42", doi="")]
    unique, components = C.distinct_new(rows, {"oa:W42": "known-missing"}, {}, set())
    assert len(unique) == 1 and components == ["known-missing"]
    assert not C.distinct_new(rows, {"oa:W42": "already-present"}, {}, {"already-present"})[0]


def test_monitor_snapshots_live_index_and_retries_nfs_stale_handles(monkeypatch):
    class LiveIndex:
        reads = 0

        def read_text(self):
            self.reads += 1
            if self.reads == 1:
                raise OSError(errno.ESTALE, "Stale file handle")
            return "id,verified\npaper,1\n"

    path = LiveIndex()
    monkeypatch.setattr(C.time, "sleep", lambda seconds: None)
    snapshot = C.csv_snapshot(path)
    assert snapshot == [{"id": "paper", "verified": "1"}] and path.reads == 2


def test_counter_requires_real_registered_original_store_object(tmp_path, monkeypatch):
    store = tmp_path / "store"
    store.mkdir()
    raw = b"verified original paper bytes"
    digest = hashlib.sha256(raw).hexdigest()
    asset = store / "objects" / (digest + ".pdf")
    asset.parent.mkdir()
    asset.write_bytes(raw)
    with sqlite3.connect(store / "catalog.sqlite") as db:
        db.executescript(
            "create table works(id text,status text);create table assets(work_id text,path text,sha256 text,identity_check text);"
        )
        db.execute("insert into works values('w','downloaded')")
        db.execute("insert into assets values(?,?,?,?)", ("w", str(asset), digest, "title_and_first_author"))
    monkeypatch.setattr(C.P, "store", lambda school: store)
    monkeypatch.setattr(C.R.F.CQ, "catalog_status", lambda *args: ("downloaded", None))
    cache = sqlite3.connect(":memory:")
    cache.execute("create table checks(key text primary key,eligible integer)")
    connections = {}
    try:
        assert C.canonical_row(row(digest=digest), connections, cache)["path"] == str(asset)
        outside = tmp_path / "other.pdf"
        asset.rename(outside)
        asset.symlink_to(outside)
        assert C.canonical_row(row(digest=digest), connections, cache) is None
        asset.unlink()
        asset.write_bytes(b"changed bytes")
        with pytest.raises(ValueError, match="checksum"):
            C.canonical_row(row(digest=digest), connections, cache)
    finally:
        for db in connections.values():
            db.close()
        cache.close()


def test_baseline_excludes_any_school_with_prior_text_and_keeps_original_missing_proof(tmp_path, monkeypatch):
    run = tmp_path / "run"
    report = tmp_path / "report"
    initial = tmp_path / "initial"
    for p in (run, report, initial):
        p.mkdir()
    ready = tmp_path / "work/ai-detector-units-20261204/inputs.sqlite"
    ready.parent.mkdir(parents=True)
    with sqlite3.connect(ready) as db:
        db.executescript(
            "create table papers(paper_id text,oa text,doi text);create table eligible_fulltext(paper_id text);"
        )
    monkeypatch.setattr(C.P, "HOMOGENIZATION_STUDY", tmp_path)
    monkeypatch.setattr(C.R, "SCHOOLS", ["s", "other"])
    paper = dict(work="w", oa="https://openalex.org/W1", doi="10.1/existing")
    new = dict(work="n", oa="https://openalex.org/W2", doi="10.1/new")
    monkeypatch.setattr(C.R.F, "lab_papers", lambda school: {"w": paper, "n": new} if school == "s" else {"w": paper})
    fields = ["paper_key", "catalog_work", "doi", "atlasWorkId"]
    for school in ["s", "other"]:
        with (initial / f"missing-{school}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            if school == "s":
                w.writerows(
                    [
                        dict(paper_key="w", catalog_work="w", doi="10.1/existing"),
                        dict(paper_key="n", catalog_work="n", doi="10.1/new"),
                    ]
                )
    C.freeze(SimpleNamespace(run=run, report=report, initial_report=initial))
    with sqlite3.connect(run / "baseline.sqlite") as db:
        rows = dict(
            db.execute("select a.token,c.baseline_available from aliases a join components c on a.component=c.id")
        )
    assert rows["doi:10.1/existing"] == 1
    assert rows["doi:10.1/new"] == 0
    assert json.loads((report / "BASELINE.json").read_text())["missing_school_paper_records"] == 2


def test_later_campaign_carries_earlier_url_outcomes_without_duplicates(tmp_path):
    (tmp_path / "PRIOR-RUNS.json").write_text(json.dumps(["old-1", "old-2"]))
    a = SimpleNamespace(initial_run=tmp_path)
    assert C.prior_runs(a, [dict(run="inventory"), dict(run="old-2")]) == ["old-1", "old-2", "inventory"]
    assert C.prior_runs(SimpleNamespace(initial_run=tmp_path / "none"), [dict(run="r1")]) == ["r1"]


def test_campaign_coordinates_only_its_own_named_lease_and_tasks(monkeypatch):
    calls = []
    monkeypatch.setattr(C.subprocess, "run", lambda args, check: calls.append(args[1:]))
    for k, v in dict(ATLAS_SESSION="me", CS_ATLAS_SNAPSHOT_COMMIT="abc", SLURM_JOB_ID="7",
                     RECOVERY_CAMPAIGN_LEASE="second", RECOVERY_CAMPAIGN_TASKS="T-COLLECT T-MONITOR").items():
        monkeypatch.setenv(k, v)
    C.coordinate()
    assert calls[0][:3] == ["lease", "acquire", "second"]
    assert [c[:3] for c in calls[1:]] == [["task", "heartbeat", "T-COLLECT"], ["task", "heartbeat", "T-MONITOR"]]
    monkeypatch.delenv("RECOVERY_CAMPAIGN_TASKS")
    with pytest.raises(KeyError):
        C.coordinate()


def test_added_school_counts_only_papers_new_to_every_school(tmp_path, monkeypatch):
    papers = {
        "new": dict(oa="https://openalex.org/W1", doi="10.1/new", work=None),
        "held": dict(oa="https://openalex.org/W2", doi="10.1/held", work=None),
        "twice": dict(oa="https://openalex.org/W3", doi="10.1/twice", work=None),
    }
    monkeypatch.setattr(C.R.F, "lab_papers", lambda school: papers)
    monkeypatch.setattr(C.R.F, "oa_work_id", lambda school, r: school + "_oa_" + r["oa"].rsplit("/", 1)[1])
    monkeypatch.setattr(C.P, "store", lambda school: tmp_path)
    with sqlite3.connect(tmp_path / "catalog.sqlite") as db:
        db.execute("create table works(id text,title text,doi text,year int,status text)")
        db.execute("create table assets(work_id text,kind text,url text,path text,sha256 text,bytes int,identity_check text)")
        for i in ("W1", "W2", "W3", "W9"):  # W9 is not one of the school's listed papers
            db.execute("insert into works values(?,?,?,?,?)", ("n_oa_" + i, i, None, 2020, "downloaded"))
            db.execute("insert into assets values(?,'pdf','u','p',?,1,'title')", ("n_oa_" + i, "sha-" + i))
    aliases = {"doi:10.1/held": "held-elsewhere", "doi:10.1/twice": "missing-elsewhere"}
    rows, known = C.added_school("n", aliases)
    assert {r["id"] for r in rows} == {"n_oa_W1", "n_oa_W2", "n_oa_W3"}
    assert {r["id"] for r in C.added_school("n", aliases, {"held-elsewhere"})[0]} == {"n_oa_W1", "n_oa_W3"}
    rows.append(dict(school="s", id="w", doi="10.1/twice", sha256="another file"))
    unique, _ = C.distinct_new(rows, aliases, known, {"held-elsewhere"})
    assert len(unique) == 2 and {r["id"] for r in unique if r["school"] == "n"} >= {"n_oa_W1"}


def test_counter_excludes_files_an_earlier_campaign_counted():
    rows = [row(wid="published", doi="10.1/a", digest="same file"), row(wid="fresh", doi="10.1/b", digest="new file")]
    aliases = {"doi:10.1/a": "a", "doi:10.1/b": "b"}
    assert len(C.distinct_new(rows, aliases, {}, set())[0]) == 2
    unique, components = C.distinct_new(rows, aliases, {}, set(), {"same file"})
    assert [r["id"] for r in unique] == ["fresh"] and components == ["b"]


def test_round_tries_a_later_paper_only_at_an_added_school(tmp_path):
    with sqlite3.connect(tmp_path / "baseline.sqlite") as db:
        db.executescript(
            "create table aliases(token text,component text); create table components(id text,baseline_available int);"
            "create table missing(school text,paper_key text,work_id text,component text);"
            "insert into components values('old',0),('held',1),('done',0);"
            "insert into aliases values('doi:10.1/old','old'),('doi:10.1/held','held'),('doi:10.1/done','done');"
            "insert into missing values('s','old','w','old'),('s','done','x','done');"
        )
    (tmp_path / "GOAL.json").write_text(json.dumps(dict(baseline=str(tmp_path / "baseline.sqlite"), recovered_components=["done", "doi:10.1/got"])))
    papers = {k: dict(doi="10.1/" + k) for k in ("old", "held", "done", "later", "got")}
    assert set(C.R.goal_papers(tmp_path, "s", papers)) == {"old"}
    (tmp_path / "ADDED-SCHOOLS.json").write_text('["s"]')
    assert set(C.R.goal_papers(tmp_path, "s", papers)) == {"old", "later"}


def test_round_asks_a_publisher_only_for_a_licensed_open_copy():
    risk = lambda url, licence=None: C.R.licensed_copy_risk(dict(url=url, license=licence))
    assert risk("https://pubs.acs.org/doi/pdf/10.1021/x") and risk("https://academic.oup.com/a.pdf", " ")
    assert not risk("https://pubs.acs.org/doi/pdf/10.1021/x", "cc-by")
    assert not any(risk(u) for u in ("https://aclanthology.org/a.pdf", "https://www.mdpi.com/a/pdf", "https://pmc-oa-opendata.s3.amazonaws.com/a", "https://tik-db.ee.ethz.ch/a.pdf"))


def test_monitor_slot_defaults_to_the_shared_slot_and_takes_a_campaign_override():
    assert C.monitor_slot({}) is None
    assert C.monitor_slot({"RECOVERY_MONITOR_PARTITION": "mltheory", "RECOVERY_MONITOR_ACCOUNT": "mltheory",
                           "RECOVERY_MONITOR_TIME": "03:00:00"}) == ("mltheory", "mltheory", "03:00:00")


def test_submit_uses_the_slot(monkeypatch):
    calls = []
    monkeypatch.setattr(C.subprocess, "run", lambda cmd, **kw: calls.append(cmd))
    monkeypatch.setattr(C.subprocess, "check_output", lambda cmd, **kw: (calls.append(cmd), "42")[1])
    assert C.submit("x.slurm", [], "log", slot=("mltheory", "mltheory", "03:00:00")) == "42"
    assert "--partition=mltheory" in calls[-1] and "--account=mltheory" in calls[-1] and "--time=03:00:00" in calls[-1]
    C.submit("x.slurm", [], "log")
    assert "--partition=all" in calls[-1] and "--time=00:59:00" in calls[-1] and not any(o.startswith("--account") for o in calls[-1])
