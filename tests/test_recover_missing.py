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
        "create table candidates(work_id text,url text);create table attempts(work_id text,url text,status text);"
    )
    db.executemany(
        "insert into candidates values(?,?)",
        [("a", "https://example.org/new.pdf"), ("a", "https://example.org/blocked.pdf"), ("b", "http:///invalid.pdf")],
    )
    db.execute("insert into attempts values(?,?,?)", ("a", "https://example.org/blocked.pdf", "robots_disallow"))
    assert [r["url"] for r in R.choose_pending(db, ["a", "b"])["a"]] == ["https://example.org/new.pdf"]
    assert "b" not in R.choose_pending(db, ["a", "b"])


def test_reference_keeps_new_bytes_on_staging_storage(tmp_path):
    src = tmp_path / "stage.pdf"
    src.write_bytes(b"new verified PDF bytes")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    dest = tmp_path / "canonical/objects" / f"{digest}.pdf"
    assert R.place_reference(src, dest, digest) == "scratch_reference"
    assert dest.is_symlink() and dest.resolve() == src.resolve()
    assert R.place_reference(src, dest, digest) == "existing_object"


def test_never_replace_an_existing_wrong_object_or_accept_changed_source(tmp_path):
    src = tmp_path / "stage.pdf"
    src.write_bytes(b"new")
    digest = hashlib.sha256(b"new").hexdigest()
    dest = tmp_path / "old.pdf"
    dest.write_bytes(b"old")
    with pytest.raises(ValueError):
        R.place_reference(src, dest, digest)
    assert dest.read_bytes() == b"old"
    src.write_bytes(b"changed")
    with pytest.raises(ValueError):
        R.place_reference(src, tmp_path / "missing.pdf", digest)
    assert not (tmp_path / "missing.pdf").exists()


def test_storage_floor_is_measured_on_download_destination(monkeypatch, tmp_path):
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=249 * (1 << 30)))
    with pytest.raises(RuntimeError, match="250"):
        R.guard(tmp_path)
    monkeypatch.setattr(R.shutil, "disk_usage", lambda p: SimpleNamespace(free=3000 * (1 << 30)))
    assert R.guard(tmp_path) == 3000


def test_pending_identity_is_never_reported_as_verified():
    assert not R.eligible_result({"kind": "pdf", "identity_check": "provider_link_only_review_pending"})
    assert not R.eligible_result({"kind": None})
    assert R.eligible_result({"kind": "pdf", "identity_check": "title_in_first_three_pages"})
    assert R.eligible_result({"kind": "xml", "identity_check": "doi_in_jats_article_metadata"})
