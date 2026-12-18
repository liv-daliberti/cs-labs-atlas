-- Per-school evidence store (docs/EVIDENCE-STORE.md). One SQLite file per school: <store dir>/<school>/evidence.sqlite
-- (the schools' shared reviewed files that name no school live in the store "_shared"). Phase 1: a lossless import of the
-- reviewed JSON files; nothing reads the store yet. `record` is the truth; the claim columns are an index projected from it
-- (tools/evidence_store.py verify recomputes them).
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

-- One row per reviewed file ("layer"): what is needed to write the file's JSON again from its rows.
CREATE TABLE IF NOT EXISTS layer (
  layer_id    INTEGER PRIMARY KEY,
  name        TEXT NOT NULL UNIQUE,      -- file name, e.g. census-additions.json
  scope       TEXT NOT NULL CHECK (scope IN ('school', 'shared')),
  skeleton    TEXT,                      -- JSON of the file with every container replaced by null; NULL when the root is a container
  containers  TEXT NOT NULL,             -- JSON [{"path": [key...], "kind": "list"|"map"|"map2"|"doc"}]; path [] = the root
  key_order   TEXT,                      -- JSON list of the root keys in file order (dict roots)
  style       TEXT,                      -- JSON {"indent", "ascii", "compact", "sort", "newline"} that reproduces the file bytes, or NULL
  sha256      TEXT NOT NULL,             -- of the original file bytes
  nbytes      INTEGER NOT NULL,
  source_path TEXT NOT NULL,             -- repo-relative path the file was read from
  verbatim    TEXT,                      -- original text, only when the file could not be decomposed (parse error, duplicate keys)
  layout_text TEXT                       -- original text when no standard dump style reproduces the bytes (hand-formatted file); written back only while the rows still equal it
);

-- One row per decision (a list item, or a map entry). `seq` is the position in the container (a shared file is spread over
-- several schools' stores; seq orders it again).
CREATE TABLE IF NOT EXISTS evidence (
  id           INTEGER PRIMARY KEY,
  school       TEXT NOT NULL,
  layer_id     INTEGER NOT NULL REFERENCES layer(layer_id),
  container    INTEGER NOT NULL,         -- index into layer.containers
  seq          INTEGER NOT NULL,
  entry_key    TEXT,                     -- map containers: the key (map2: the outer key, usually the school)
  sub_key      TEXT,                     -- map2: the inner key (usually the person); NULL for a whole-section row
  person_key   TEXT,                     -- the person the decision is about, as the file names them
  claim_kind   TEXT NOT NULL,            -- vocabulary in evidence-row.schema.json
  facets       TEXT,                     -- JSON list of the other claim kinds the record carries (a census override holds several)
  value        TEXT,                     -- JSON: the decision-bearing fields (decision, rank, unit, period, exclusion reason ...)
  source_url   TEXT,
  source_date  TEXT,                     -- capture or fetch date as the record states it
  source_kind  TEXT,
  decided_by   TEXT,
  decided_at   TEXT,
  reviewed_by  TEXT,
  review_ref   TEXT,
  supersedes   TEXT,
  record       TEXT NOT NULL,            -- the original entry as JSON (compact, key order kept): lossless
  UNIQUE (layer_id, container, seq, sub_key)
);
CREATE INDEX IF NOT EXISTS evidence_person ON evidence (school, person_key);
CREATE INDEX IF NOT EXISTS evidence_kind ON evidence (claim_kind);

-- Phase 2 (R3a): who wrote a decision into a store that is the school's source of truth (charter [evidence] source = "store").
-- One row per add or supersede through evidence_store.py record; `old_record` is the record a supersede replaced (the history).
-- Imports never write here; an import of a flagged school is refused.
CREATE TABLE IF NOT EXISTS write_log (
  id           INTEGER PRIMARY KEY,
  evidence_id  INTEGER NOT NULL,
  action       TEXT NOT NULL CHECK (action IN ('add', 'supersede')),
  at           TEXT NOT NULL,            -- UTC, ISO 8601
  decided_by   TEXT NOT NULL,
  reviewed_by  TEXT,
  source       TEXT NOT NULL,            -- URL or file reference that supports the decision
  note         TEXT,
  old_record   TEXT                      -- supersede only: the replaced record (JSON)
);

-- A decision row taken out of a store-sourced school's layer through evidence_store.py retract (e.g. a register row for a person who is no longer a PI,
-- or a stale duplicate key). The evidence row is deleted; this log keeps the whole old row (record plus its position) and why. write_log's action CHECK
-- predates retraction, so retractions are logged here rather than there.
CREATE TABLE IF NOT EXISTS retract_log (
  id           INTEGER PRIMARY KEY,
  evidence_id  INTEGER NOT NULL,
  layer        TEXT NOT NULL,
  container    INTEGER NOT NULL,
  seq          INTEGER NOT NULL,
  entry_key    TEXT,
  sub_key      TEXT,
  at           TEXT NOT NULL,            -- UTC, ISO 8601
  decided_by   TEXT NOT NULL,
  reviewed_by  TEXT,
  source       TEXT NOT NULL,
  note         TEXT NOT NULL,            -- why the row was retracted (required)
  old_record   TEXT NOT NULL             -- the retracted record (JSON)
);

-- A change to a layer's top-level metadata (the skeleton: keys that are not decision containers, e.g. lab-websites.json `pi_keys`), through
-- evidence_store.py set-meta. Rows never change here; `old_value` is NULL when the key is new.
CREATE TABLE IF NOT EXISTS meta_log (
  id           INTEGER PRIMARY KEY,
  layer        TEXT NOT NULL,
  meta_key     TEXT NOT NULL,
  at           TEXT NOT NULL,            -- UTC, ISO 8601
  decided_by   TEXT NOT NULL,
  reviewed_by  TEXT,
  source       TEXT NOT NULL,
  note         TEXT,
  old_value    TEXT,                     -- JSON
  new_value    TEXT NOT NULL             -- JSON
);
