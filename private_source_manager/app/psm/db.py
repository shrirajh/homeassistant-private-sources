"""SQLite storage for the vault, credentials and tracked repositories."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vault (
    tier       TEXT PRIMARY KEY CHECK (tier IN ('unattended', 'protected')),
    wrap_nonce BLOB NOT NULL,
    wrap_blob  BLOB NOT NULL,
    kdf        TEXT,
    kdf_salt   BLOB,
    kdf_n      INTEGER,
    kdf_r      INTEGER,
    kdf_p      INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS unlock_state (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    REAL
);

CREATE TABLE IF NOT EXISTS credentials (
    id          TEXT PRIMARY KEY,
    label       TEXT NOT NULL,
    kind        TEXT NOT NULL CHECK (kind IN ('ssh', 'token')),
    tier        TEXT NOT NULL CHECK (tier IN ('unattended', 'protected')),
    username    TEXT,
    public_key  TEXT,
    fingerprint TEXT,
    nonce       BLOB NOT NULL,
    ciphertext  BLOB NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS repos (
    id                TEXT PRIMARY KEY,
    url               TEXT NOT NULL UNIQUE,
    host              TEXT NOT NULL,
    owner             TEXT NOT NULL,
    name              TEXT NOT NULL,
    category          TEXT NOT NULL,
    credential_id     TEXT REFERENCES credentials(id) ON DELETE SET NULL,
    ref_kind          TEXT NOT NULL DEFAULT 'tag',
    pinned_ref        TEXT,
    installed_ref     TEXT,
    installed_version TEXT,
    available_version TEXT,
    available_ref     TEXT,
    pinned_label      TEXT,
    auto_update       INTEGER NOT NULL DEFAULT 0,
    hot_reload        INTEGER NOT NULL DEFAULT 1,
    min_age_days      INTEGER,
    isolated          INTEGER NOT NULL DEFAULT 1,
    isolation_active  INTEGER NOT NULL DEFAULT 0,
    isolation_note    TEXT,
    access            TEXT,
    machine           TEXT,
    held_back_version TEXT,
    held_back_ref     TEXT,
    held_back_until   TEXT,
    last_observed     TEXT,
    hacs_json         TEXT,
    last_checked      TEXT,
    last_error        TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS installed_files (
    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    path    TEXT NOT NULL,
    sha256  TEXT NOT NULL,
    PRIMARY KEY (repo_id, path)
);

-- The first time a ref was seen pointing at a commit, the clock for minimum release age.
-- absent_at is the previous look at the repository, when the mapping was not there yet.
CREATE TABLE IF NOT EXISTS ref_sightings (
    repo_id    TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL,
    name       TEXT NOT NULL,
    sha        TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    absent_at  TEXT,
    PRIMARY KEY (repo_id, kind, name, sha)
);

-- The host's publication date of a release, by tag.
CREATE TABLE IF NOT EXISTS release_dates (
    repo_id      TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    tag          TEXT NOT NULL,
    published_at TEXT NOT NULL,
    PRIMARY KEY (repo_id, tag)
);

-- What a commit was found to want when it was read. See review.py.
CREATE TABLE IF NOT EXISTS reviews (
    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    sha     TEXT NOT NULL,
    found   TEXT NOT NULL,
    PRIMARY KEY (repo_id, sha)
);

-- What a language model was asked to look at, and whether that is over: open, paused or done.
CREATE TABLE IF NOT EXISTS ai_reviews (
    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    sha     TEXT NOT NULL,
    state   TEXT NOT NULL,
    PRIMARY KEY (repo_id, sha)
);

-- And what it has said, by what it was shown: the same again need not be asked.
CREATE TABLE IF NOT EXISTS ai_units (
    key     TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    said    TEXT NOT NULL,
    at      TEXT NOT NULL
);

-- What each extension took of the machine, by its domain: processor time as a share of one
-- processor in percent, and bytes. ``span`` is how many seconds one of these is about.
CREATE TABLE IF NOT EXISTS usage (
    domain   TEXT NOT NULL,
    span     INTEGER NOT NULL,
    at       INTEGER NOT NULL,
    times    INTEGER NOT NULL,
    cpu      REAL,
    memory   INTEGER,
    disk     INTEGER,
    PRIMARY KEY (domain, span, at)
) WITHOUT ROWID;

-- What each integration was like when somebody last looked for new errors, and when that changed.
CREATE TABLE IF NOT EXISTS watched (
    domain  TEXT PRIMARY KEY,
    state   TEXT NOT NULL,
    changed REAL,
    why     TEXT,
    looked  REAL NOT NULL
) WITHOUT ROWID;

-- What it has logged as an error. ``why`` is the change that it is new since, and nothing if it is
-- known. ``begun`` and ``count`` are the helper's, which begins anew with each start.
CREATE TABLE IF NOT EXISTS errors (
    domain  TEXT NOT NULL,
    key     TEXT NOT NULL,
    logger  TEXT NOT NULL,
    place   TEXT NOT NULL,
    message TEXT NOT NULL,
    trouble TEXT NOT NULL,
    first   REAL NOT NULL,
    last    REAL NOT NULL,
    times   INTEGER NOT NULL,
    begun   REAL NOT NULL,
    count   INTEGER NOT NULL,
    why     TEXT,
    told    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (domain, key)
) WITHOUT ROWID;

-- What is different in the version that Home Assistant or its operating system is offered, and how
-- far a model is with it. The last one of each is kept.
CREATE TABLE IF NOT EXISTS ahead (
    what   TEXT PRIMARY KEY CHECK (what IN ('core', 'os')),
    before TEXT NOT NULL,
    after  TEXT NOT NULL,
    state  TEXT NOT NULL CHECK (state IN ('open', 'paused', 'done')),
    found  TEXT
);
CREATE TABLE IF NOT EXISTS ahead_units (
    key  TEXT PRIMARY KEY,
    what TEXT NOT NULL,
    said TEXT NOT NULL
);

-- Commits allowed in before they reach the repository's minimum release age.
CREATE TABLE IF NOT EXISTS age_exceptions (
    repo_id  TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    sha      TEXT NOT NULL,
    note     TEXT,
    added_at TEXT NOT NULL,
    PRIMARY KEY (repo_id, sha)
);

CREATE INDEX IF NOT EXISTS idx_repos_credential ON repos(credential_id);
"""

#: Columns added to repos after the first release, in order. CREATE TABLE IF NOT EXISTS leaves
#: an existing table as it was, so a database from an older release gets these added here.
_ADDED_REPO_COLUMNS: tuple[tuple[str, str], ...] = (
    ("hot_reload", "INTEGER NOT NULL DEFAULT 1"),
    ("available_ref", "TEXT"),
    ("pinned_label", "TEXT"),
    ("min_age_days", "INTEGER"),
    ("held_back_version", "TEXT"),
    ("held_back_ref", "TEXT"),
    ("held_back_until", "TEXT"),
    ("last_observed", "TEXT"),
    ("isolated", "INTEGER NOT NULL DEFAULT 1"),
    ("isolation_active", "INTEGER NOT NULL DEFAULT 0"),
    ("isolation_note", "TEXT"),
    ("access", "TEXT"),
    ("machine", "TEXT"),
    ("own", "INTEGER"),
    ("follows", "TEXT"),
    ("names", "TEXT"),
    ("same", "TEXT"),
)


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(SCHEMA)
        self._migrate()
        self._conn.execute("INSERT OR IGNORE INTO unlock_state (id) VALUES (1)")

    def _migrate(self) -> None:
        columns = {row["name"] for row in self._conn.execute("PRAGMA table_info(repos)")}
        for name, definition in _ADDED_REPO_COLUMNS:
            if name not in columns:
                self._conn.execute(f"ALTER TABLE repos ADD COLUMN {name} {definition}")
                if name == "isolated":
                    # An update is not to change how something runs that is there already.
                    self._conn.execute("UPDATE repos SET isolated = 0 WHERE installed_ref NOTNULL")

    def close(self) -> None:
        self._conn.close()

    def execute(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def one(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Row | None:
        return self._conn.execute(sql, params).fetchone()

    def all(self, sql: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
        return self._conn.execute(sql, params).fetchall()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        self._conn.execute("BEGIN")
        try:
            yield self._conn
        except Exception:
            self._conn.execute("ROLLBACK")
            raise
        self._conn.execute("COMMIT")
